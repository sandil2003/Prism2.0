"""Regression tests for encrypted per-user BYOK LLM API keys, CRUD, validation, and isolation."""

from __future__ import annotations

import pytest
from sqlalchemy.future import select

from app.api.dependencies import get_provider_key_validator
from app.core.encryption import FernetSecretCipher
from app.database.models.auth_models import UserApiKey
from app.services.api_key_service import IProviderKeyValidator

pytestmark = [pytest.mark.regression, pytest.mark.security]


@pytest.mark.asyncio
async def test_api_key_encryption_at_rest_and_masking_regression(api_ctx, register_user):
    client, session_maker, _, _ = api_ctx
    signup, headers = register_user(email="cipher@prism.test", password="Password123!")
    user_id = signup["user"]["id"]
    raw_secret = "AIzaSyD-Secret-Test-Key-9876543210"

    put_resp = client.put(
        "/api/v1/settings/api-keys/",
        headers=headers,
        json={
            "provider": "gemini",
            "api_key": raw_secret,
            "model_name": "gemini-2.5-pro",
            "set_active": True,
        },
    )
    assert put_resp.status_code == 200, put_resp.text
    body = put_resp.json()
    assert body["provider"] == "gemini"
    assert body["key_hint"] == "AIza••••3210"
    assert body["model_name"] == "gemini-2.5-pro"
    assert body["is_active"] is True
    assert raw_secret not in put_resp.text

    # Verify DB stores ciphertext rather than plaintext and decrypts cleanly
    async with session_maker() as session:
        row = (
            await session.execute(select(UserApiKey).where(UserApiKey.user_id == user_id))
        ).scalar_one()
        assert row.encrypted_api_key != raw_secret
        assert raw_secret not in row.encrypted_api_key
        decrypted = FernetSecretCipher().decrypt(row.encrypted_api_key)
        assert decrypted == raw_secret

    get_resp = client.get("/api/v1/settings/api-keys/", headers=headers)
    assert get_resp.status_code == 200
    summary = get_resp.json()
    assert summary["active_mode"] == "byok"
    assert summary["active_provider"] == "gemini"
    assert summary["active_model"] == "gemini-2.5-pro"
    assert raw_secret not in get_resp.text


def test_multi_provider_lifecycle_and_system_default_toggle_regression(api_ctx, register_user):
    client, _, _, _ = api_ctx
    _, headers = register_user(email="lifecycle@prism.test", password="Password123!")

    # Initial state uses system default
    initial = client.get("/api/v1/settings/api-keys/", headers=headers)
    assert initial.status_code == 200
    assert initial.json()["active_mode"] == "system"
    assert initial.json()["keys"] == []

    # Creating a new provider without an API key fails with 400
    missing_key = client.put(
        "/api/v1/settings/api-keys/",
        headers=headers,
        json={"provider": "gemini", "model_name": "gemini-2.5-flash"},
    )
    assert missing_key.status_code == 400

    # Save Gemini key as active
    r1 = client.put(
        "/api/v1/settings/api-keys/",
        headers=headers,
        json={"provider": "gemini", "api_key": "AIzaSyGeminiKey12345", "set_active": True},
    )
    assert r1.status_code == 200
    assert r1.json()["is_active"] is True

    # Save OpenAI key as active -> deactivates Gemini
    r2 = client.put(
        "/api/v1/settings/api-keys/",
        headers=headers,
        json={
            "provider": "openai",
            "api_key": "sk-proj-OpenAIKey98765",
            "model_name": "gpt-4o",
            "fast_model_name": "gpt-4o-mini",
            "set_active": True,
        },
    )
    assert r2.status_code == 200
    assert r2.json()["is_active"] is True
    assert r2.json()["fast_model_name"] == "gpt-4o-mini"

    # Update OpenAI model override without re-submitting API key
    r2_update = client.put(
        "/api/v1/settings/api-keys/",
        headers=headers,
        json={"provider": "openai", "model_name": "gpt-4.1", "set_active": True},
    )
    assert r2_update.status_code == 200
    assert r2_update.json()["model_name"] == "gpt-4.1"
    assert r2_update.json()["key_hint"] == "sk-p••••8765"

    # Switch active back to Gemini
    act_gem = client.post("/api/v1/settings/api-keys/gemini/activate", headers=headers)
    assert act_gem.status_code == 200
    assert act_gem.json()["is_active"] is True

    summary = client.get("/api/v1/settings/api-keys/", headers=headers).json()
    assert summary["active_mode"] == "byok"
    assert summary["active_provider"] == "gemini"
    openai_entry = next(k for k in summary["keys"] if k["provider"] == "openai")
    assert openai_entry["is_active"] is False

    # Switch back to system default without deleting stored keys
    sys_resp = client.post("/api/v1/settings/api-keys/use-system", headers=headers)
    assert sys_resp.status_code == 200
    assert sys_resp.json()["active_mode"] == "system"
    assert sys_resp.json()["active_provider"] is None
    assert len(sys_resp.json()["keys"]) == 2

    # Delete Gemini key
    del_resp = client.delete("/api/v1/settings/api-keys/gemini", headers=headers)
    assert del_resp.status_code == 204
    after_del = client.get("/api/v1/settings/api-keys/", headers=headers).json()
    assert [k["provider"] for k in after_del["keys"]] == ["openai"]


def test_api_key_cross_tenant_isolation_regression(api_ctx, register_user):
    client, _, _, _ = api_ctx
    _, alice_headers = register_user(email="alice-byok@prism.test", password="Password123!")
    _, bob_headers = register_user(email="bob-byok@prism.test", password="Password123!")

    # Unauthenticated access rejected
    assert client.get("/api/v1/settings/api-keys/").status_code == 401

    put_alice = client.put(
        "/api/v1/settings/api-keys/",
        headers=alice_headers,
        json={"provider": "anthropic", "api_key": "sk-ant-AliceSecretKey1234", "set_active": True},
    )
    assert put_alice.status_code == 200

    # Bob cannot see, activate, test, or delete Alice's Anthropic key
    bob_summary = client.get("/api/v1/settings/api-keys/", headers=bob_headers).json()
    assert bob_summary["keys"] == []
    assert bob_summary["active_mode"] == "system"

    assert client.post("/api/v1/settings/api-keys/anthropic/activate", headers=bob_headers).status_code == 404
    assert client.delete("/api/v1/settings/api-keys/anthropic", headers=bob_headers).status_code == 404
    assert (
        client.post(
            "/api/v1/settings/api-keys/test",
            headers=bob_headers,
            json={"provider": "anthropic"},
        ).status_code
        == 400
    )


def test_api_key_validation_endpoint_and_status_update_regression(api_ctx, register_user):
    client, _, _, _ = api_ctx
    _, headers = register_user(email="validate@prism.test", password="Password123!")

    class _StubValidator(IProviderKeyValidator):
        def __init__(self) -> None:
            self.calls = []

        async def validate(self, provider: str, api_key: str, model: str):
            self.calls.append((provider, api_key, model))
            if "bad" in api_key:
                return False, "API key authentication failed."
            return True, f"Connected to {provider} ({model})."

    stub = _StubValidator()
    client.app.dependency_overrides[get_provider_key_validator] = lambda: stub

    # Test unsaved key directly
    unsaved_ok = client.post(
        "/api/v1/settings/api-keys/test",
        headers=headers,
        json={"provider": "openai", "api_key": "sk-good-unsaved-1234", "model_name": "gpt-4o"},
    )
    assert unsaved_ok.status_code == 200
    assert unsaved_ok.json()["valid"] is True
    assert unsaved_ok.json()["model"] == "gpt-4o"

    # Save a key and test stored encrypted key -> marks validation_status='valid'
    client.put(
        "/api/v1/settings/api-keys/",
        headers=headers,
        json={"provider": "gemini", "api_key": "AIza-good-stored-1234", "set_active": True},
    )
    stored_ok = client.post(
        "/api/v1/settings/api-keys/test",
        headers=headers,
        json={"provider": "gemini"},
    )
    assert stored_ok.status_code == 200
    assert stored_ok.json()["valid"] is True

    summary_valid = client.get("/api/v1/settings/api-keys/", headers=headers).json()
    assert summary_valid["keys"][0]["validation_status"] == "valid"
    assert summary_valid["keys"][0]["last_validated_at"] is not None

    # Save an invalid key and test stored -> marks validation_status='invalid'
    client.put(
        "/api/v1/settings/api-keys/",
        headers=headers,
        json={"provider": "gemini", "api_key": "AIza-bad-stored-1234", "set_active": True},
    )
    stored_bad = client.post(
        "/api/v1/settings/api-keys/test",
        headers=headers,
        json={"provider": "gemini"},
    )
    assert stored_bad.status_code == 200
    assert stored_bad.json()["valid"] is False

    summary_invalid = client.get("/api/v1/settings/api-keys/", headers=headers).json()
    assert summary_invalid["keys"][0]["validation_status"] == "invalid"


@pytest.mark.asyncio
async def test_pipeline_and_regeneration_use_active_user_key_regression(
    api_ctx, register_user, make_pdf_bytes, monkeypatch
):
    from app.api.dependencies import get_job_dispatcher
    from app.core.config import settings
    from app.database.models.models import AnalysisJob, AnalysisResult
    from app.domain.value_objects import BackgroundProfileVO, ModelTier
    from app.providers.llm.base import BaseLLMProvider, LLMProviderAuthError
    from app.providers.llm.factory import LLMProviderFactory
    from app.providers.llm.gemini_provider import GeminiMultimodalProvider
    from app.providers.llm.langchain_provider import LangChainLLMProvider
    from app.providers.llm.mock_provider import MockLLMProvider
    from app.services.results_service import AnalysisResultsService
    from app.workers.dispatcher import IJobDispatcher
    from app.workers.pipeline.pipeline_orchestrator import PaperAnalysisPipeline

    # Strict mode rejects placeholder keys immediately instead of falling back
    with pytest.raises(LLMProviderAuthError):
        GeminiMultimodalProvider(model="gemini-2.5-flash", api_key="mock_key", strict_errors=True)
    with pytest.raises(LLMProviderAuthError):
        LangChainLLMProvider(provider="openai", model="gpt-4o-mini", api_key="mock_key", strict_errors=True)

    client, session_maker, cache, storage = api_ctx

    class _NoOpDispatcher(IJobDispatcher):
        async def dispatch_analysis(self, job_id: str) -> None:
            return None

        async def dispatch_regeneration(self, *args, **kwargs) -> None:
            return None

    client.app.dependency_overrides[get_job_dispatcher] = lambda: _NoOpDispatcher()

    _, headers = register_user(email="byok-pipeline@prism.test", password="Password123!")
    user_key = "sk-proj-UserCustomOpenAIKey-7788"
    put_resp = client.put(
        "/api/v1/settings/api-keys/",
        headers=headers,
        json={
            "provider": "openai",
            "api_key": user_key,
            "model_name": "gpt-4o",
            "fast_model_name": "gpt-4o-mini",
            "set_active": True,
        },
    )
    assert put_resp.status_code == 200

    upload_resp = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("byok_paper.pdf", make_pdf_bytes("BYOK inference test paper"), "application/pdf")},
    )
    assert upload_resp.status_code == 201
    job_id = upload_resp.json()["id"]
    paper_id = upload_resp.json()["paper_id"]

    recorded_calls = []

    class _RecordingMockProvider(MockLLMProvider):
        def __init__(self, chosen_model: str) -> None:
            super().__init__()
            self.model_name = chosen_model

    def _fake_get_or_create(
        self,
        provider=None,
        model=None,
        api_key=None,
        tier=ModelTier.PRIMARY,
        strict_errors=False,
        use_gateway=True,
    ):
        recorded_calls.append(
            {
                "provider": provider,
                "model": model,
                "api_key": api_key,
                "tier": tier,
                "strict_errors": strict_errors,
                "use_gateway": use_gateway,
            }
        )
        return _RecordingMockProvider(model or settings.LLM_MODEL)

    monkeypatch.setattr(LLMProviderFactory._pool, "get_or_create", _fake_get_or_create.__get__(LLMProviderFactory._pool))

    from types import SimpleNamespace
    from app.services.document_parser.docling_parser import DoclingDocumentParser

    stub_doc = SimpleNamespace(
        pages={1: object()},
        texts=[],
        pictures=[],
        export_to_markdown=lambda: "# BYOK Paper\n\n## Abstract\nBYOK inference test paper.\n" + ("word " * 30),
    )
    stub_conv = SimpleNamespace(
        convert=lambda file_path, **kwargs: SimpleNamespace(status="success", document=stub_doc, errors=[])
    )
    monkeypatch.setattr(
        "app.workers.pipeline.pipeline_stage.build_document_parser",
        lambda: DoclingDocumentParser(converter_factory=lambda do_ocr: stub_conv),
    )

    pipeline = PaperAnalysisPipeline(cache=cache, enable_phase2_enrichment=True)
    async with session_maker() as session:
        await pipeline.execute(job_id, session, await_background=True)

    # Phase 1 PRIMARY + Phase 2 FAST calls both used the user's OpenAI config with strict_errors=True
    assert any(
        c["provider"] == "openai"
        and c["model"] == "gpt-4o"
        and c["api_key"] == user_key
        and c["tier"] == ModelTier.PRIMARY
        and c["strict_errors"] is True
        and c["use_gateway"] is False
        for c in recorded_calls
    )
    assert any(
        c["provider"] == "openai"
        and c["model"] == "gpt-4o-mini"
        and c["api_key"] == user_key
        and c["tier"] == ModelTier.FAST
        and c["strict_errors"] is True
        for c in recorded_calls
    )

    async with session_maker() as session:
        job_row = (await session.execute(select(AnalysisJob).where(AnalysisJob.id == job_id))).scalar_one()
        assert job_row.status == "COMPLETED"
        res_row = (
            await session.execute(select(AnalysisResult).where(AnalysisResult.paper_id == paper_id))
        ).scalar_one()
        assert res_row.model_used == "gpt-4o"

    # Also verify async regeneration routes through the user's active BYOK key
    recorded_calls.clear()
    new_profile = BackgroundProfileVO(
        academic_level="PhD",
        domain_familiarity="Expert",
        math_comfort_level="Formal",
        preferred_explanation_style="Concise",
    )
    regen_resp = client.put(
        "/api/v1/profile/background",
        headers=headers,
        json={
            "academic_level": "PhD",
            "domain_familiarity": "Expert",
            "math_comfort_level": "Formal",
            "preferred_explanation_style": "Concise",
        },
    )
    assert regen_resp.status_code == 200

    async with session_maker() as session:
        regen_job = AnalysisJob(
            paper_id=paper_id,
            status="QUEUED",
            current_step="Queued",
            progress_percentage=10.0,
        )
        session.add(regen_job)
        await session.commit()
        regen_job_id = regen_job.id

    await AnalysisResultsService.execute_regeneration_job(
        job_id=regen_job_id,
        paper_id=paper_id,
        profile=new_profile,
        session_maker=session_maker,
        cache=cache,
        storage_service=storage,
    )
    assert any(
        c["provider"] == "openai"
        and c["model"] == "gpt-4o"
        and c["api_key"] == user_key
        and c["strict_errors"] is True
        for c in recorded_calls
    )


@pytest.mark.asyncio
async def test_byok_fail_fast_never_falls_back_to_mock_and_scrubs_secret_regression(
    api_ctx, register_user, make_pdf_bytes, monkeypatch
):
    from app.api.dependencies import get_job_dispatcher
    from app.core.encryption import SecretSanitizer
    from app.database.models.models import AnalysisJob
    from app.domain.value_objects import ModelTier
    from app.providers.llm.base import BaseLLMProvider, LLMInferenceError
    from app.providers.llm.factory import LLMProviderFactory
    from app.workers.dispatcher import IJobDispatcher
    from app.workers.pipeline.pipeline_orchestrator import PaperAnalysisPipeline

    client, session_maker, cache, _ = api_ctx

    class _NoOpDispatcher(IJobDispatcher):
        async def dispatch_analysis(self, job_id: str) -> None:
            return None

        async def dispatch_regeneration(self, *args, **kwargs) -> None:
            return None

    client.app.dependency_overrides[get_job_dispatcher] = lambda: _NoOpDispatcher()

    _, headers = register_user(email="failfast@prism.test", password="Password123!")
    raw_secret = "AIzaSyFailFastSecret99887766"
    client.put(
        "/api/v1/settings/api-keys/",
        headers=headers,
        json={"provider": "gemini", "api_key": raw_secret, "set_active": True},
    )

    upload_resp = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("failfast.pdf", make_pdf_bytes("Fail fast BYOK test"), "application/pdf")},
    )
    assert upload_resp.status_code == 201
    job_id = upload_resp.json()["id"]

    class _FailingStrictProvider(BaseLLMProvider):
        model_name = "gemini-2.5-flash"

        async def generate(self, prompt, system_prompt=None, temperature=0.2, images=None, thinking_mode="off"):
            raise LLMInferenceError(
                SecretSanitizer.sanitize_error(
                    RuntimeError(f"401 API_KEY_INVALID for key {raw_secret}"),
                    [raw_secret],
                )
            )

        async def generate_structured(
            self, prompt, response_model, system_prompt=None, temperature=0.1, images=None, thinking_mode="off"
        ):
            raise LLMInferenceError(
                SecretSanitizer.sanitize_error(
                    RuntimeError(f"401 API_KEY_INVALID for key {raw_secret}"),
                    [raw_secret],
                )
            )

    def _failing_pool_get(self, config, tier=ModelTier.PRIMARY):
        assert config is not None and config.strict_errors is True
        return _FailingStrictProvider()

    monkeypatch.setattr(
        LLMProviderFactory._pool,
        "get_for_config",
        _failing_pool_get.__get__(LLMProviderFactory._pool),
    )

    from types import SimpleNamespace
    from app.services.document_parser.docling_parser import DoclingDocumentParser

    stub_doc = SimpleNamespace(
        pages={1: object()},
        texts=[],
        pictures=[],
        export_to_markdown=lambda: "# Fail Fast Paper\n\n## Abstract\nFail fast BYOK test.\n" + ("word " * 30),
    )
    stub_conv = SimpleNamespace(
        convert=lambda file_path, **kwargs: SimpleNamespace(status="success", document=stub_doc, errors=[])
    )
    monkeypatch.setattr(
        "app.workers.pipeline.pipeline_stage.build_document_parser",
        lambda: DoclingDocumentParser(converter_factory=lambda do_ocr: stub_conv),
    )

    pipeline = PaperAnalysisPipeline(cache=cache, enable_phase2_enrichment=False)
    async with session_maker() as session:
        await pipeline.execute(job_id, session, await_background=True)

    async with session_maker() as session:
        job_row = (await session.execute(select(AnalysisJob).where(AnalysisJob.id == job_id))).scalar_one()
        assert job_row.status == "FAILED"
        assert job_row.error_message is not None
        assert raw_secret not in job_row.error_message
        assert "authentication failed" in job_row.error_message.lower()


def test_byok_exempt_from_daily_analysis_quota_regression(
    api_ctx, register_user, make_pdf_bytes, monkeypatch
):
    from app.api.dependencies import get_job_dispatcher
    from app.core.config import settings
    from app.workers.dispatcher import IJobDispatcher

    client, _, _, _ = api_ctx

    class _NoOpDispatcher(IJobDispatcher):
        async def dispatch_analysis(self, job_id: str) -> None:
            return None

        async def dispatch_regeneration(self, *args, **kwargs) -> None:
            return None

    client.app.dependency_overrides[get_job_dispatcher] = lambda: _NoOpDispatcher()
    monkeypatch.setattr(settings, "DAILY_ANALYSIS_LIMIT_PER_USER", 1)

    _, headers = register_user(email="noquota-byok@prism.test", password="Password123!")
    client.put(
        "/api/v1/settings/api-keys/",
        headers=headers,
        json={"provider": "openai", "api_key": "sk-proj-NoQuotaUserKey1234", "set_active": True},
    )

    first = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("b1.pdf", make_pdf_bytes("byok quota 1"), "application/pdf")},
    )
    second = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("b2.pdf", make_pdf_bytes("byok quota 2"), "application/pdf")},
    )
    assert first.status_code == 201
    assert second.status_code == 201
