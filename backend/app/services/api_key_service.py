import asyncio
import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Tuple

from app.core.config import settings
from app.core.encryption import ISecretCipher, SecretSanitizer
from app.database.models.auth_models import UserApiKey
from app.domain.value_objects import PROVIDER_CATALOG, ResolvedLLMConfig
from app.providers.llm.factory import LLMProviderFactory
from app.repositories.api_key_repository import IUserApiKeyRepository
from app.schemas.api_key_schemas import (
    ProviderOptionResponse,
    UserApiKeyResponse,
    UserApiKeysSummaryResponse,
    UserApiKeyTestRequest,
    UserApiKeyTestResponse,
    UserApiKeyUpsertRequest,
)


class ApiKeyNotFoundError(Exception):
    """Raised when a requested user API key configuration does not exist."""


class ApiKeyValidationError(ValueError):
    """Raised when an API key request fails input or structural validation."""


class IProviderKeyValidator(ABC):
    """Abstract contract for performing a live minimal-token credential check."""

    @abstractmethod
    async def validate(self, provider: str, api_key: str, model: str) -> Tuple[bool, str]:
        """Validate the supplied API key against the provider and return (valid, message)."""
        pass


class DefaultProviderKeyValidator(IProviderKeyValidator):
    """Live provider validator using minimal-token calls with strict secret scrubbing."""

    _TIMEOUT_SECONDS = 15.0

    async def validate(self, provider: str, api_key: str, model: str) -> Tuple[bool, str]:
        normalized = provider.strip().lower()
        try:
            if normalized == "gemini":
                from google import genai
                from google.genai import types

                client = genai.Client(api_key=api_key)
                try:
                    await asyncio.wait_for(
                        client.aio.models.generate_content(
                            model=model,
                            contents="Reply with OK.",
                            config=types.GenerateContentConfig(
                                max_output_tokens=5,
                                temperature=0.0,
                            ),
                        ),
                        timeout=self._TIMEOUT_SECONDS,
                    )
                finally:
                    aio_client = getattr(client, "aio", None)
                    aclose_fn = getattr(aio_client, "aclose", None)
                    if callable(aclose_fn):
                        await aclose_fn()
                return True, f"Connected to Google Gemini ({model})."

            if normalized == "openai":
                from langchain_openai import ChatOpenAI

                llm = ChatOpenAI(
                    model=model,
                    api_key=api_key,
                    max_tokens=5,
                    temperature=0.0,
                    timeout=self._TIMEOUT_SECONDS,
                )
                await asyncio.wait_for(llm.ainvoke("Reply with OK."), timeout=self._TIMEOUT_SECONDS)
                return True, f"Connected to OpenAI ({model})."

            if normalized == "anthropic":
                from langchain_anthropic import ChatAnthropic

                llm = ChatAnthropic(
                    model=model,
                    api_key=api_key,
                    max_tokens=5,
                    temperature=0.0,
                    timeout=self._TIMEOUT_SECONDS,
                )
                await asyncio.wait_for(llm.ainvoke("Reply with OK."), timeout=self._TIMEOUT_SECONDS)
                return True, f"Connected to Anthropic ({model})."

            return False, f"Unsupported provider: {provider}"
        except Exception as exc:
            return False, SecretSanitizer.sanitize_error(exc, [api_key])


class IUserApiKeyService(ABC):
    """Service contract for managing user-provided LLM API keys and resolving inference config."""

    @abstractmethod
    async def get_settings_summary(self, user_id: str) -> UserApiKeysSummaryResponse:
        pass

    @abstractmethod
    async def upsert_key(self, user_id: str, data: UserApiKeyUpsertRequest) -> UserApiKeyResponse:
        pass

    @abstractmethod
    async def activate_provider(self, user_id: str, provider: str) -> UserApiKeyResponse:
        pass

    @abstractmethod
    async def deactivate_all(self, user_id: str) -> UserApiKeysSummaryResponse:
        pass

    @abstractmethod
    async def delete_key(self, user_id: str, provider: str) -> bool:
        pass

    @abstractmethod
    async def test_key(self, user_id: str, data: UserApiKeyTestRequest) -> UserApiKeyTestResponse:
        pass

    @abstractmethod
    async def resolve_active_llm_config(self, user_id: Optional[str]) -> Optional[ResolvedLLMConfig]:
        pass

    @abstractmethod
    async def has_active_user_key(self, user_id: Optional[str]) -> bool:
        pass


class UserApiKeyService(IUserApiKeyService):
    """Manages encrypted per-user API keys, key testing, and runtime LLM routing resolution."""

    _PLACEHOLDER_KEYS = {
        "",
        "mock_key",
        "your_llm_api_key_here",
        "your_gemini_api_key_here",
        "your_openai_api_key_here",
        "your_anthropic_api_key_here",
    }

    def __init__(
        self,
        repo: IUserApiKeyRepository,
        cipher: ISecretCipher,
        validator: Optional[IProviderKeyValidator] = None,
    ) -> None:
        self._repo = repo
        self._cipher = cipher
        self._validator = validator or DefaultProviderKeyValidator()

    @staticmethod
    def _validate_provider(provider: str) -> str:
        normalized = (provider or "").strip().lower()
        if normalized not in PROVIDER_CATALOG:
            raise ApiKeyValidationError(f"Unsupported LLM provider '{provider}'.")
        return normalized

    @classmethod
    def _validate_raw_key(cls, raw_key: str) -> str:
        cleaned = (raw_key or "").strip()
        if not cleaned or cleaned.lower() in cls._PLACEHOLDER_KEYS or len(cleaned) < 8:
            raise ApiKeyValidationError("Please provide a valid provider API key (minimum 8 characters).")
        return cleaned

    @staticmethod
    def _evict_cached_key(plaintext_key: Optional[str]) -> None:
        if not plaintext_key:
            return
        evict_fn = getattr(LLMProviderFactory, "evict_key", None)
        if callable(evict_fn):
            evict_fn(plaintext_key)

    @staticmethod
    def _to_response(entity: UserApiKey) -> UserApiKeyResponse:
        status_val = entity.validation_status if entity.validation_status in ("unverified", "valid", "invalid") else "unverified"
        return UserApiKeyResponse(
            id=entity.id,
            provider=entity.provider,  # type: ignore[arg-type]
            key_hint=entity.key_hint,
            model_name=entity.model_name,
            fast_model_name=entity.fast_model_name,
            is_active=bool(entity.is_active),
            validation_status=status_val,  # type: ignore[arg-type]
            last_validated_at=entity.last_validated_at,
            created_at=entity.created_at or datetime.utcnow(),
            updated_at=entity.updated_at or datetime.utcnow(),
        )

    @staticmethod
    def _supported_provider_options() -> List[ProviderOptionResponse]:
        return [
            ProviderOptionResponse(
                provider=entry.provider.value,  # type: ignore[arg-type]
                display_name=entry.display_name,
                default_model=entry.default_model,
                default_fast_model=entry.default_fast_model,
                recommended_models=list(entry.recommended_models),
            )
            for entry in PROVIDER_CATALOG.values()
        ]

    async def get_settings_summary(self, user_id: str) -> UserApiKeysSummaryResponse:
        rows = await self._repo.list_by_user(user_id)
        active = next((row for row in rows if row.is_active), None)
        active_model: Optional[str] = None
        if active is not None:
            catalog_entry = PROVIDER_CATALOG.get(active.provider)
            active_model = active.model_name or (catalog_entry.default_model if catalog_entry else None)

        return UserApiKeysSummaryResponse(
            active_mode="byok" if active is not None else "system",
            active_provider=active.provider if active is not None else None,  # type: ignore[arg-type]
            active_model=active_model,
            system_default_provider=settings.LLM_PROVIDER.lower(),
            system_default_model=settings.LLM_MODEL,
            keys=[self._to_response(row) for row in rows],
            supported_providers=self._supported_provider_options(),
        )

    async def upsert_key(self, user_id: str, data: UserApiKeyUpsertRequest) -> UserApiKeyResponse:
        provider = self._validate_provider(data.provider)
        existing = await self._repo.get_by_user_and_provider(user_id, provider)

        if existing is None and not data.api_key:
            raise ApiKeyValidationError("API key is required when configuring a new provider.")

        if data.set_active:
            await self._repo.deactivate_all_for_user(user_id)

        now = datetime.utcnow()
        if existing is None:
            raw_key = self._validate_raw_key(data.api_key or "")
            entity = UserApiKey(
                user_id=user_id,
                provider=provider,
                encrypted_api_key=self._cipher.encrypt(raw_key),
                key_hint=self._cipher.mask_key(raw_key),
                model_name=data.model_name,
                fast_model_name=data.fast_model_name,
                is_active=bool(data.set_active),
                validation_status="unverified",
                last_validated_at=None,
                created_at=now,
                updated_at=now,
            )
            saved = await self._repo.add(entity)
            return self._to_response(saved)

        if data.api_key is not None:
            raw_key = self._validate_raw_key(data.api_key)
            try:
                old_key = self._cipher.decrypt(existing.encrypted_api_key)
                self._evict_cached_key(old_key)
            except ValueError:
                pass
            existing.encrypted_api_key = self._cipher.encrypt(raw_key)
            existing.key_hint = self._cipher.mask_key(raw_key)
            existing.validation_status = "unverified"
            existing.last_validated_at = None

        existing.model_name = data.model_name
        existing.fast_model_name = data.fast_model_name
        existing.is_active = bool(data.set_active)
        existing.updated_at = now
        updated = await self._repo.update(existing)
        return self._to_response(updated)

    async def activate_provider(self, user_id: str, provider: str) -> UserApiKeyResponse:
        normalized = self._validate_provider(provider)
        target = await self._repo.get_by_user_and_provider(user_id, normalized)
        if not target:
            raise ApiKeyNotFoundError(f"No API key configured for provider '{normalized}'.")
        await self._repo.deactivate_all_for_user(user_id)
        target.is_active = True
        target.updated_at = datetime.utcnow()
        updated = await self._repo.update(target)
        return self._to_response(updated)

    async def deactivate_all(self, user_id: str) -> UserApiKeysSummaryResponse:
        await self._repo.deactivate_all_for_user(user_id)
        return await self.get_settings_summary(user_id)

    async def delete_key(self, user_id: str, provider: str) -> bool:
        normalized = self._validate_provider(provider)
        existing = await self._repo.get_by_user_and_provider(user_id, normalized)
        if not existing:
            return False
        try:
            old_key = self._cipher.decrypt(existing.encrypted_api_key)
            self._evict_cached_key(old_key)
        except ValueError:
            pass
        return await self._repo.delete_by_user_and_provider(user_id, normalized)

    async def test_key(self, user_id: str, data: UserApiKeyTestRequest) -> UserApiKeyTestResponse:
        provider = self._validate_provider(data.provider)
        stored = await self._repo.get_by_user_and_provider(user_id, provider)

        testing_stored = data.api_key is None
        if data.api_key is not None:
            candidate_key = self._validate_raw_key(data.api_key)
        elif stored is not None:
            candidate_key = self._cipher.decrypt(stored.encrypted_api_key)
        else:
            raise ApiKeyValidationError(f"Enter an API key or save one for '{provider}' before testing.")

        catalog_entry = PROVIDER_CATALOG[provider]
        chosen_model = data.model_name or (stored.model_name if stored else None) or catalog_entry.default_model

        started = time.perf_counter()
        valid, message = await self._validator.validate(provider, candidate_key, chosen_model)
        latency_ms = round((time.perf_counter() - started) * 1000.0, 1)

        if testing_stored and stored is not None:
            stored.validation_status = "valid" if valid else "invalid"
            stored.last_validated_at = datetime.utcnow()
            stored.updated_at = datetime.utcnow()
            await self._repo.update(stored)

        return UserApiKeyTestResponse(
            provider=provider,  # type: ignore[arg-type]
            model=chosen_model,
            valid=valid,
            message=message,
            latency_ms=latency_ms,
        )

    async def resolve_active_llm_config(self, user_id: Optional[str]) -> Optional[ResolvedLLMConfig]:
        if not user_id:
            return None
        active = await self._repo.get_active_by_user(user_id)
        if not active:
            return None
        catalog_entry = PROVIDER_CATALOG.get(active.provider)
        if not catalog_entry:
            return None
        plaintext = self._cipher.decrypt(active.encrypted_api_key)
        primary_model = active.model_name or catalog_entry.default_model
        fast_model = active.fast_model_name or active.model_name or catalog_entry.default_fast_model
        return ResolvedLLMConfig(
            provider=active.provider,
            model=primary_model,
            fast_model=fast_model,
            api_key=plaintext,
            is_user_key=True,
            key_id=active.id,
            strict_errors=True,
        )

    async def has_active_user_key(self, user_id: Optional[str]) -> bool:
        if not user_id:
            return False
        active = await self._repo.get_active_by_user(user_id)
        return active is not None
