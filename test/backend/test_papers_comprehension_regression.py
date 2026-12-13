"""Regression tests for Paper Ingestion, Upload Hardening, Figure Filtering & 4-5 Section Comprehension."""

from __future__ import annotations

import asyncio
import io

import pytest
from PIL import Image
from pydantic import ValidationError

from app.agents.comprehension.comprehension_agent import ComprehensionAgent
from app.agents.validator.validation_agent import ValidationAgent
from app.core.security import sanitize_filename, validate_pdf_file
from app.database.models.models import Figure
from app.domain.value_objects import BackgroundProfileVO, ExtractedFigure, ParsedDocument, ParsedSection
from app.providers.llm.mock_provider import MockLLMProvider
from app.schemas.schemas import ComprehensionDocument, ComprehensionSection
from app.services.document_parser.figure_filter import FigureFilterService

pytestmark = pytest.mark.regression


def _make_png_bytes(width: int, height: int) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (width, height), color=(24, 96, 168)).save(buf, format="PNG")
    return buf.getvalue()


@pytest.mark.security
def test_upload_hardening_and_sha256_dedup_regression(api_ctx, register_user, make_pdf_bytes):
    client, _, _, _ = api_ctx
    _, h1 = register_user(email="u1@prism.test")
    _, h2 = register_user(email="u2@prism.test")

    # Filename traversal sanitization & magic-byte validation
    assert sanitize_filename("../../etc/passwd.pdf") == "passwd.pdf"
    assert not validate_pdf_file("application/pdf", b"NOT-A-PDF-HEADER")
    assert not validate_pdf_file("text/plain", b"%PDF-1.4 valid header wrong mime")

    # Endpoint rejects spoofed non-PDF payload
    bad_upload = client.post(
        "/api/v1/papers/upload",
        headers=h1,
        files={"file": ("spoof.pdf", b"<html>not pdf</html>", "application/pdf")},
    )
    assert bad_upload.status_code == 400

    # Valid upload succeeds; identical bytes for same user return 409 with existing_paper_id
    pdf = make_pdf_bytes("unique sha256 paper")
    first = client.post("/api/v1/papers/upload", headers=h1, files={"file": ("paper.pdf", pdf, "application/pdf")})
    assert first.status_code == 201
    paper_id = first.json()["paper_id"]

    dup = client.post("/api/v1/papers/upload", headers=h1, files={"file": ("copy.pdf", pdf, "application/pdf")})
    assert dup.status_code == 409
    assert dup.json()["detail"]["existing_paper_id"] == paper_id

    # Per-user dedup isolation: another user may upload the same PDF independently
    other_up = client.post("/api/v1/papers/upload", headers=h2, files={"file": ("paper.pdf", pdf, "application/pdf")})
    assert other_up.status_code == 201
    assert other_up.json()["paper_id"] != paper_id


def test_figure_filter_and_strict_4_to_5_section_contract_regression():
    # Figure filter drops tiny images, downscales oversized figures to <=1024px, caps at 10
    tiny = ExtractedFigure("Fig. 0", "Logo", _make_png_bytes(80, 80), 80, 80, page_number=1)
    huge = ExtractedFigure("Fig. 1", "Architecture", _make_png_bytes(2048, 1024), 2048, 1024, page_number=2)
    others = [
        ExtractedFigure(f"Fig. {i}", f"Plot {i}", _make_png_bytes(400, 300), 400, 300, page_number=3)
        for i in range(2, 14)
    ]

    flt = FigureFilterService(min_edge_px=150, max_edge_px=1024, max_figures=10)
    payloads, indices = flt.filter_and_resize([tiny, huge] + others)
    assert len(payloads) == 10
    assert 0 not in indices
    assert 1 in indices
    assert max(payloads[0].width_px, payloads[0].height_px) == 1024

    # Paper-faithful Summary section guard: 4 <= section_count <= 8
    def _sec(i: int) -> ComprehensionSection:
        return ComprehensionSection(order=i, title=f"Section {i}", summary="Clear summary")

    with pytest.raises(ValidationError):
        ComprehensionDocument(paper_title="T", executive_takeaway="E", sections=[_sec(i) for i in range(1, 4)])
    with pytest.raises(ValidationError):
        ComprehensionDocument(paper_title="T", executive_takeaway="E", sections=[_sec(i) for i in range(1, 10)])

    doc4 = ComprehensionDocument(paper_title="T", executive_takeaway="E", sections=[_sec(i) for i in range(1, 5)])
    doc8 = ComprehensionDocument(paper_title="T", executive_takeaway="E", sections=[_sec(i) for i in range(1, 9)])
    assert ValidationAgent.validate_comprehension_structure(doc4).passed is True
    assert ValidationAgent.validate_comprehension_structure(doc8).passed is True


@pytest.mark.asyncio
async def test_comprehension_agent_adapts_to_background_profile_regression():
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
    out_ug = await agent.synthesize(
        doc,
        profile=BackgroundProfileVO(academic_level="Undergraduate", domain_familiarity="Beginner"),
        thinking_mode="medium",
    )
    out_phd = await agent.synthesize(
        doc,
        profile=BackgroundProfileVO(academic_level="PhD", domain_familiarity="Expert"),
        thinking_mode="high",
    )
    assert 4 <= len(out_ug.sections) <= 8
    assert 4 <= len(out_phd.sections) <= 8
    assert "learners" in out_ug.executive_takeaway.lower()
    assert "specialist" in out_phd.executive_takeaway.lower()


def test_comprehension_regenerate_cache_export_and_figure_stream_regression(api_ctx, register_user, make_pdf_bytes):
    client, session_maker, _, storage = api_ctx
    _, headers = register_user(email="reader@prism.test")

    up = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("comp.pdf", make_pdf_bytes("comprehension cache test"), "application/pdf")},
    )
    assert up.status_code == 201
    paper_id = up.json()["paper_id"]

    # First regenerate queues async job (202) and completes
    regen = client.post(f"/api/v1/results/{paper_id}/regenerate", headers=headers)
    assert regen.status_code == 202
    job_id = regen.json()["job_id"]
    assert client.get(f"/api/v1/jobs/{job_id}", headers=headers).json()["status"] == "COMPLETED"

    # Repeat regenerate hits (paper_id, profile_hash) cache (200 CACHED) within 4-8 sections
    cached = client.post(f"/api/v1/results/{paper_id}/regenerate", headers=headers)
    assert cached.status_code == 200
    assert cached.json()["status"] == "CACHED"
    result = cached.json()["result"]
    assert 4 <= result["section_count"] <= 8
    assert result["profile_mismatch"] is False

    # Export Markdown & PDF
    md = client.get(f"/api/v1/results/{paper_id}/export?format=md", headers=headers)
    assert md.status_code == 200
    assert "## 1." in md.text

    pdf = client.get(f"/api/v1/results/{paper_id}/export?format=pdf", headers=headers)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")

    # Authenticated WebP figure streaming
    async def _seed_figure() -> str:
        fig_path = await storage.save_figure(paper_id, "fig_1.webp", b"RIFF0000WEBPfake")
        async with session_maker() as session:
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
            session.add(fig)
            await session.commit()
            return fig.id

    fig_id = asyncio.run(_seed_figure())
    img = client.get(f"/api/v1/results/{paper_id}/figures/{fig_id}/image", headers=headers)
    assert img.status_code == 200
    assert img.headers["content-type"] == "image/webp"
    assert img.content == b"RIFF0000WEBPfake"


def test_active_job_endpoint_hydrates_and_isolates_tenants_regression(
    api_ctx, register_user, make_pdf_bytes
):
    from sqlalchemy.future import select
    from app.api.dependencies import get_job_dispatcher
    from app.database.models.models import AnalysisJob
    from app.workers.dispatcher import IJobDispatcher

    class _NoopDispatcher(IJobDispatcher):
        async def dispatch_analysis(self, job_id: str) -> None:
            return None

        async def dispatch_regeneration(self, *args, **kwargs) -> None:
            return None

    client, session_maker, _, _ = api_ctx
    client.app.dependency_overrides[get_job_dispatcher] = lambda: _NoopDispatcher()

    _, h1 = register_user(email="active_owner@prism.test")
    _, h2 = register_user(email="active_other@prism.test")

    up = client.post(
        "/api/v1/papers/upload",
        headers=h1,
        files={"file": ("active.pdf", make_pdf_bytes("active job reload test"), "application/pdf")},
    )
    assert up.status_code == 201
    job_id = up.json()["id"]

    async def _set_job_status(status: str, step: str, pct: float) -> None:
        async with session_maker() as session:
            row = (await session.execute(select(AnalysisJob).where(AnalysisJob.id == job_id))).scalar_one()
            row.status = status
            row.current_step = step
            row.progress_percentage = pct
            await session.commit()

    asyncio.run(_set_job_status("DOCLING_PARSING", "Parsing PDF layout, tables & figures...", 15.0))

    active_owner = client.get("/api/v1/jobs/active", headers=h1)
    assert active_owner.status_code == 200
    payload = active_owner.json()
    assert payload is not None
    assert payload["id"] == job_id
    assert payload["status"] == "DOCLING_PARSING"
    assert payload["progress_percentage"] == 15.0

    # Cross-tenant isolation: second user sees no active job
    active_other = client.get("/api/v1/jobs/active", headers=h2)
    assert active_other.status_code == 200
    assert active_other.json() is None

    # Terminal jobs are not returned as active
    asyncio.run(_set_job_status("COMPLETED", "Comprehension document ready!", 100.0))
    after_done = client.get("/api/v1/jobs/active", headers=h1)
    assert after_done.status_code == 200
    assert after_done.json() is None


def test_orphaned_jobs_are_failed_and_not_rehydrated_regression(
    api_ctx, register_user, make_pdf_bytes
):
    """Jobs orphaned by a backend restart must not keep the Docling progress pill alive."""
    from datetime import datetime, timedelta
    from sqlalchemy.future import select
    from app.api.dependencies import get_job_dispatcher
    from app.database.models.models import AnalysisJob
    from app.repositories.job_repository import SqlAlchemyJobRepository
    from app.workers.dispatcher import IJobDispatcher

    class _NoopDispatcher(IJobDispatcher):
        async def dispatch_analysis(self, job_id: str) -> None:
            return None

        async def dispatch_regeneration(self, *args, **kwargs) -> None:
            return None

    client, session_maker, _, _ = api_ctx
    client.app.dependency_overrides[get_job_dispatcher] = lambda: _NoopDispatcher()
    _, headers = register_user(email="orphan_owner@prism.test")

    def _upload(name: str) -> str:
        res = client.post(
            "/api/v1/papers/upload",
            headers=headers,
            files={"file": (name, make_pdf_bytes(f"orphan {name}"), "application/pdf")},
        )
        assert res.status_code == 201
        return res.json()["id"]

    stale_id = _upload("stale.pdf")

    async def _make_stale() -> None:
        async with session_maker() as session:
            row = (await session.execute(select(AnalysisJob).where(AnalysisJob.id == stale_id))).scalar_one()
            row.status = "DOCLING_PARSING"
            row.started_at = datetime.utcnow() - timedelta(hours=6)
            await session.commit()

    asyncio.run(_make_stale())

    # Stale job past JOB_STALE_AFTER_MINUTES is failed instead of being rehydrated
    active = client.get("/api/v1/jobs/active", headers=headers)
    assert active.status_code == 200
    assert active.json() is None
    stale = client.get(f"/api/v1/jobs/{stale_id}", headers=headers).json()
    assert stale["status"] == "FAILED"
    assert stale["error_message"]

    # Startup sweep (in-process dispatcher) fails every unfinished job, even fresh ones
    fresh_id = _upload("fresh.pdf")
    assert client.get("/api/v1/jobs/active", headers=headers).json()["id"] == fresh_id

    async def _startup_sweep() -> int:
        async with session_maker() as session:
            count = await SqlAlchemyJobRepository(session).fail_unfinished_jobs("interrupted by restart")
            await session.commit()
            return count

    assert asyncio.run(_startup_sweep()) == 1
    assert client.get("/api/v1/jobs/active", headers=headers).json() is None
    assert client.get(f"/api/v1/jobs/{fresh_id}", headers=headers).json()["status"] == "FAILED"
