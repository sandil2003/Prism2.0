from typing import Optional

from app.core.config import settings
from app.providers.llm.base import BaseLLMProvider
from app.providers.llm.gemini_provider import GeminiMultimodalProvider
from app.providers.llm.langchain_provider import LangChainLLMProvider
from app.providers.llm.mock_provider import MockLLMProvider
from app.providers.llm.ollama_provider import OllamaMultimodalProvider


class LLMProviderFactory:
    """Creates the configured multimodal LLM provider cleanly via settings."""

    @staticmethod
    def create(
        provider: Optional[str] = None,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
    ) -> BaseLLMProvider:
        selected = (provider or settings.LLM_PROVIDER).lower()
        chosen_model = model or settings.LLM_MODEL
        chosen_key = api_key if api_key is not None else settings.LLM_API_KEY

        if selected == "mock":
            return MockLLMProvider()
        if selected == "gemini":
            return GeminiMultimodalProvider(model=chosen_model, api_key=chosen_key)
        if selected == "ollama":
            return OllamaMultimodalProvider(model=chosen_model)
        if selected in ("openai", "anthropic"):
            return LangChainLLMProvider(provider=selected, model=chosen_model, api_key=chosen_key)
        return MockLLMProvider()
