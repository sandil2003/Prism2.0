import base64
from typing import Any, Dict, List, Optional, Tuple, Type, TypeVar
from pydantic import BaseModel

from app.core.config import settings
from app.core.encryption import SecretSanitizer
from app.core.logging import logger
from app.domain.value_objects import ImagePayload, TokenUsage
from app.providers.llm.base import BaseLLMProvider, LLMInferenceError, LLMProviderAuthError, StructuredResponse
from app.providers.llm.mock_provider import MockLLMProvider

T = TypeVar("T", bound=BaseModel)

_THINKING_BUDGETS = {
    "off": 0,
    "low": 1024,
    "medium": 4096,
    "high": 8192,
}


class LangChainLLMProvider(BaseLLMProvider):
    """
    LangChain model provider supporting OpenAI, Anthropic, and Gemini with:
    - Proper temperature & thinking_mode wiring per provider
    - Reused underlying chat clients keyed by (temperature, thinking_mode)
    - Real token usage extraction via include_raw=True structured outputs
    """

    def __init__(
        self,
        provider: str = settings.LLM_PROVIDER,
        model: str = settings.LLM_MODEL,
        api_key: Optional[str] = settings.LLM_API_KEY,
        strict_errors: bool = False,
    ) -> None:
        self.provider = provider.lower()
        self.model_name = model
        self.api_key = api_key
        self._strict_errors = strict_errors
        self.mock_fallback = MockLLMProvider()
        self._client_cache: Dict[Tuple[float, str], Any] = {}
        if self._strict_errors and (not self.api_key or self.api_key.strip().lower() in ("", "mock_key")):
            raise LLMProviderAuthError(f"Invalid or missing {self.provider} API key.")
        self.client = self._create_chat_client(temperature=0.1, thinking_mode="off")

    def build_model_kwargs(self, temperature: float, thinking_mode: str) -> Dict[str, Any]:
        """Build provider-specific kwargs wiring both temperature and thinking_mode cleanly."""
        mode = (thinking_mode or "off").lower()
        budget = _THINKING_BUDGETS.get(mode, 0)

        if self.provider == "openai":
            kwargs: Dict[str, Any] = {"model": self.model_name, "api_key": self.api_key}
            if mode != "off":
                kwargs["reasoning_effort"] = mode if mode in ("low", "medium", "high") else "medium"
            else:
                kwargs["temperature"] = temperature
            return kwargs

        if self.provider == "anthropic":
            kwargs = {"model": self.model_name, "api_key": self.api_key}
            if budget > 0:
                kwargs["temperature"] = 1.0
                kwargs["thinking"] = {"type": "enabled", "budget_tokens": budget}
            else:
                kwargs["temperature"] = temperature
            return kwargs

        if self.provider == "gemini":
            kwargs = {
                "model": self.model_name,
                "google_api_key": self.api_key,
                "temperature": temperature,
            }
            if budget > 0:
                kwargs["thinking_budget"] = budget
            return kwargs

        return {}

    def _create_chat_client(self, temperature: float, thinking_mode: str) -> Any:
        if self.provider == "mock" or not self.api_key or self.api_key == "mock_key":
            return None
        cache_key = (round(float(temperature), 3), (thinking_mode or "off").lower())
        if cache_key in self._client_cache:
            return self._client_cache[cache_key]

        kwargs = self.build_model_kwargs(temperature=temperature, thinking_mode=thinking_mode)
        client: Any = None
        if self.provider == "openai":
            from langchain_openai import ChatOpenAI
            client = ChatOpenAI(**kwargs)
        elif self.provider == "anthropic":
            from langchain_anthropic import ChatAnthropic
            client = ChatAnthropic(**kwargs)
        elif self.provider == "gemini":
            from langchain_google_genai import ChatGoogleGenerativeAI
            client = ChatGoogleGenerativeAI(**kwargs)

        if client is not None:
            self._client_cache[cache_key] = client
        return client

    @staticmethod
    def extract_usage(raw_message: Any) -> Optional[TokenUsage]:
        """Extract real token counts from a LangChain AIMessage usage_metadata dict."""
        meta = getattr(raw_message, "usage_metadata", None)
        if not isinstance(meta, dict):
            return None
        input_tokens = int(meta.get("input_tokens", 0) or 0)
        output_tokens = int(meta.get("output_tokens", 0) or 0)
        total_tokens = int(meta.get("total_tokens", 0) or 0)
        details = meta.get("output_token_details") or {}
        thinking_tokens = int(details.get("reasoning", 0) or 0) if isinstance(details, dict) else 0
        non_thinking_output = (
            max(0, output_tokens - thinking_tokens)
            if thinking_tokens and output_tokens >= thinking_tokens
            else output_tokens
        )
        return TokenUsage(
            input_tokens=input_tokens,
            output_tokens=non_thinking_output,
            thinking_tokens=thinking_tokens,
            total_tokens=total_tokens or (input_tokens + non_thinking_output + thinking_tokens),
            is_estimated=False,
        )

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
        client = self._create_chat_client(temperature=temperature, thinking_mode=thinking_mode)
        if not client:
            if self._strict_errors:
                raise LLMProviderAuthError(f"Invalid or missing {self.provider} API key.")
            return await self.mock_fallback.generate(prompt, system_prompt, temperature, images, thinking_mode)
        try:
            from langchain_core.messages import HumanMessage, SystemMessage
            messages = []
            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))
            messages.append(HumanMessage(content=self._build_human_content(prompt, images)))
            response = await client.ainvoke(messages)
            return str(response.content)
        except Exception as exc:
            if self._strict_errors:
                safe_msg = SecretSanitizer.sanitize_error(exc, [self.api_key])
                logger.error(f"LangChain strict LLM error: {safe_msg}")
                raise LLMInferenceError(safe_msg) from exc
            logger.error(f"LangChain LLM Error: {exc}. Falling back to mock response.")
            return await self.mock_fallback.generate(prompt, system_prompt, temperature, images, thinking_mode)

    async def generate_structured_with_usage(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> StructuredResponse[T]:
        client = self._create_chat_client(temperature=temperature, thinking_mode=thinking_mode)
        if not client:
            if self._strict_errors:
                raise LLMProviderAuthError(f"Invalid or missing {self.provider} API key.")
            return await self.mock_fallback.generate_structured_with_usage(
                prompt, response_model, system_prompt, temperature, images, thinking_mode
            )
        try:
            from langchain_core.messages import HumanMessage, SystemMessage
            structured_llm = client.with_structured_output(response_model, include_raw=True)
            messages = []
            if system_prompt:
                messages.append(SystemMessage(content=system_prompt))
            messages.append(HumanMessage(content=self._build_human_content(prompt, images)))
            raw_result = await structured_llm.ainvoke(messages)

            if isinstance(raw_result, dict) and "parsed" in raw_result:
                if raw_result.get("parsing_error"):
                    raise ValueError(f"Structured output parsing error: {raw_result['parsing_error']}")
                parsed = raw_result["parsed"]
                if not isinstance(parsed, response_model):
                    parsed = response_model.model_validate(parsed)
                usage = self.extract_usage(raw_result.get("raw")) or self._estimate_usage(
                    prompt, system_prompt, parsed, images
                )
                return StructuredResponse(data=parsed, usage=usage, model_name=self.model_name)

            parsed = raw_result if isinstance(raw_result, response_model) else response_model.model_validate(raw_result)
            usage = self._estimate_usage(prompt, system_prompt, parsed, images)
            return StructuredResponse(data=parsed, usage=usage, model_name=self.model_name)
        except Exception as exc:
            if self._strict_errors:
                safe_msg = SecretSanitizer.sanitize_error(exc, [self.api_key])
                logger.error(f"LangChain strict structured error: {safe_msg}")
                raise LLMInferenceError(safe_msg) from exc
            logger.error(f"LangChain Structured Output Error: {exc}. Falling back to mock structured response.")
            return await self.mock_fallback.generate_structured_with_usage(
                prompt, response_model, system_prompt, temperature, images, thinking_mode
            )

    async def generate_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> T:
        res = await self.generate_structured_with_usage(
            prompt=prompt,
            response_model=response_model,
            system_prompt=system_prompt,
            temperature=temperature,
            images=images,
            thinking_mode=thinking_mode,
        )
        return res.data
