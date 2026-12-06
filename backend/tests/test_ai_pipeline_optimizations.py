import asyncio
import inspect
import io
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import List, Optional, Type, TypeVar
from unittest.mock import AsyncMock, MagicMock

import pytest
from PIL import Image
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.future import select

import app.database.models  # noqa: F401
from app.agents.comprehension.comprehension_agent import ComprehensionAgent
from app.agents.mathematics.math_agent import MathVisualAgent
from app.agents.orchestrator.context_selector import InMemorySectionContextSelector
from app.agents.orchestrator.orchestrator_agent import OrchestratorAgent
from app.agents.related_works.related_works_agent import RelatedWorksGapsAgent
from app.agents.validator.validation_agent import ValidationAgent
from app.core.cache import InMemoryCacheService
from app.core.config import settings
from app.database.models.models import AgentRun, AnalysisJob, AnalysisResult, Figure, Paper, PaperSection
from app.database.session import Base
from app.domain.value_objects import (
    BackgroundProfileVO,
    ExtractedFigure,
    ImagePayload,
    ModelTier,
    ParsedDocument,
    ParsedSection,
    TokenUsage,
)
from app.providers.llm.base import BaseLLMProvider, StructuredResponse
from app.providers.llm.factory import LLMProviderFactory
from app.providers.llm.gemini_provider import GeminiMultimodalProvider
from app.providers.llm.langchain_provider import LangChainLLMProvider
from app.providers.llm.mock_provider import MockLLMProvider
from app.providers.llm.ollama_provider import OllamaMultimodalProvider
from app.schemas.schemas import ComprehensionDocument, ComprehensionSection
from app.services.document_parser import docling_parser, pdf_parser
from app.services.document_parser.docling_parser import DoclingDocumentParser
from app.services.document_parser.figure_filter import FigureFilterService
from app.services.results_service import AnalysisResultsService
from app.services.storage.file_storage_service import LocalDiskFileStorageService
from app.workers.pipeline.pipeline_context import PipelineContext
from app.workers.pipeline.pipeline_orchestrator import PaperAnalysisPipeline
from app.workers.pipeline.pipeline_stage import FigureFilterStage

T = TypeVar("T", bound=BaseModel)


def _make_png_bytes(width: int, height: int) -> bytes:
    import random
    rng = random.Random(42)
    raw_rgb = rng.randbytes(width * height * 3)
    img = Image.frombytes("RGB", (width, height), raw_rgb)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


class _RecordingProvider(BaseLLMProvider):
    """Spy provider capturing prompts, images, thinking_mode, and returning custom structured outputs."""

    def __init__(self, responses: List[BaseModel], model_name: str = "spy-model") -> None:
        self.model_name = model_name
        self._responses = list(responses)
        self.calls: list[dict] = []

    async def generate(self, prompt: str, system_prompt=None, temperature=0.2, images=None, thinking_mode="off") -> str:
        return "ok"

    async def generate_structured(
        self, prompt: str, response_model: Type[T], system_prompt=None, temperature=0.1, images=None, thinking_mode="off"
    ) -> T:
        self.calls.append({
            "prompt": prompt,
            "system_prompt": system_prompt,
            "response_model": response_model.__name__,
            "images": list(images or []),
            "thinking_mode": thinking_mode,
        })
        return self._responses.pop(0)  # type: ignore

    async def generate_structured_with_usage(
        self, prompt: str, response_model: Type[T], system_prompt=None, temperature=0.1, images=None, thinking_mode="off"
    ) -> StructuredResponse[T]:
        data = await self.generate_structured(prompt, response_model, system_prompt, temperature, images, thinking_mode)
        return StructuredResponse(
            data=data,
            usage=TokenUsage(input_tokens=512, output_tokens=200, thinking_tokens=64, is_estimated=False),
            model_name=self.model_name,
        )


# --- Item 2: Pure Python ValidationAgent + Feedback-Driven Retry ---

@pytest.mark.asyncio
async def test_validation_agent_python_only_checks_and_feedback_retry():
    bad_doc = ComprehensionDocument(
        paper_title="Attention",
        executive_takeaway="Unbalanced $x + y math formula",
        sections=[
            ComprehensionSection(order=1, title="Problem", summary="Summary 1", figure_ids=["Fig. 99"], source_pages=[1]),
            ComprehensionSection(order=2, title="Method", summary="Summary 2", figure_ids=[], source_pages=[2]),
            ComprehensionSection(order=3, title="Findings", summary="Summary 3", figure_ids=[], source_pages=[3]),
            ComprehensionSection(order=4, title="Limits", summary="Summary 4", figure_ids=[], source_pages=[4]),
        ],
    )
    good_doc = ComprehensionDocument(
        paper_title="Attention",
        executive_takeaway="Balanced $x + y$ formula summary.",
        sections=[
            ComprehensionSection(order=1, title="Problem", summary="Clear problem statement.", figure_ids=["Fig. 1"], source_pages=[1]),
            ComprehensionSection(order=2, title="Method", summary="Clear methodology.", figure_ids=[], source_pages=[2]),
            ComprehensionSection(order=3, title="Findings", summary="Clear results.", figure_ids=[], source_pages=[3]),
            ComprehensionSection(order=4, title="Limits", summary="Clear limitations.", figure_ids=[], source_pages=[4]),
        ],
    )

    validator = ValidationAgent()
    res = validator.validate_comprehension(bad_doc, available_figure_ids={"Fig. 1"})
    assert res.passed is False
    assert any("Fig. 99" in issue for issue in res.issues)
    assert any("Unbalanced '$'" in issue for issue in res.issues)

    # Verify Orchestrator retries with validation feedback injected into retry prompt (and makes ZERO validator LLM calls)
    spy = _RecordingProvider([bad_doc, good_doc])
    comp_agent = ComprehensionAgent(llm_provider=spy)
    orch = OrchestratorAgent(db=None, comprehension_agent=comp_agent, validator=validator)

    parsed = ParsedDocument(
        title="Attention",
        authors=["Vaswani"],
        abstract="Self-attention",
        page_count=10,
        sections=[ParsedSection("1", "Introduction", 1, 2, "Transformers rely on self-attention.")],
        raw_text="Transformers rely on self-attention.",
        markdown="# Attention\nTransformers rely on self-attention.",
    )
    img = ImagePayload("Fig. 1", "Architecture", "image/webp", b"webp", 200, 200)
    out = await orch.run_phase1_comprehension(paper_id="p1", doc=parsed, images=[img])

    assert len(spy.calls) == 2
    assert "PREVIOUS ATTEMPT FAILED VALIDATION" in spy.calls[1]["prompt"]
    assert "Fig. 99" in spy.calls[1]["prompt"]
    assert out["validation_status"]["passed"] is True
    # Confirm real provider token accounting (not word-split estimation)
    assert out["telemetry"][0].usage.input_tokens == 512
    assert out["telemetry"][0].usage.billable_output_tokens == 264
    assert out["telemetry"][0].usage.is_estimated is False


# --- Item 3: In-Memory Section Context Selector (Zero VectorRetriever Race) ---

def test_in_memory_context_selector_matches_math_and_related_sections():
    doc = ParsedDocument(
        title="Test Paper",
        authors=[],
        abstract="",
        page_count=6,
        sections=[
            ParsedSection("1", "Introduction", 1, 1, "Motivation and problem overview."),
            ParsedSection("2", "Related Work", 2, 2, "Prior literature and baseline comparisons."),
            ParsedSection("3", "Mathematical Formulation & Loss", 3, 4, "Optimization objective and gradient proofs."),
            ParsedSection("4", "Limitations & Future Work", 5, 6, "Open research gaps and dataset assumptions."),
        ],
        raw_text="",
        markdown="",
    )
    selector = InMemorySectionContextSelector()
    math_ctx = selector.select_context(doc, topic="math", top_k=2)
    related_ctx = selector.select_context(doc, topic="related_works", top_k=2)

    assert "Mathematical Formulation" in math_ctx[0]
    assert any("Related Work" in s for s in related_ctx)
    assert any("Limitations" in s for s in related_ctx)


# --- Item 4: Model Tiering, Connection Pooling, LangChain/Gemini/Ollama Wiring ---

def test_model_tiering_provider_pooling_and_usage_extraction(monkeypatch):
    LLMProviderFactory.reset_pool()
    monkeypatch.setattr(settings, "LLM_PROVIDER", "openai")
    monkeypatch.setattr(settings, "LLM_MODEL", "gpt-5")
    monkeypatch.setattr(settings, "LLM_FAST_PROVIDER", "openai")
    monkeypatch.setattr(settings, "LLM_FAST_MODEL", "gpt-4o-mini")
    monkeypatch.setattr(settings, "LLM_API_KEY", "mock_key")

    p1 = LLMProviderFactory.create(tier=ModelTier.PRIMARY)
    p2 = LLMProviderFactory.create(tier=ModelTier.PRIMARY)
    fast = LLMProviderFactory.create(tier=ModelTier.FAST)

    assert p1 is p2  # pooled reuse
    assert p1.model_name == "gpt-5"
    assert fast.model_name == "gpt-4o-mini"
    assert p1 is not fast

    # Verify LangChain temperature & thinking_mode kwargs per provider
    oa = LangChainLLMProvider(provider="openai", model="o3-mini", api_key="mock_key")
    assert oa.build_model_kwargs(0.2, "off")["temperature"] == 0.2
    assert oa.build_model_kwargs(0.2, "high")["reasoning_effort"] == "high"

    anth = LangChainLLMProvider(provider="anthropic", model="claude-3-7-sonnet", api_key="mock_key")
    anth_on = anth.build_model_kwargs(0.1, "medium")
    assert anth_on["temperature"] == 1.0
    assert anth_on["thinking"] == {"type": "enabled", "budget_tokens": 4096}
    assert anth.build_model_kwargs(0.3, "off")["temperature"] == 0.3

    # Verify real usage extraction across LangChain, Gemini, and Ollama
    lc_usage = LangChainLLMProvider.extract_usage(
        SimpleNamespace(usage_metadata={"input_tokens": 100, "output_tokens": 80, "output_token_details": {"reasoning": 30}})
    )
    assert lc_usage is not None and lc_usage.input_tokens == 100 and lc_usage.thinking_tokens == 30 and lc_usage.output_tokens == 50

    gem_usage = GeminiMultimodalProvider.extract_usage(
        SimpleNamespace(usage_metadata=SimpleNamespace(prompt_token_count=300, candidates_token_count=120, thoughts_token_count=40, total_token_count=460))
    )
    assert gem_usage is not None and gem_usage.input_tokens == 300 and gem_usage.thinking_tokens == 40 and gem_usage.total_tokens == 460

    ol_usage = OllamaMultimodalProvider.extract_usage({"prompt_eval_count": 210, "eval_count": 95})
    assert ol_usage is not None and ol_usage.input_tokens == 210 and ol_usage.output_tokens == 95

    LLMProviderFactory.reset_pool()


@pytest.mark.asyncio
async def test_ollama_provider_reuses_http_client_and_caps_concurrency():
    provider = OllamaMultimodalProvider(model="qwen3.5:9b", max_concurrency=1)
    c1 = provider._get_http_client()
    c2 = provider._get_http_client()
    assert c1 is c2
    assert provider.max_concurrency == 1
    await provider.aclose()


# --- Item 5: Single-Pass Docling (No PyMuPDF) + Conditional OCR + WebP Compression ---

def test_pymupdf_removed_from_document_parsers():
    assert "pymupdf" not in inspect.getsource(docling_parser)
    assert "fitz" not in inspect.getsource(docling_parser)
    assert "pymupdf" not in inspect.getsource(pdf_parser)
    assert "fitz" not in inspect.getsource(pdf_parser)


def test_docling_single_pass_and_conditional_ocr(tmp_path: Path):
    pdf_file = tmp_path / "sample.pdf"
    pdf_file.write_bytes(b"%PDF-1.4 dummy")

    pic_img = Image.new("RGB", (300, 200), color=(40, 120, 200))
    fake_pic = SimpleNamespace(
        get_image=lambda _doc: pic_img,
        caption_text=lambda _doc: "Figure 1: Architecture overview",
        prov=[SimpleNamespace(page_no=2)],
    )
    rich_markdown = (
        "# Neural Scaling Laws\n"
        "Alice Smith, Bob Jones\n\n"
        "## Abstract\n"
        "We analyze empirical scaling laws across transformer model sizes and datasets.\n\n"
        "## 1. Introduction\n"
        "Scaling compute predictably lowers cross-entropy loss across orders of magnitude.\n\n"
        "## References\n"
        "[1] Vaswani et al. \"Attention Is All You Need.\" NeurIPS 2017.\n"
    )
    ocr_calls: list[bool] = []

    class _FakeConverter:
        def __init__(self, do_ocr: bool, sparse_first: bool = False) -> None:
            self.do_ocr = do_ocr
            self.sparse_first = sparse_first

        def convert(self, _path: str):
            ocr_calls.append(self.do_ocr)
            md = "   " if (self.sparse_first and not self.do_ocr) else rich_markdown
            dl_doc = SimpleNamespace(
                export_to_markdown=lambda: md,
                pages={1: {}, 2: {}},
                pictures=[fake_pic],
                texts=[SimpleNamespace(label="formula", text=r"L(N) = (N_c / N)^{\alpha}", prov=[SimpleNamespace(page_no=1)])],
            )
            return SimpleNamespace(document=dl_doc)

    # Case A: Digital PDF -> single pass, OCR NOT triggered
    parser_digital = DoclingDocumentParser(converter_factory=lambda do_ocr: _FakeConverter(do_ocr, sparse_first=False))
    doc_digital = parser_digital.parse(str(pdf_file))
    assert ocr_calls == [False]
    assert doc_digital.ocr_applied is False
    assert doc_digital.title == "Neural Scaling Laws"
    assert doc_digital.page_count == 2
    assert len(doc_digital.figures) == 1
    assert len(doc_digital.equations) >= 1

    # Case B: Scanned PDF (sparse text on first pass) -> triggers conditional OCR pass
    ocr_calls.clear()
    parser_scanned = DoclingDocumentParser(converter_factory=lambda do_ocr: _FakeConverter(do_ocr, sparse_first=True))
    doc_scanned = parser_scanned.parse(str(pdf_file))
    assert ocr_calls == [False, True]
    assert doc_scanned.ocr_applied is True
    assert doc_scanned.title == "Neural Scaling Laws"


@pytest.mark.asyncio
async def test_figure_filter_compresses_to_webp_and_saves_compressed_bytes(tmp_path: Path):
    raw_png = _make_png_bytes(1600, 1200)
    fig = ExtractedFigure("Fig. 1", "Key diagram", raw_png, 1600, 1200, page_number=1)

    flt = FigureFilterService(min_edge_px=150, max_edge_px=1024, max_figures=10, output_format="WEBP", quality=85)
    payloads, indices = flt.filter_and_resize([fig])
    assert indices == [0]
    assert payloads[0].mime_type == "image/webp"
    assert max(payloads[0].width_px, payloads[0].height_px) == 1024
    assert len(payloads[0].data_bytes) < len(raw_png)

    # Verify FigureFilterStage writes compressed .webp bytes to disk via storage
    storage = LocalDiskFileStorageService(base_storage_dir=str(tmp_path))
    stage = FigureFilterStage(figure_filter=flt, storage=storage)
    mock_session = AsyncMock(); mock_session.add = MagicMock()
    ctx = PipelineContext(
        session=mock_session,
        paper_id="paper-webp",
        job_id="job-webp",
        parsed_doc=ParsedDocument(
            title="WebP Test", authors=[], abstract="", page_count=1, sections=[], raw_text="", figures=[fig]
        ),
    )
    await stage.process(ctx)
    saved_file = tmp_path / "figures" / "paper-webp" / "fig_1.webp"
    assert saved_file.exists()
    assert saved_file.stat().st_size == len(payloads[0].data_bytes)


# --- Items 1 & 6: 2-Phase Pipeline & Async Multimodal Profile Regeneration ---

@pytest.mark.asyncio
async def test_two_phase_pipeline_delivers_phase1_then_enriches_phase2(tmp_path: Path):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    mock_llm = MockLLMProvider()
    doc = ParsedDocument(
        title="Deep Residual Learning",
        authors=["He et al."],
        abstract="Residual shortcuts.",
        page_count=9,
        sections=[
            ParsedSection("1", "Introduction", 1, 2, "Deep networks suffer degradation."),
            ParsedSection("2", "Methodology", 3, 5, "y = F(x) + x residual block."),
            ParsedSection("3", "Related Work", 6, 8, "VGG and Highway networks."),
        ],
        raw_text="Residual shortcuts.",
        markdown="# Deep Residual Learning\nResidual shortcuts.",
        equations=[{"equation_number": "Eq. 1", "raw_text": "y = F(x) + x", "latex": r"y = F(x) + x", "page_number": 3}],
        citations=[{"citation_key": "[1]", "title": "VGG", "raw_reference": "Simonyan et al."}],
    )

    class _FakeParser:
        def parse(self, _file_path: str) -> ParsedDocument:
            return doc

    pdf_file = tmp_path / "resnet.pdf"
    pdf_file.write_bytes(b"%PDF-1.4")

    async with session_maker() as seed_db:
        paper = Paper(id="p-2phase", title="Untitled Paper", file_path=str(pdf_file), file_size_bytes=10)
        job = AnalysisJob(id="j-2phase", paper_id="p-2phase", status="UPLOADING")
        seed_db.add_all([paper, job])
        await seed_db.commit()

    from app.workers.pipeline.pipeline_stage import (
        DoclingParsingStage,
        MultiAgentAnalysisStage,
        PersistenceStage,
    )

    orch = OrchestratorAgent(
        comprehension_agent=ComprehensionAgent(llm_provider=mock_llm),
        math_agent=MathVisualAgent(llm_provider=mock_llm),
        related_agent=RelatedWorksGapsAgent(llm_provider=mock_llm),
    )
    # Use default two-phase flow with fake parser injected
    pipeline = PaperAnalysisPipeline(cache=InMemoryCacheService(), enable_phase2_enrichment=True)
    pipeline._stages[0] = DoclingParsingStage(parser=_FakeParser())
    pipeline._stages[2] = MultiAgentAnalysisStage(orchestrator=orch)

    async with session_maker() as run_db:
        await pipeline.execute("j-2phase", run_db)

    # Immediately after execute(), Phase 1 is COMPLETED with 4-5 sections
    async with session_maker() as check1_db:
        job_row = (await check1_db.execute(select(AnalysisJob).where(AnalysisJob.id == "j-2phase"))).scalar_one()
        res_row = (await check1_db.execute(select(AnalysisResult).where(AnalysisResult.paper_id == "p-2phase"))).scalar_one()
        assert job_row.status == "COMPLETED"
        assert 4 <= res_row.section_count <= 5
        assert res_row.comprehension_document.get("sections")

    # Wait for Phase 2 async enrichment to populate math_visuals & related_research
    await pipeline.wait_for_background_tasks()

    async with session_maker() as check2_db:
        res_row = (await check2_db.execute(select(AnalysisResult).where(AnalysisResult.paper_id == "p-2phase"))).scalar_one()
        runs = list((await check2_db.execute(select(AgentRun).where(AgentRun.paper_id == "p-2phase"))).scalars().all())
        assert res_row.math_visuals.get("equations")
        assert res_row.related_research.get("related_works")
        agent_names = {r.agent_name for r in runs}
        assert "SectionOverviewAgent" not in agent_names
        assert "ValidationAgent" not in agent_names  # 0 LLM calls for validator
        assert {"ComprehensionAgent", "MathVisualAgent", "RelatedWorksGapsAgent"}.issubset(agent_names)

    await engine.dispose()


@pytest.mark.asyncio
async def test_async_regeneration_reloads_persisted_figures_and_logs_agent_run(tmp_path: Path):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)

    storage = LocalDiskFileStorageService(base_storage_dir=str(tmp_path))
    fig_path = await storage.save_figure("p-regen", "fig_1.webp", b"fake-webp-bytes")

    async with session_maker() as db:
        db.add(Paper(id="p-regen", title="Paper With Figures", file_path="/tmp/a.pdf", file_size_bytes=50, page_count=6))
        db.add(PaperSection(paper_id="p-regen", section_number="1", title="Intro", raw_content="Key findings", order_index=0))
        db.add(Figure(paper_id="p-regen", figure_number="Fig. 1", caption="Main architecture", image_path=fig_path, width_px=512, height_px=384, sent_to_llm=True, page_number=2))
        db.add(Figure(paper_id="p-regen", figure_number="Fig. 2", caption="Ignored icon", image_path=fig_path, width_px=50, height_px=50, sent_to_llm=False, page_number=1))
        db.add(AnalysisJob(id="j-regen", paper_id="p-regen", status="QUEUED"))
        await db.commit()

    valid_doc = await MockLLMProvider().generate_structured("test", ComprehensionDocument)
    spy = _RecordingProvider([valid_doc], model_name="multimodal-primary")
    comp_agent = ComprehensionAgent(llm_provider=spy)
    profile = BackgroundProfileVO(academic_level="PhD", domain_familiarity="Expert")

    await AnalysisResultsService.execute_regeneration_job(
        job_id="j-regen",
        paper_id="p-regen",
        profile=profile,
        session_maker=session_maker,
        cache=InMemoryCacheService(),
        storage_service=storage,
        comprehension_agent=comp_agent,
    )

    assert len(spy.calls) == 1
    # Confirmed multimodal: reloaded the sent_to_llm=True figure (and skipped sent_to_llm=False)
    assert len(spy.calls[0]["images"]) == 1
    assert spy.calls[0]["images"][0].figure_id == "Fig. 1"
    assert spy.calls[0]["images"][0].mime_type == "image/webp"

    async with session_maker() as verify_db:
        job = (await verify_db.execute(select(AnalysisJob).where(AnalysisJob.id == "j-regen"))).scalar_one()
        result = (await verify_db.execute(select(AnalysisResult).where(AnalysisResult.paper_id == "p-regen"))).scalar_one()
        runs = list((await verify_db.execute(select(AgentRun).where(AgentRun.paper_id == "p-regen"))).scalars().all())
        assert job.status == "COMPLETED"
        assert result.profile_hash == profile.profile_hash()
        assert result.model_used == "multimodal-primary"
        assert len(runs) == 1
        assert runs[0].input_tokens == 512
        assert runs[0].output_tokens == 264

    await engine.dispose()