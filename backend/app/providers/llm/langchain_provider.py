import base64
from typing import Any, List, Optional, Type, TypeVar
from pydantic import BaseModel

from app.core.config import settings
from app.core.logging import logger
from app.domain.value_objects import ImagePayload
from app.providers.llm.base import BaseLLMProvider
from app.providers.llm.mock_provider import MockLLMProvider

T = TypeVar("T", bound=BaseModel)


class LangChainLLMProvider(BaseLLMProvider):
    """LangChain model provider supporting OpenAI, Anthropic, and Gemini with multimodal blocks."""

    def __init__(
        self,
        provider: str = settings.LLM_PROVIDER,
        model: str = settings.LLM_MODEL,
        api_key: Optional[str] = settings.LLM_API_KEY,
    ) -> None:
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

    @staticmethod
    def _build_human_content(prompt: str, images: Optional[List[ImagePayload]]) -> Any:
        if not images:
            return prompt
        blocks: List[dict] = [{"type": "text", "text": prompt}]
        for img in images:
            b64 = base64.b64encode(img.data_bytes).decode("ascii")
            blocks.append({"type": "text", "text": f"[Figure {img.figure_id}]: {img.caption}"})
            blocks.append({"type": "image_url", "image_url": {"url": f"data:{img.mime_type};base64,{b64}"}})
        return blocks

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.2,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> str:
        if not self.client:
            return await self.mock_fallback.generate(prompt, system_prompt, temperature, images, thinking_mode)
        try:
            from langchain_core.messages import HumanMessage, SystemMessage
            messages = []
            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))
            messages.append(HumanMessage(content=self._build_human_content(prompt, images)))
            response = await self.client.ainvoke(messages)
            return str(response.content)
        except Exception as exc:
            logger.error(f"LangChain LLM Error: {exc}. Falling back to mock response.")
            return await self.mock_fallback.generate(prompt, system_prompt, temperature, images, thinking_mode)

    async def generate_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> T:
        if not self.client:
            return await self.mock_fallback.generate_structured(
                prompt, response_model, system_prompt, temperature, images, thinking_mode
            )
        try:
            from langchain_core.messages import HumanMessage, SystemMessage
            structured_llm = self.client.with_structured_output(response_model)
            messages = []
            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))
            messages.append(HumanMessage(content=self._build_human_content(prompt, images)))
            return await structured_llm.ainvoke(messages)
        except Exception as exc:
            logger.error(f"LangChain Structured Output Error: {exc}. Falling back to mock structured response.")
            return await self.mock_fallback.generate_structured(
                prompt, response_model, system_prompt, temperature, images, thinking_mode
            )
