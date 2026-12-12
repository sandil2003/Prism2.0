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
