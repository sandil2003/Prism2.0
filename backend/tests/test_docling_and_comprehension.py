import io
import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from PIL import Image
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.database.models  # noqa: F401
from app.agents.comprehension.comprehension_agent import ComprehensionAgent
from app.agents.validator.validation_agent import ValidationAgent
from app.api.dependencies import get_cache, get_db_session
from app.core.cache import InMemoryCacheService
from app.database.models.models import AnalysisResult, Paper
from app.database.session import Base
from app.domain.value_objects import BackgroundProfileVO, ExtractedFigure, ImagePayload, ParsedDocument, ParsedSection
from app.main import app
from app.providers.llm.gemini_provider import GeminiMultimodalProvider
from app.providers.llm.mock_provider import MockLLMProvider
from app.providers.llm.ollama_provider import OllamaMultimodalProvider
from app.schemas.schemas import ComprehensionDocument, ComprehensionSection
from app.services.document_parser.figure_filter import FigureFilterService


def _make_png_bytes(width: int, height: int) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color=(20, 90, 160)).save(buf, format="PNG")
    return buf.getvalue()


def test_figure_filter_drops_tiny_resizes_and_caps():
    tiny = ExtractedFigure("Fig. 0", "Logo", _make_png_bytes(80, 80), 80, 80, page_number=1)
    huge = ExtractedFigure("Fig. 1", "Architecture diagram", _make_png_bytes(2048, 1024), 2048, 1024, page_number=2)
    others = [
        ExtractedFigure(f"Fig. {i}", f"Plot {i}", _make_png_bytes(400, 300), 400, 300, page_number=3)
        for i in range(2, 15)
    ]

    flt = FigureFilterService(min_edge_px=150, max_edge_px=1024, max_figures=10)
    payloads, indices = flt.filter_and_resize([tiny, huge] + others)

    assert len(payloads) == 10
    assert 0 not in indices  # tiny 80x80 dropped
    assert 1 in indices      # captioned huge figure prioritized
    huge_payload = payloads[0]
    assert max(huge_payload.width_px, huge_payload.height_px) == 1024


def test_comprehension_document_strict_4_to_5_sections_validator():
    def _sec(i: int) -> ComprehensionSection:
        return ComprehensionSection(order=i, title=f"Section {i}", summary="Clear summary")

    # 3 sections rejected
    with pytest.raises(ValidationError):
        ComprehensionDocument(paper_title="Test", executive_takeaway="Takeaway", sections=[_sec(1), _sec(2), _sec(3)])

    # 6 sections rejected
    with pytest.raises(ValidationError):
        ComprehensionDocument(
            paper_title="Test",
            executive_takeaway="Takeaway",
            sections=[_sec(i) for i in range(1, 7)],
        )

    # 4 and 5 sections accepted
    doc4 = ComprehensionDocument(paper_title="Test", executive_takeaway="Takeaway", sections=[_sec(i) for i in range(1, 5)])
    assert len(doc4.sections) == 4
    val = ValidationAgent.validate_comprehension_structure(doc4)
    assert val.passed is True


def test_ollama_and_gemini_multimodal_thinking_payloads():
    img = ImagePayload("Fig. 1", "Transformer block", "image/png", _make_png_bytes(200, 200), 200, 200)

    ollama = OllamaMultimodalProvider(model="qwen3.5:9b", num_ctx=24576)
    payload_on = ollama.build_payload(
        "Explain paper", "System", 0.1, [img], thinking_mode="medium", response_model=ComprehensionDocument
    )
    assert payload_on["think"] is True
    assert payload_on["options"]["num_ctx"] == 24576
    assert len(payload_on["messages"][1]["images"]) == 1
    assert "properties" in payload_on["format"]

    payload_off = ollama.build_payload("Explain paper", "System", 0.1, None, thinking_mode="off")
    assert payload_off["think"] is False

    gemini = GeminiMultimodalProvider(model="gemini-2.5-flash", api_key=None)
    cfg = gemini._build_config("System", 0.1, thinking_mode="medium", response_model=ComprehensionDocument)
    assert cfg.thinking_config.thinking_budget == 4096
    cfg_off = gemini._build_config("System", 0.1, thinking_mode="off")
    assert cfg_off.thinking_config.thinking_budget == 0


@pytest.mark.asyncio
async def test_comprehension_agent_adapts_to_user_background():
    doc = ParsedDocument(
        title="ResNet",
        authors=["He et al."],
        abstract="Residual learning",
        page_count=9,
        sections=[ParsedSection("1", "Intro", 1, 2, "Deep networks degrade.")],
        raw_text="Deep networks degrade.",
        markdown="# ResNet\nDeep networks degrade.",
    )
    agent = ComprehensionAgent(llm_provider=MockLLMProvider())

    undergrad = BackgroundProfileVO(academic_level="Undergraduate", domain_familiarity="Beginner")
    phd = BackgroundProfileVO(academic_level="PhD", domain_familiarity="Expert")

    out_ug = await agent.synthesize(doc, profile=undergrad, thinking_mode="medium")
    out_phd = await agent.synthesize(doc, profile=phd, thinking_mode="high")

    assert 4 <= len(out_ug.sections) <= 5
    assert "learners" in out_ug.executive_takeaway.lower()
    assert "specialist" in out_phd.executive_takeaway.lower()


@pytest_asyncio.fixture
async def api_ctx():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    cache = InMemoryCacheService()

    async def override_db():
        async with session_maker() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db_session] = override_db
    app.dependency_overrides[get_cache] = lambda: cache
    client = TestClient(app)
    reg = client.post("/api/v1/auth/signup", json={"name": "Dev", "email": "dev@ai.org", "password": "Password123!"})
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    yield client, headers, reg.json()["user"]["id"], session_maker
    app.dependency_overrides.clear()
    await engine.dispose()


def test_sha256_dedup_regenerate_cache_and_export(api_ctx):
    client, headers, user_id, session_maker = api_ctx
    pdf_bytes = b"%PDF-1.4 unique research content"

    first = client.post("/api/v1/papers/upload", headers=headers, files={"file": ("p.pdf", pdf_bytes, "application/pdf")})
    assert first.status_code == 201
    paper_id = first.json()["paper_id"]

    # Second upload of identical bytes triggers 409 Conflict with existing paper ID
    dup = client.post("/api/v1/papers/upload", headers=headers, files={"file": ("p_copy.pdf", pdf_bytes, "application/pdf")})
    assert dup.status_code == 409
    assert dup.json()["detail"]["existing_paper_id"] == paper_id

    # Regenerate comprehension asynchronously (202 Accepted on miss -> job completes -> 200 CACHED on repeat)
    regen = client.post(f"/api/v1/results/{paper_id}/regenerate", headers=headers)
    assert regen.status_code == 202
    regen_body = regen.json()
    assert regen_body["status"] == "QUEUED"
    assert regen_body["job_id"] is not None

    job_res = client.get(f"/api/v1/jobs/{regen_body['job_id']}", headers=headers)
    assert job_res.status_code == 200
    assert job_res.json()["status"] == "COMPLETED"

    # Second regenerate call hits (paper_id, profile_hash) cache instantly (200 OK)
    regen_cached = client.post(f"/api/v1/results/{paper_id}/regenerate", headers=headers)
    assert regen_cached.status_code == 200
    cached_body = regen_cached.json()
    assert cached_body["status"] == "CACHED"
    body = cached_body["result"]
    assert 4 <= body["section_count"] <= 5
    assert body["comprehension_document"] is not None
    assert body["profile_mismatch"] is False

    md_exp = client.get(f"/api/v1/results/{paper_id}/export?format=md", headers=headers)
    assert md_exp.status_code == 200
    assert "## 1. Big Picture & Research Problem" in md_exp.text

    pdf_exp = client.get(f"/api/v1/results/{paper_id}/export?format=pdf", headers=headers)
    assert pdf_exp.status_code == 200
    assert pdf_exp.content.startswith(b"%PDF")


def test_auth_me_includes_profile_and_figure_image_endpoint(api_ctx, tmp_path):
    import asyncio
    from app.database.models.models import Figure
    from app.services.storage.file_storage_service import LocalDiskFileStorageService
    from app.api.dependencies import get_file_storage_service

    client, headers, user_id, session_maker = api_ctx

    # 1. GET /auth/me embeds background profile to eliminate sequential client waterfall
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    me_body = me.json()
    assert me_body["profile"] is not None
    assert "profile_hash" in me_body["profile"]
    assert "onboarding_completed" in me_body

    # 2. Upload paper, seed an extracted WebP figure, and verify authenticated figure image streaming
    storage = LocalDiskFileStorageService(base_storage_dir=str(tmp_path))
    app.dependency_overrides[get_file_storage_service] = lambda: storage

    up = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("fig_test.pdf", b"%PDF-1.4 fig test paper", "application/pdf")},
    )
    assert up.status_code == 201
    paper_id = up.json()["paper_id"]

    async def _seed_fig() -> str:
        fig_path = await storage.save_figure(paper_id, "fig_1.webp", b"RIFF0000WEBPfake")
        async with session_maker() as s:
            fig = Figure(
                paper_id=paper_id,
                figure_number="Fig. 1",
                caption="Architecture diagram",
                image_path=fig_path,
                width_px=512,
                height_px=384,
                sent_to_llm=True,
                page_number=2,
            )
            s.add(fig)
            await s.commit()
            return fig.id

    fig_id = asyncio.run(_seed_fig())
    img_res = client.get(f"/api/v1/results/{paper_id}/figures/{fig_id}/image", headers=headers)
    assert img_res.status_code == 200
    assert img_res.headers["content-type"] == "image/webp"
    assert img_res.content == b"RIFF0000WEBPfake"
