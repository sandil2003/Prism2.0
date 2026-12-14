"""Regression tests for Plan 2-ZeroCard deployment readiness, S3 presigning, QStash worker & DoW guards."""

from __future__ import annotations

from typing import Optional
from urllib.parse import parse_qs, urlparse

import pytest

from app.agents.comprehension.comprehension_agent import ComprehensionAgent
from app.api.dependencies import get_file_storage_service, get_job_dispatcher
from app.core.config import Settings, settings
from app.domain.value_objects import BackgroundProfileVO, ParsedDocument, ParsedSection, TokenUsage
from app.providers.llm.base import BaseLLMProvider, StructuredResponse
from app.schemas.schemas import ComprehensionDocument, ComprehensionSection
from app.services.storage.s3_storage_service import S3CompatibleFileStorageService
from app.workers.dispatcher import IJobDispatcher

pytestmark = pytest.mark.regression


class _FakeS3Storage(S3CompatibleFileStorageService):
    """In-memory S3-compatible test double exercising real SigV4 URL generation without network I/O."""

    def __init__(self, initial_objects: Optional[dict[str, bytes]] = None) -> None:
        super().__init__(
            endpoint_url="https://s3.us-west-004.backblazeb2.com",
            region="us-west-004",
            bucket_name="prism-test-bucket",
            access_key_id="AKIA_TEST_KEY",
            secret_access_key="test_secret_key_for_sigv4_signing",
        )
        self.objects: dict[str, bytes] = dict(initial_objects or {})

    async def read_file(self, file_path: str) -> bytes:
        key = self.extract_object_key(file_path)
        if key not in self.objects:
            raise FileNotFoundError(key)
        return self.objects[key]

    async def delete_file(self, file_path: str) -> bool:
        key = self.extract_object_key(file_path)
        return self.objects.pop(key, None) is not None


class _RecordingDispatcher(IJobDispatcher):
    def __init__(self) -> None:
        self.analysis_jobs: list[str] = []
        self.regen_jobs: list[str] = []

    async def dispatch_analysis(self, job_id: str) -> None:
        self.analysis_jobs.append(job_id)

    async def dispatch_regeneration(self, job_id: str, paper_id: str, user_id: str, *args, **kwargs) -> None:
        self.regen_jobs.append(job_id)


def test_healthz_and_readyz_probes_regression(api_ctx):
    client, _, _, _ = api_ctx
    hz = client.get("/healthz")
    assert hz.status_code == 200
    assert hz.json()["status"] == "ok"

    rz = client.get("/readyz")
    assert rz.status_code == 200
    assert rz.json() == {"status": "ready", "database": "ok", "cache": "ok"}


def test_production_security_validation_regression():
    insecure = Settings(ENVIRONMENT="production", SECRET_KEY="prism_secret_key_change_in_production")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        insecure.validate_production_security()

    short_key = Settings(ENVIRONMENT="production", SECRET_KEY="too_short")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        short_key.validate_production_security()

    missing_worker_secret = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="A" * 40,
        JOB_DISPATCHER="qstash",
        INTERNAL_WORKER_SECRET=None,
    )
    with pytest.raises(RuntimeError, match="INTERNAL_WORKER_SECRET"):
        missing_worker_secret.validate_production_security()

    valid = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="S" * 48,
        JOB_DISPATCHER="qstash",
        INTERNAL_WORKER_SECRET="worker-secret-123",
    )
    valid.validate_production_security()


def test_s3_presigned_urls_tenant_isolation_and_confirm_upload_regression(
    api_ctx, register_user, make_pdf_bytes
):
    client, _, _, _ = api_ctx
    user1, h1 = register_user(email="s3_u1@prism.test")
    _, h2 = register_user(email="s3_u2@prism.test")
    u1_id = user1["user"]["id"]

    fake_s3 = _FakeS3Storage()
    dispatcher = _RecordingDispatcher()
    client.app.dependency_overrides[get_file_storage_service] = lambda: fake_s3
    client.app.dependency_overrides[get_job_dispatcher] = lambda: dispatcher

    # Reject non-PDF and >50MB upload-url requests
    bad_mime = client.post(
        "/api/v1/papers/upload-url",
        headers=h1,
        json={"filename": "hack.html", "content_type": "text/html", "file_size_bytes": 100},
    )
    assert bad_mime.status_code == 400

    too_big = client.post(
        "/api/v1/papers/upload-url",
        headers=h1,
        json={"filename": "huge.pdf", "content_type": "application/pdf", "file_size_bytes": 60 * 1024 * 1024},
    )
    assert too_big.status_code == 400

    # Valid presigned PUT URL contains SigV4 params and user-scoped object key
    ok = client.post(
        "/api/v1/papers/upload-url",
        headers=h1,
        json={"filename": "../../paper.pdf", "content_type": "application/pdf", "file_size_bytes": 1024},
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["object_key"].startswith(f"uploads/{u1_id}/")
    assert ".." not in body["object_key"]

    qs = parse_qs(urlparse(body["upload_url"]).query)
    assert qs["X-Amz-Algorithm"] == ["AWS4-HMAC-SHA256"]
    assert "X-Amz-Signature" in qs
    assert "X-Amz-Credential" in qs
    assert "X-Amz-Expires" in qs

    # Presigned GET URL also signs cleanly
    get_url = fake_s3.generate_presigned_download_url(body["object_key"], ttl_seconds=120)
    assert "X-Amz-Signature=" in get_url

    # Confirm upload verifies %PDF- bytes, deduplicates SHA-256, and dispatches via IJobDispatcher
    pdf_bytes = make_pdf_bytes("direct s3 presigned paper")
    fake_s3.objects[body["object_key"]] = pdf_bytes

    # Cross-tenant confirm attempt rejected (400)
    cross = client.post(
        "/api/v1/papers/confirm-upload",
        headers=h2,
        json={"object_key": body["object_key"], "filename": "paper.pdf"},
    )
    assert cross.status_code == 400

    confirmed = client.post(
        "/api/v1/papers/confirm-upload",
        headers=h1,
        json={"object_key": body["object_key"], "filename": "paper.pdf"},
    )
    assert confirmed.status_code == 201
    job_id = confirmed.json()["id"]
    assert job_id in dispatcher.analysis_jobs

    # Duplicate bytes uploaded under a second key trigger 409 Conflict
    second_key = f"uploads/{u1_id}/dup.pdf"
    fake_s3.objects[second_key] = pdf_bytes
    dup = client.post(
        "/api/v1/papers/confirm-upload",
        headers=h1,
        json={"object_key": second_key, "filename": "dup.pdf"},
    )
    assert dup.status_code == 409


@pytest.mark.security
def test_internal_worker_secret_and_turnstile_enforcement_regression(
    api_ctx, register_user, make_pdf_bytes, monkeypatch
):
    from types import SimpleNamespace

    from app.services.document_parser.docling_parser import DoclingDocumentParser

    client, _, _, _ = api_ctx
    _, headers = register_user(email="worker_owner@prism.test")
    dispatcher = _RecordingDispatcher()
    client.app.dependency_overrides[get_job_dispatcher] = lambda: dispatcher

    class _StubDoclingDoc:
        pages = {1: object()}
        texts = []
        pictures = []

        @staticmethod
        def export_to_markdown() -> str:
            return "# Sample Paper\n\n## Abstract\nTesting Docling parser inside worker.\n" + ("x" * 100)

    class _StubConverter:
        @staticmethod
        def convert(file_path: str, **kwargs):
            return SimpleNamespace(status="success", document=_StubDoclingDoc(), errors=[])

    monkeypatch.setattr(
        "app.workers.pipeline.pipeline_stage.build_document_parser",
        lambda: DoclingDocumentParser(converter_factory=lambda do_ocr: _StubConverter()),
    )
    pdf_bytes = make_pdf_bytes("Testing Docling parser inside worker")

    up = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("w.pdf", pdf_bytes, "application/pdf")},
    )
    assert up.status_code == 201
    job_id = up.json()["id"]

    monkeypatch.setattr(settings, "INTERNAL_WORKER_SECRET", "super-secret-worker-key")

    # Missing or invalid secret rejected with 401
    assert (
        client.post("/api/v1/internal/jobs/execute", json={"type": "analysis", "job_id": job_id}).status_code == 401
    )
    assert (
        client.post(
            "/api/v1/internal/jobs/execute",
            headers={"X-Worker-Secret": "wrong-secret"},
            json={"type": "analysis", "job_id": job_id},
        ).status_code
        == 401
    )

    # Valid secret executes analysis pipeline synchronously inside request lifecycle
    ok = client.post(
        "/api/v1/internal/jobs/execute",
        headers={"X-Worker-Secret": "super-secret-worker-key"},
        json={"type": "analysis", "job_id": job_id},
    )
    assert ok.status_code == 200
    assert ok.json()["status"] == "completed"
    assert client.get(f"/api/v1/jobs/{job_id}", headers=headers).json()["status"] == "COMPLETED"

    # Turnstile rejects signup without token when TURNSTILE_SECRET_KEY is configured
    monkeypatch.setattr(settings, "TURNSTILE_SECRET_KEY", "turnstile-secret-active")
    blocked_signup = client.post(
        "/api/v1/auth/signup",
        json={"name": "Bot", "email": "bot@prism.test", "password": "Password123!"},
    )
    assert blocked_signup.status_code == 400


@pytest.mark.asyncio
async def test_dow_quota_guard_and_prefix_ordered_prompt_regression(
    api_ctx, register_user, make_pdf_bytes, monkeypatch
):
    client, _, _, _ = api_ctx
    _, headers = register_user(email="quota@prism.test")
    dispatcher = _RecordingDispatcher()
    client.app.dependency_overrides[get_job_dispatcher] = lambda: dispatcher

    # Enforce daily per-user analysis quota (429 Too Many Requests)
    monkeypatch.setattr(settings, "DAILY_ANALYSIS_LIMIT_PER_USER", 1)
    first = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("q1.pdf", make_pdf_bytes("quota 1"), "application/pdf")},
    )
    assert first.status_code == 201

    second = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("q2.pdf", make_pdf_bytes("quota 2"), "application/pdf")},
    )
    assert second.status_code == 429

    # Verify ComprehensionAgent prefix ordering & MAX_PROMPT_CHARS truncation
    captured: dict[str, str] = {}

    class _CaptureProvider(BaseLLMProvider):
        model_name = "capture-mock"

        async def generate(self, prompt, system_prompt=None, temperature=0.2, images=None, thinking_mode="off"):
            return ""

        async def generate_structured(
            self, prompt, response_model, system_prompt=None, temperature=0.1, images=None, thinking_mode="off"
        ):
            res = await self.generate_structured_with_usage(
                prompt, response_model, system_prompt, temperature, images, thinking_mode
            )
            return res.data

        async def generate_structured_with_usage(
            self, prompt, response_model, system_prompt=None, temperature=0.1, images=None, thinking_mode="off"
        ):
            captured["prompt"] = prompt
            captured["system_prompt"] = system_prompt or ""
            doc4 = ComprehensionDocument(
                paper_title="Captured",
                executive_takeaway="Summary",
                sections=[
                    ComprehensionSection(order=i, title=f"Section {i}", summary="Body")
                    for i in range(1, 5)
                ],
            )
            return StructuredResponse(
                data=doc4,
                usage=TokenUsage(input_tokens=10, output_tokens=10),
                model_name="capture-mock",
            )

    monkeypatch.setattr(settings, "MAX_PROMPT_CHARS", 120)
    long_doc = ParsedDocument(
        title="Long Paper",
        authors=["Author"],
        abstract="Abs",
        page_count=5,
        sections=[ParsedSection("1", "Intro", 1, 2, "X" * 500)],
        raw_text="X" * 500,
        markdown="A" * 500,
    )
    agent = ComprehensionAgent(llm_provider=_CaptureProvider())
    await agent.synthesize(
        long_doc,
        profile=BackgroundProfileVO(academic_level="PhD", domain_familiarity="Expert"),
        validation_issues=["Fix section count"],
    )

    assert "A" * 120 in captured["prompt"]
    assert "A" * 121 not in captured["prompt"]
    # Static paper content precedes dynamic retry feedback for prefix caching
    assert captured["prompt"].index("--- END PAPER CONTENT ---") < captured["prompt"].index("PREVIOUS ATTEMPT FAILED")
    # Static system rules precede dynamic reader calibration directives
    assert captured["system_prompt"].index("STRICT OUTPUT RULE") < captured["system_prompt"].index("PhD")


def test_llamaparse_parser_and_docling_local_parity_regression(monkeypatch, tmp_path, make_pdf_bytes):
    """Verify LlamaParse v2 REST parsing + PyMuPDF figure extraction while preserving Docling locally."""
    import json
    import httpx
    from app.database.session import _build_engine_kwargs
    from app.services.document_parser.docling_parser import DoclingDocumentParser
    from app.services.document_parser.llamaparse_parser import LlamaParseDocumentParser
    from app.services.document_parser.pdf_parser import build_document_parser
    from app.services.results_service import AnalysisResultsService

    # 1. Local default (DOCLING_ENABLED=True, PDF_PARSER_BACKEND=auto) keeps Docling intact
    monkeypatch.setattr(settings, "PDF_PARSER_BACKEND", "auto")
    monkeypatch.setattr(settings, "DOCLING_ENABLED", True)
    assert isinstance(build_document_parser(), DoclingDocumentParser)

    # 2. Cloud deployment (PDF_PARSER_BACKEND=llamaparse) selects LlamaParseDocumentParser
    monkeypatch.setattr(settings, "PDF_PARSER_BACKEND", "llamaparse")
    monkeypatch.setattr(settings, "LLAMAPARSE_API_KEY", "llx-test-key")
    assert isinstance(build_document_parser(), LlamaParseDocumentParser)

    # 3. Auto mode with DOCLING_ENABLED=False + LLAMAPARSE_API_KEY selects LlamaParseDocumentParser
    monkeypatch.setattr(settings, "PDF_PARSER_BACKEND", "auto")
    monkeypatch.setattr(settings, "DOCLING_ENABLED", False)
    assert isinstance(build_document_parser(), LlamaParseDocumentParser)

    # 4. Production startup blocks missing LLAMAPARSE_API_KEY when PDF_PARSER_BACKEND=llamaparse
    missing_lp = Settings(
        ENVIRONMENT="production",
        SECRET_KEY="S" * 48,
        PDF_PARSER_BACKEND="llamaparse",
        LLAMAPARSE_API_KEY=None,
    )
    with pytest.raises(RuntimeError, match="LLAMAPARSE_API_KEY"):
        missing_lp.validate_production_security()

    # 5. Exercise LlamaParseDocumentParser v2 upload + poll + markdown/equation/citation extraction offline
    pdf_path = tmp_path / "sample_paper.pdf"
    pdf_path.write_bytes(make_pdf_bytes("Attention mechanisms in neural networks"))

    poll_calls = {"count": 0}

    def _mock_transport(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("authorization") == "Bearer llx-test-key"
        if request.method == "POST" and request.url.path == "/api/v2/parse/upload":
            return httpx.Response(200, json={"id": "job-lp-123", "status": "PENDING"})
        if request.method == "GET" and request.url.path == "/api/v2/parse/job-lp-123":
            poll_calls["count"] += 1
            if poll_calls["count"] == 1:
                return httpx.Response(200, json={"job": {"id": "job-lp-123", "status": "PROCESSING"}})
            return httpx.Response(
                200,
                json={
                    "job": {"id": "job-lp-123", "status": "COMPLETED"},
                    "markdown": {
                        "pages": [
                            {
                                "page": 1,
                                "markdown": (
                                    "# Efficient Neural Scaling\n\n"
                                    "Jane Doe, John Smith\n\n"
                                    "## Abstract\nWe study scaling laws for modern transformers.\n\n"
                                    "## 1. Method\nThe core objective is:\n\n"
                                    "$$\\mathcal{L}(\\theta) = -\\sum_{t=1}^{T} \\log p_\\theta(x_t \\mid x_{<t})$$\n\n"
                                    "## References\n[1] Vaswani et al. Attention Is All You Need. NeurIPS 2017."
                                ),
                            }
                        ]
                    },
                },
            )
        return httpx.Response(404, json={"detail": "not found"})

    lp = LlamaParseDocumentParser(
        api_key="llx-test-key",
        poll_interval_seconds=0.05,
        http_client_factory=lambda: httpx.Client(transport=httpx.MockTransport(_mock_transport)),
    )
    parsed = lp.parse(str(pdf_path))
    assert parsed.title == "Efficient Neural Scaling"
    assert len(parsed.sections) >= 2
    assert len(parsed.equations) == 1
    assert "\\mathcal{L}" in parsed.equations[0]["latex"]
    assert parsed.page_count >= 1
    assert poll_calls["count"] == 2

    # 6. Neon PgBouncer URL normalization (postgresql:// + sslmode + channel_binding -> asyncpg)
    from app.database.session import _normalize_async_database_url
    norm_url = _normalize_async_database_url(
        "postgresql://u:p@ep-pooler.neon.tech/db?sslmode=require&channel_binding=require"
    )
    assert norm_url == "postgresql+asyncpg://u:p@ep-pooler.neon.tech/db?ssl=require"
    pg_kwargs_raw = _build_engine_kwargs("postgresql://u:p@ep-pooler.neon.tech/db?sslmode=require")
    assert pg_kwargs_raw["connect_args"]["statement_cache_size"] == 0

    # 6b. Neon PgBouncer asyncpg engine disables prepared statement cache
    pg_kwargs = _build_engine_kwargs("postgresql+asyncpg://u:p@ep-pooler.neon.tech/db?ssl=require")
    assert pg_kwargs["connect_args"]["statement_cache_size"] == 0
    assert pg_kwargs["pool_size"] == 3
    assert pg_kwargs["pool_recycle"] == 240

    # 7. Neon Object Storage AWS_* env vars resolve cleanly in build_file_storage_service()
    from app.services.storage.file_storage_service import build_file_storage_service
    monkeypatch.setattr(settings, "STORAGE_BACKEND", "s3")
    monkeypatch.setattr(settings, "S3_ENDPOINT_URL", None)
    monkeypatch.setattr(settings, "S3_REGION", None)
    monkeypatch.setattr(settings, "S3_ACCESS_KEY_ID", None)
    monkeypatch.setattr(settings, "S3_SECRET_ACCESS_KEY", None)
    monkeypatch.setattr(settings, "S3_BUCKET_NAME", "prism-papers")
    monkeypatch.setattr(settings, "AWS_ENDPOINT_URL_S3", "https://br-test.storage.c-5.ap-southeast-1.aws.neon.tech")
    monkeypatch.setattr(settings, "AWS_REGION", "ap-southeast-1")
    monkeypatch.setattr(settings, "AWS_ACCESS_KEY_ID", "neon-ak")
    monkeypatch.setattr(settings, "AWS_SECRET_ACCESS_KEY", "neon-sk")
    neon_s3 = build_file_storage_service()
    assert isinstance(neon_s3, S3CompatibleFileStorageService)
    assert neon_s3.to_uri("uploads/u1/paper.pdf") == "s3://prism-papers/uploads/u1/paper.pdf"

    # 8. AnalysisResultsService default storage uses build_file_storage_service (no NameError)
    svc = AnalysisResultsService(results_repo=None, paper_repo=None)  # type: ignore[arg-type]
    assert svc._storage is not None


@pytest.mark.asyncio
async def test_redis_circuit_breaker_and_turnstile_hardening_regression(monkeypatch):
    """Verify Upstash Redis reconnect cooldown recovery and Turnstile action/hostname verification."""
    import httpx
    from app.core.cache import RedisCacheService
    from app.core.security import verify_turnstile_token

    # 1. Blank/memory REDIS_URL cleanly uses in-memory mode
    mem_cache = RedisCacheService(redis_url="memory")
    await mem_cache.set("k1", "v1", ttl_seconds=60)
    assert await mem_cache.get("k1") == "v1"

    # 2. Redis circuit breaker trips temporarily and re-attempts after cooldown expires
    breaker_cache = RedisCacheService(redis_url="redis://127.0.0.1:1/0", reconnect_cooldown_seconds=1.0)
    breaker_cache._trip_fallback(RuntimeError("TLS connection reset"))
    assert breaker_cache._in_fallback() is True
    breaker_cache._fallback_until = 0.0
    assert breaker_cache._in_fallback() is False

    # 3. Turnstile siteverify enforces success, expected_action, and TURNSTILE_ALLOWED_HOSTNAMES
    monkeypatch.setattr(settings, "TURNSTILE_SECRET_KEY", "secret-123")
    monkeypatch.setattr(settings, "TURNSTILE_ALLOWED_HOSTNAMES", "prism.vercel.app")

    captured_resp = {"json": {"success": True, "action": "signup", "hostname": "prism.vercel.app"}}

    class _FakeAsyncClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, data=None):
            return httpx.Response(200, json=captured_resp["json"])

    monkeypatch.setattr(httpx, "AsyncClient", _FakeAsyncClient)

    assert await verify_turnstile_token("tok-ok", remote_ip="1.2.3.4", expected_action="signup") is True

    # Action mismatch rejected
    captured_resp["json"] = {"success": True, "action": "login", "hostname": "prism.vercel.app"}
    assert await verify_turnstile_token("tok-bad-action", expected_action="signup") is False

    # Hostname mismatch rejected
    captured_resp["json"] = {"success": True, "action": "signup", "hostname": "evil.example.com"}
    assert await verify_turnstile_token("tok-bad-host", expected_action="signup") is False
