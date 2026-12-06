import hashlib
from typing import Dict, Optional, Tuple

from app.core.config import settings
from app.domain.value_objects import ModelTier
from app.providers.llm.base import BaseLLMProvider
from app.providers.llm.gemini_provider import GeminiMultimodalProvider
from app.providers.llm.langchain_provider import LangChainLLMProvider
from app.providers.llm.mock_provider import MockLLMProvider
from app.providers.llm.ollama_provider import OllamaMultimodalProvider


class LLMProviderPool:
    """
    Encapsulates pooled, tier-aware LLM provider instances so agents share
    SDK/HTTP connection pools instead of re-instantiating clients per job.
    """

    def __init__(self) -> None:
        self._instances: Dict[Tuple[str, str, str], BaseLLMProvider] = {}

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
    ) -> BaseLLMProvider:
        default_provider, default_model, default_key = self.resolve_tier_config(tier)
        selected = (provider or default_provider).lower()
        chosen_model = model or default_model
        chosen_key = api_key if api_key is not None else default_key

        cache_key = (selected, chosen_model, self._key_fingerprint(chosen_key))
        cached = self._instances.get(cache_key)
        if cached is not None:
            return cached

        instance = self._instantiate(selected, chosen_model, chosen_key)
        self._instances[cache_key] = instance
        return instance

    @staticmethod
    def _instantiate(selected: str, chosen_model: str, chosen_key: Optional[str]) -> BaseLLMProvider:
        if selected == "mock":
            return MockLLMProvider()
        if selected == "gemini":
            return GeminiMultimodalProvider(model=chosen_model, api_key=chosen_key)
        if selected == "ollama":
            return OllamaMultimodalProvider(model=chosen_model)
        if selected in ("openai", "anthropic"):
            return LangChainLLMProvider(provider=selected, model=chosen_model, api_key=chosen_key)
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
    ) -> BaseLLMProvider:
        return cls._pool.get_or_create(provider=provider, model=model, api_key=api_key, tier=tier)

    @classmethod
    async def aclose_all(cls) -> None:
        await cls._pool.aclose_all()

    @classmethod
    def reset_pool(cls) -> None:
        cls._pool.clear()
