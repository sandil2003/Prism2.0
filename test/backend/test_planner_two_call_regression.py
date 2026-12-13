"""Regression tests for the Pure 2-Call Planner Architecture, Planning Tools, and Deterministic Auto-Repair."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Type, TypeVar

import pytest
from pydantic import BaseModel

from app.agents.comprehension.comprehension_agent import ComprehensionAgent
from app.agents.mathematics.math_agent import MathVisualAgent
from app.agents.orchestrator.orchestrator_agent import OrchestratorAgent
from app.agents.planner.planner_agent import PlannerAgent
from app.agents.related_works.related_works_agent import RelatedWorksGapsAgent
from app.agents.validator.validation_agent import ValidationAgent
from app.domain.value_objects import (
    BackgroundProfileVO,
    ImagePayload,
    ParsedDocument,
    ParsedSection,
    TokenUsage,
)
from app.providers.llm.base import BaseLLMProvider, StructuredResponse
from app.providers.llm.mock_provider import MockLLMProvider
from app.providers.research.research_provider import IResearchProvider
from app.schemas.schemas import (
    ComprehensionDocument,
    ComprehensionSection,
    ExecutionPlan,
    MathVisualOutput,
    PlannedSection,
    RelatedWorksGapsOutput,
    UnifiedAnalysisOutput,
    VisualizationSpec,
)
from app.services.planning_tools import (
    AcademicLiteratureSearchTool,
    CitationMetadataEnricherTool,
    IPlanningTool,
    SectionEvidenceTool,
    ToolRegistry,
    ToolResult,
)
from app.services.visualization.graph_tool import GraphToolResult, IGraphGeneratorTool

pytestmark = pytest.mark.regression

T = TypeVar("T", bound=BaseModel)


class _CountingMockLLM(BaseLLMProvider):
    """Wraps MockLLMProvider while recording every structured LLM invocation."""

    model_name = "counting-mock"

    def __init__(self, inner: Optional[MockLLMProvider] = None) -> None:
        self._inner = inner or MockLLMProvider()
        self.calls: List[str] = []
        self.prompts: List[str] = []

    async def generate(self, prompt, system_prompt=None, temperature=0.2, images=None, thinking_mode="off"):
        return await self._inner.generate(prompt, system_prompt, temperature, images, thinking_mode)

    async def generate_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> T:
        self.calls.append(response_model.__name__)
        self.prompts.append(prompt)
        return await self._inner.generate_structured(
            prompt, response_model, system_prompt, temperature, images, thinking_mode
        )


class _StubResearchProvider(IResearchProvider):
    async def search_semantic_scholar(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        return [
            {
                "title": f"Follow-up Study on {query}",
                "authors": ["J. Doe"],
                "year": 2024,
                "venue": "ICLR",
                "citation_count": 42,
                "abstract": "Evaluates scalability trade-offs.",
                "doi": "10.1000/test-s2",
                "source": "semantic_scholar",
            }
        ]

    async def search_openalex(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        return [
            {
                "title": f"Foundations of {query}",
                "authors": ["A. Smith"],
                "year": 2023,
                "venue": "NeurIPS",
                "citation_count": 120,
                "abstract": "Establishes theoretical guarantees.",
                "doi": "10.1000/test-oa",
                "source": "openalex",
            }
        ]


class _StubWebConceptTool(IPlanningTool):
    @property
    def name(self) -> str:
        return "web_concept_search"

    @property
    def description(self) -> str:
        return "Stub web concept search"

    async def execute(self, queries=(), **kwargs) -> ToolResult:
        items = tuple(
            {"concept": q, "title": q, "summary": f"Plain-language definition of {q}.", "source": "stub"}
            for q in queries
        )
        return ToolResult(tool_name=self.name, success=True, summary="Stub definitions", items=items)


class _StubGraphTool(IGraphGeneratorTool):
    @property
    def name(self) -> str:
        return "graph_generator"

    @property
    def description(self) -> str:
        return "Stub graph generator"

    async def execute(self, spec: VisualizationSpec) -> GraphToolResult:
        return GraphToolResult(
            title=spec.title,
            vis_type=spec.type,
            image_path="/tmp/planned_graph.png",
            svg_content="<svg data-testid='stub-svg'/>",
            spec=spec,
        )


def _sample_doc() -> ParsedDocument:
    return ParsedDocument(
        title="Deep Residual Learning for Image Recognition",
        authors=["Kaiming He", "Xiangyu Zhang"],
        abstract="Residual networks ease the training of substantially deeper architectures.",
        page_count=9,
        sections=[
            ParsedSection("1", "Introduction", 1, 2, "Deeper neural networks exhibit a degradation problem."),
            ParsedSection("3", "Deep Residual Learning", 3, 5, "We fit a residual mapping F(x) = H(x) - x."),
            ParsedSection(
                "5",
                "Limitations and Future Work",
                8,
                9,
                "A key limitation is mild overfitting at 1202 layers on CIFAR-10. We leave pre-activation analysis to future work.",
            ),
        ],
        equations=[{"equation_number": "Eq. 1", "latex": r"y = \mathcal{F}(x, \{W_i\}) + x", "page_number": 3}],
        citations=[{"citation_key": "[1]", "title": "Very Deep Convolutional Networks", "year": 2014}],
        raw_text="Deeper neural networks exhibit a degradation problem. Residual learning solves this.",
        markdown="# Deep Residual Learning\n\nDeeper neural networks exhibit a degradation problem.",
    )


@pytest.mark.asyncio
async def test_pure_two_call_planner_architecture_executes_exactly_two_llm_calls_regression():
    counting_llm = _CountingMockLLM()
    stub_research = _StubResearchProvider()
    registry = ToolRegistry(
        tools=[
            AcademicLiteratureSearchTool(research_provider=stub_research, enabled=True),
            _StubWebConceptTool(),
            SectionEvidenceTool(),
            CitationMetadataEnricherTool(research_provider=stub_research, enabled=True),
        ]
    )

    orchestrator = OrchestratorAgent(
        tool_registry=registry,
        planner_agent=PlannerAgent(llm_provider=counting_llm, tool_registry=registry),
        comprehension_agent=ComprehensionAgent(llm_provider=counting_llm),
        math_agent=MathVisualAgent(graph_tool=_StubGraphTool()),
        related_agent=RelatedWorksGapsAgent(tool_registry=registry),
        validator=ValidationAgent(),
    )

    profile = BackgroundProfileVO(academic_level="Undergraduate", math_comfort_level="Intermediate")
    result = await orchestrator.run_planned_analysis(
        paper_id="paper-2call",
        doc=_sample_doc(),
        profile=profile,
        images=[],
    )

    # Strictly 2 LLM calls total: Call #1 ExecutionPlan + Call #2 UnifiedAnalysisOutput
    assert counting_llm.calls == ["ExecutionPlan", "UnifiedAnalysisOutput"]
    assert len(result["telemetry"]) == 2
    assert [t.agent_name for t in result["telemetry"]] == ["PlannerAgent", "ComprehensionAgent"]

    # Call #2 prompt received grounded non-LLM evidence (web concepts, external literature, limitation quotes)
    call2_prompt = counting_llm.prompts[1]
    assert "Plain-language definition of Vanishing gradient problem" in call2_prompt
    assert "Follow-up Study on deep residual learning image recognition" in call2_prompt
    assert "mild overfitting at 1202 layers" in call2_prompt

    # All three workspace domains populated in one pass with rendered SVG visuals
    assert 4 <= result["section_count"] <= 8
    assert len(result["math_visuals"]["equations"]) == 1
    assert result["math_visuals"]["visualizations"][0]["svg_content"] == "<svg data-testid='stub-svg'/>"
    assert len(result["related_research"]["author_stated_gaps"]) >= 1
    assert result["validation_status"]["passed"] is True


@pytest.mark.asyncio
async def test_planner_agent_adapts_to_profile_and_allows_up_to_8_sections_regression():
    llm = MockLLMProvider()
    planner = PlannerAgent(llm_provider=llm)
    doc = _sample_doc()

    ug_plan = await planner.plan(
        doc=doc,
        profile=BackgroundProfileVO(academic_level="Undergraduate", math_comfort_level="Intermediate"),
    )
    phd_plan = await planner.plan(
        doc=doc,
        profile=BackgroundProfileVO(academic_level="PhD", math_comfort_level="Expert"),
    )

    assert 4 <= len(ug_plan.planned_sections) <= 8
    assert len(ug_plan.web_concept_queries) >= 1
    assert phd_plan.web_concept_queries == []
    assert "undergraduate" in ug_plan.pedagogical_strategy.lower()
    assert "expert" in phd_plan.pedagogical_strategy.lower()


@pytest.mark.asyncio
async def test_deterministic_auto_repair_prevents_unnecessary_retry_llm_call_regression():
    """Hallucinated figure IDs, out-of-range pages, and non-sequential order are repaired without a 3rd LLM call."""
    calls: List[str] = []

    class _SloppySynthesizerLLM(BaseLLMProvider):
        model_name = "sloppy-mock"

        async def generate(self, prompt, system_prompt=None, temperature=0.2, images=None, thinking_mode="off"):
            return ""

        async def generate_structured(
            self, prompt, response_model, system_prompt=None, temperature=0.1, images=None, thinking_mode="off"
        ):
            calls.append(response_model.__name__)
            if response_model is ExecutionPlan:
                return ExecutionPlan(
                    pedagogical_strategy="Clear paper-faithful breakdown.",
                    planned_sections=[
                        PlannedSection(order=1, title="Problem", objective="Explain problem"),
                        PlannedSection(order=2, title="Method", objective="Explain method"),
                        PlannedSection(order=3, title="Experiments", objective="Explain results"),
                        PlannedSection(order=4, title="Ablations", objective="Explain ablations"),
                        PlannedSection(order=5, title="Analysis", objective="Explain analysis"),
                        PlannedSection(order=6, title="Limitations", objective="Explain limits"),
                    ],
                )
            return UnifiedAnalysisOutput(
                comprehension_document=ComprehensionDocument(
                    paper_title="Deep Residual Learning for Image Recognition",
                    executive_takeaway="Residual shortcuts solve deep network degradation.",
                    sections=[
                        ComprehensionSection(
                            order=i,
                            title=f"Paper Section {i}",
                            summary="Deep residual networks use identity shortcuts to overcome degradation.",
                            figure_ids=["fig_hallucinated_99", "fig_1"],
                            source_pages=[1, 999],
                        )
                        for i in (1, 3, 4, 5, 6, 8)
                    ],
                ),
                math_visuals=MathVisualOutput(overall_mathematical_intuition="Residual math", equations=[]),
                related_research=RelatedWorksGapsOutput(),
            )

        async def generate_structured_with_usage(
            self, prompt, response_model, system_prompt=None, temperature=0.1, images=None, thinking_mode="off"
        ):
            data = await self.generate_structured(
                prompt, response_model, system_prompt, temperature, images, thinking_mode
            )
            return StructuredResponse(data=data, usage=TokenUsage(input_tokens=10, output_tokens=10), model_name=self.model_name)

    sloppy = _SloppySynthesizerLLM()
    registry = ToolRegistry(tools=[SectionEvidenceTool()])
    orchestrator = OrchestratorAgent(
        tool_registry=registry,
        planner_agent=PlannerAgent(llm_provider=sloppy, tool_registry=registry),
        comprehension_agent=ComprehensionAgent(llm_provider=sloppy),
        math_agent=MathVisualAgent(graph_tool=_StubGraphTool()),
        related_agent=RelatedWorksGapsAgent(tool_registry=registry),
        validator=ValidationAgent(),
    )

    valid_img = ImagePayload(
        figure_id="fig_1",
        caption="Residual block",
        mime_type="image/webp",
        data_bytes=b"WEBP",
        width_px=256,
        height_px=256,
    )
    res = await orchestrator.run_planned_analysis(
        paper_id="paper-repair",
        doc=_sample_doc(),
        images=[valid_img],
    )

    # Zero retry calls: strictly 2 calls even though Call #2 emitted hallucinated figure IDs & page 999
    assert calls == ["ExecutionPlan", "UnifiedAnalysisOutput"]
    assert res["section_count"] == 6
    assert res["validation_status"]["passed"] is True
    for idx, sec in enumerate(res["comprehension_document"]["sections"], start=1):
        assert sec["order"] == idx
        assert sec["figure_ids"] == ["fig_1"]
        assert sec["source_pages"] == [1]


def test_prompt_builders_structure_4_to_8_bounds_and_prefix_caching_regression():
    """Verify XML prompt structure, 4-8 section bounds, GraphGeneratorTool syntax guidance, and no 4-5 bias."""
    from pydantic import ValidationError
    from app.agents.prompts import PlannerPromptBuilder, SynthesisPromptBuilder

    # ExecutionPlan strictly enforces 4..8 planned sections (rejects 3 and 9)
    with pytest.raises(ValidationError):
        ExecutionPlan(
            pedagogical_strategy="Too short",
            planned_sections=[
                PlannedSection(order=i, title=f"Sec {i}", objective="Obj") for i in range(1, 4)
            ],
        )
    with pytest.raises(ValidationError):
        ExecutionPlan(
            pedagogical_strategy="Too long",
            planned_sections=[
                PlannedSection(order=i, title=f"Sec {i}", objective="Obj") for i in range(1, 10)
            ],
        )

    ug = BackgroundProfileVO(academic_level="Undergraduate", math_comfort_level="Conceptual")
    phd = BackgroundProfileVO(academic_level="PhD", math_comfort_level="Advanced")

    planner_prompt = PlannerPromptBuilder().build_system_prompt(
        tool_catalog="- `academic_literature_search`: Search papers",
        profile=ug,
    )
    assert "<role>" in planner_prompt and "<planning_rules>" in planner_prompt
    assert "<reader_profile>" in planner_prompt
    assert "4 to 8 sections" in planner_prompt
    assert "4-5" not in planner_prompt
    assert planner_prompt.index("<planning_rules>") < planner_prompt.index("<reader_profile>")

    synth_builder = SynthesisPromptBuilder()
    unified_sys = synth_builder.build_unified_system_prompt(profile=phd)
    summary_sys = synth_builder.build_summary_only_system_prompt(profile=phd)

    for sys_prompt in (unified_sys, summary_sys):
        assert "<summary_contract>" in sys_prompt
        assert "<grounding_and_safety>" in sys_prompt
        assert "<reader_profile>" in sys_prompt
        assert "between 4 and 8 sections" in sys_prompt
        assert "4-5" not in sys_prompt
        assert sys_prompt.index("STRICT OUTPUT RULE") < sys_prompt.index("<reader_profile>")

    assert "<math_contract>" in unified_sys
    assert "<related_works_contract>" in unified_sys
    assert "nodes_and_edges" in unified_sys
    assert "x_range" in unified_sys
