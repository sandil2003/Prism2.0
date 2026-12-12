from collections import OrderedDict
import hashlib
from typing import Optional, Tuple

from app.core.config import settings
from app.domain.value_objects import ModelTier, ResolvedLLMConfig
from app.providers.llm.base import BaseLLMProvider, LLMProviderAuthError
from app.providers.llm.gemini_provider import GeminiMultimodalProvider
from app.providers.llm.langchain_provider import LangChainLLMProvider
from app.providers.llm.mock_provider import MockLLMProvider
from app.providers.llm.ollama_provider import OllamaMultimodalProvider


class LLMProviderPool:
    """
    Encapsulates bounded LRU, tier-aware LLM provider instances so agents share
    SDK/HTTP connection pools instead of re-instantiating clients per job while
    bounding memory for multi-tenant BYOK keys.
    """

    def __init__(self, max_size: int = 128) -> None:
        self._max_size = max(1, max_size)
        self._instances: OrderedDict[Tuple[str, str, str, bool, bool], BaseLLMProvider] = OrderedDict()

    @staticmethod
    def _key_fingerprint(api_key: Optional[str]) -> str:
        if not api_key:
            return ""
        return hashlib.sha256(api_key.encode("utf-8")).hexdigest()[:12]

    def resolve_tier_config(self, tier: ModelTier) -> Tuple[str, str, Optional[str]]:
        if tier == ModelTier.FAST:
            provider = (settings.LLM_FAST_PROVIDER or settings.LLM_PROVIDER).lower()
            model = settings.LLM_FAST_MODEL or settings.LLM_MODEL
            api_key = settings.LLM_FAST_API_KEY if settings.LLM_FAST_API_KEY is not None else settings.LLM_API_KEY
            return provider, model, api_key
        return settings.LLM_PROVIDER.lower(), settings.LLM_MODEL, settings.LLM_API_KEY

    def get_or_create(
        self,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        tier: ModelTier = ModelTier.PRIMARY,
        strict_errors: bool = False,
        use_gateway: bool = True,
    ) -> BaseLLMProvider:
        default_provider, default_model, default_key = self.resolve_tier_config(tier)
        selected = (provider or default_provider).lower()
        chosen_model = model or default_model
        chosen_key = api_key if api_key is not None else default_key

        cache_key = (
            selected,
            chosen_model,
            self._key_fingerprint(chosen_key),
            bool(strict_errors),
            bool(use_gateway),
        )
        cached = self._instances.get(cache_key)
        if cached is not None:
            self._instances.move_to_end(cache_key)
            return cached

        instance = self._instantiate(
            selected,
            chosen_model,
            chosen_key,
            strict_errors=strict_errors,
            use_gateway=use_gateway,
        )
        self._instances[cache_key] = instance
        while len(self._instances) > self._max_size:
            self._instances.popitem(last=False)
        return instance

    def get_for_config(
        self,
        config: Optional[ResolvedLLMConfig],
        tier: ModelTier = ModelTier.PRIMARY,
    ) -> BaseLLMProvider:
        if config is None:
            return self.get_or_create(tier=tier)
        provider, model, api_key = config.resolve_for_tier(tier)
        return self.get_or_create(
            provider=provider,
            model=model,
            api_key=api_key,
            tier=tier,
            strict_errors=config.strict_errors,
            use_gateway=not config.is_user_key,
        )

    def evict_key(self, api_key: Optional[str]) -> int:
        fingerprint = self._key_fingerprint(api_key)
        if not fingerprint:
            return 0
        to_remove = [k for k in self._instances if k[2] == fingerprint]
        for key in to_remove:
            self._instances.pop(key, None)
        return len(to_remove)

    @staticmethod
    def _instantiate(
        selected: str,
        chosen_model: str,
        chosen_key: Optional[str],
        strict_errors: bool = False,
        use_gateway: bool = True,
    ) -> BaseLLMProvider:
        if selected == "mock":
            if strict_errors:
                raise LLMProviderAuthError("Mock provider cannot be used for strict BYOK inference.")
            return MockLLMProvider()
        if selected == "gemini":
            return GeminiMultimodalProvider(
                model=chosen_model,
                api_key=chosen_key,
                strict_errors=strict_errors,
                use_gateway=use_gateway,
            )
        if selected == "ollama":
            return OllamaMultimodalProvider(model=chosen_model)
        if selected in ("openai", "anthropic"):
            return LangChainLLMProvider(
                provider=selected,
                model=chosen_model,
                api_key=chosen_key,
                strict_errors=strict_errors,
            )
        if strict_errors:
            raise LLMProviderAuthError(f"Unsupported strict LLM provider: '{selected}'.")
        return MockLLMProvider()

    async def aclose_all(self) -> None:
        for instance in list(self._instances.values()):
            await instance.aclose()
        self._instances.clear()

    def clear(self) -> None:
        self._instances.clear()


class LLMProviderFactory:
    """Facade for acquiring pooled, tier-routed multimodal LLM provider instances."""

    _pool = LLMProviderPool()

    @classmethod
    def create(
        cls,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        tier: ModelTier = ModelTier.PRIMARY,
        strict_errors: bool = False,
        use_gateway: bool = True,
    ) -> BaseLLMProvider:
        return cls._pool.get_or_create(
            provider=provider,
            model=model,
            api_key=api_key,
            tier=tier,
            strict_errors=strict_errors,
            use_gateway=use_gateway,
        )

    @classmethod
    def create_for_config(
        cls,
        config: Optional[ResolvedLLMConfig],
        tier: ModelTier = ModelTier.PRIMARY,
    ) -> BaseLLMProvider:
        return cls._pool.get_for_config(config=config, tier=tier)

    @classmethod
    def evict_key(cls, api_key: Optional[str]) -> int:
        return cls._pool.evict_key(api_key)

    @classmethod
    async def aclose_all(cls) -> None:
        await cls._pool.aclose_all()

    @classmethod
    def reset_pool(cls) -> None:
        cls._pool.clear()
