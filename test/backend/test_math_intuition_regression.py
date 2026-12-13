"""Regression tests for Docling-only equation extraction (max 10) and zero-LLM MathVisualAgent + GraphGeneratorTool."""

from __future__ import annotations

from types import SimpleNamespace
from typing import List

import pytest

from app.agents.mathematics.math_agent import MathVisualAgent
from app.core.config import settings
from app.schemas.schemas import EquationAnalysis, MathVisualOutput, VisualizationSpec
from app.services.document_parser import pdf_parser
from app.services.document_parser.docling_parser import DoclingDocumentParser
from app.services.visualization.graph_tool import GraphToolResult, IGraphGeneratorTool
from app.workers.pipeline.pipeline_context import PipelineContext
from app.workers.pipeline.pipeline_stage import VisualizationRenderingStage

pytestmark = pytest.mark.regression


def test_docling_parser_uses_native_formulas_only_and_caps_at_10_regression(tmp_path):
    assert not hasattr(pdf_parser, "RegexEquationExtractor")
    assert settings.MAX_EXTRACTED_EQUATIONS == 10

    pdf_path = tmp_path / "eq_test.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\n%%EOF\n")

    # 1. Zero Docling formula items -> equations must be empty even if Markdown has $$...$$
    no_formula_doc = SimpleNamespace(
        pages={1: object()},
        texts=[SimpleNamespace(label="text", text="Inline $$E = mc^2$$ inside prose.")],
        pictures=[],
        export_to_markdown=lambda: "# Paper\n\n$$E = mc^2$$\n\ny = wx + b\n",
    )
    parser_empty = DoclingDocumentParser(
        converter_factory=lambda do_ocr: SimpleNamespace(
            convert=lambda *a, **kw: SimpleNamespace(status="success", document=no_formula_doc, errors=[])
        )
    )
    parsed_empty = parser_empty.parse(str(pdf_path))
    assert parsed_empty.equations == []

    # 2. 14 Docling formula items -> deduplicated and strictly capped at 10
    formula_texts = [
        SimpleNamespace(label="formula", text=f"x_{i} = y_{i} + {i}", prov=[SimpleNamespace(page_no=1)])
        for i in range(1, 15)
    ]
    many_formula_doc = SimpleNamespace(
        pages={1: object()},
        texts=formula_texts,
        pictures=[],
        export_to_markdown=lambda: "# Math Paper\n\nBody text.",
    )
    parser_many = DoclingDocumentParser(
        converter_factory=lambda do_ocr: SimpleNamespace(
            convert=lambda *a, **kw: SimpleNamespace(status="success", document=many_formula_doc, errors=[])
        )
    )
    parsed_many = parser_many.parse(str(pdf_path))
    assert len(parsed_many.equations) == 10
    assert parsed_many.equations[0]["equation_number"] == "Eq. 1"
    assert parsed_many.equations[9]["equation_number"] == "Eq. 10"


@pytest.mark.asyncio
async def test_math_agent_is_zero_llm_caps_equations_and_renders_via_graph_tool_regression():
    executed_specs: List[VisualizationSpec] = []

    class _RecordingGraphTool(IGraphGeneratorTool):
        @property
        def name(self) -> str:
            return "graph_generator"

        @property
        def description(self) -> str:
            return "Test graph tool"

        async def execute(self, spec: VisualizationSpec) -> GraphToolResult:
            executed_specs.append(spec)
            return GraphToolResult(
                title=spec.title,
                vis_type=spec.type,
                image_path="/tmp/mock_graph.png",
                svg_content="<svg><circle cx='10' cy='10' r='5'/></svg>",
                spec=spec,
            )

    agent = MathVisualAgent(graph_tool=_RecordingGraphTool())
    assert len(agent.tools) == 1
    assert agent.tools[0].name == "graph_generator"

    # Pre-synthesis: deduplicates and caps at 10 without slicing surrounding prose
    input_equations = [
        {"equation_number": f"Eq. {i}", "latex": f"x_{i} = {i}", "page_number": 2}
        for i in range(1, 13)
    ]
    packet = agent.prepare_math_evidence(input_equations, math_depth_guidance="Explain intuitively.")
    assert packet.has_equations is True
    assert packet.equation_count == 10
    formatted = packet.format_for_synthesizer()
    assert "Eq. 10" in formatted
    assert "Eq. 11" not in formatted

    # Post-synthesis: caps output equations to 10 and renders visualizations via GraphGeneratorTool
    raw_output = MathVisualOutput(
        equations=[
            EquationAnalysis(
                equation_id=f"eq_{i}",
                equation_number=f"Eq. {i}",
                latex=f"f_{i}(x) = x^{i}",
                meaning=f"Polynomial term {i}",
                variables=[],
                what_it_calculates=f"Computes x to power {i}",
                why_used="Feature scaling",
                mathematical_intuition=f"Raises x to {i}",
                parameter_effects="Controls curvature",
                methodology_connection="Layer normalization",
            )
            for i in range(1, 13)
        ],
        visualizations=[
            VisualizationSpec(
                type="function",
                title="Scaling Curve",
                expression="x**2",
                x_range=[-2.0, 2.0],
                description="Quadratic curve",
            )
        ],
        overall_mathematical_intuition="Overview",
    )

    finalized = await agent.finalize_and_render(raw_output, has_extracted_equations=True)
    assert len(finalized.equations) == 10
    assert len(executed_specs) == 1
    assert finalized.visualizations[0].svg_content == "<svg><circle cx='10' cy='10' r='5'/></svg>"
    assert finalized.visualizations[0].image_url == "/tmp/mock_graph.png"

    # Equation-free guard: clears hallucinated equations if Docling found none
    empty_packet = agent.prepare_math_evidence([])
    assert empty_packet.has_equations is False
    cleared = await agent.finalize_and_render(finalized, has_extracted_equations=False)
    assert cleared.equations == []


@pytest.mark.asyncio
async def test_visualization_stage_reuses_prerendered_tool_svg_regression(api_ctx):
    _, session_maker, _, storage = api_ctx
    tool_calls: List[str] = []

    class _FailIfCalledTool(IGraphGeneratorTool):
        @property
        def name(self) -> str:
            return "graph_generator"

        @property
        def description(self) -> str:
            return "Should not run when pre-rendered"

        async def execute(self, spec: VisualizationSpec) -> GraphToolResult:
            tool_calls.append(spec.title)
            raise AssertionError("VisualizationRenderingStage should reuse pre-rendered SVG")

    async with session_maker() as session:
        ctx = PipelineContext(
            session=session,
            paper_id="paper-vis-1",
            job_id="job-vis-1",
            analysis_results={
                "math_visuals": {
                    "visualizations": [
                        {
                            "type": "function",
                            "title": "Pre-rendered Curve",
                            "description": "Already rendered by MathVisualAgent",
                            "svg_content": "<svg id='pre-rendered'/>",
                            "image_url": "/tmp/pre.png",
                        }
                    ]
                }
            },
        )
        stage = VisualizationRenderingStage(storage=storage, graph_tool=_FailIfCalledTool())
        await stage.process(ctx)

    assert tool_calls == []
