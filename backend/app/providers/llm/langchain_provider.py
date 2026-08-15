from typing import Type, TypeVar, Optional
from pydantic import BaseModel
from app.core.config import settings
from app.providers.llm.base import BaseLLMProvider
from app.providers.llm.mock_provider import MockLLMProvider
from app.core.logging import logger

T = TypeVar("T", bound=BaseModel)

class LangChainLLMProvider(BaseLLMProvider):
    """LangChain / DeepAgent model provider supporting OpenAI, Anthropic, and Gemini."""

    def __init__(self, provider: str = settings.LLM_PROVIDER, model: str = settings.LLM_MODEL, api_key: Optional[str] = settings.LLM_API_KEY):
        self.provider = provider.lower()
        self.model_name = model
        self.api_key = api_key
        self.mock_fallback = MockLLMProvider()

        if self.provider == "mock" or not self.api_key or self.api_key == "mock_key":
            self.client = None
        elif self.provider == "openai":
            from langchain_openai import ChatOpenAI
            self.client = ChatOpenAI(model=self.model_name, api_key=self.api_key)
        elif self.provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            self.client = ChatAnthropic(model=self.model_name, api_key=self.api_key)
        elif self.provider == "gemini":
            from langchain_google_genai import ChatGoogleGenerativeAI
            self.client = ChatGoogleGenerativeAI(model=self.model_name, google_api_key=self.api_key)
        else:
            self.client = None

    async def generate(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.2) -> str:
        if not self.client:
            return await self.mock_fallback.generate(prompt, system_prompt, temperature)
        try:
            from langchain_core.messages import SystemMessage, HumanMessage
            messages = []
            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))
            messages.append(HumanMessage(content=prompt))
            response = await self.client.ainvoke(messages)
            return str(response.content)
        except Exception as e:
            logger.error(f"LangChain LLM Error: {e}. Falling back to mock response.")
            return await self.mock_fallback.generate(prompt, system_prompt, temperature)

    async def generate_structured(self, prompt: str, response_model: Type[T], system_prompt: Optional[str] = None, temperature: float = 0.1) -> T:
        if not self.client:
            return await self.mock_fallback.generate_structured(prompt, response_model, system_prompt, temperature)
        try:
            from langchain_core.messages import SystemMessage, HumanMessage
            structured_llm = self.client.with_structured_output(response_model)
            messages = []
            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))
            messages.append(HumanMessage(content=prompt))
            result = await structured_llm.ainvoke(messages)
            return result
        except Exception as e:
            logger.error(f"LangChain Structured Output Error: {e}. Falling back to mock structured response.")
            return await self.mock_fallback.generate_structured(prompt, response_model, system_prompt, temperature)
