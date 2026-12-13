import os
from typing import Any, List, Optional, Type, TypeVar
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


class GeminiMultimodalProvider(BaseLLMProvider):
    """Official google-genai SDK provider with native multimodal images, ThinkingConfig, and real usage telemetry."""

    _PLACEHOLDER_KEYS = {"", "mock_key", "your_llm_api_key_here", "your_gemini_api_key_here"}

    def __init__(
        self,
        model: str = settings.LLM_MODEL,
        api_key: Optional[str] = settings.LLM_API_KEY,
        strict_errors: bool = False,
        use_gateway: bool = True,
    ) -> None:
        self.model_name = model
        self._strict_errors = strict_errors
        self._use_gateway = use_gateway
        resolved_key = (api_key or "").strip()
        if resolved_key.lower() in self._PLACEHOLDER_KEYS:
            if strict_errors:
                raise LLMProviderAuthError("Invalid or missing Gemini API key.")
            env_key = os.getenv("GEMINI_API_KEY", "").strip()
            resolved_key = env_key if env_key.lower() not in self._PLACEHOLDER_KEYS else ""

        self._api_key = resolved_key or None
        self._fallback = MockLLMProvider()
        self._client = None
        if self._api_key:
            from google import genai
            from google.genai import types

            client_kwargs: dict[str, Any] = {"api_key": self._api_key}
            if self._use_gateway and settings.AI_GATEWAY_BASE_URL:
                client_kwargs["http_options"] = types.HttpOptions(base_url=settings.AI_GATEWAY_BASE_URL)
            self._client = genai.Client(**client_kwargs)
        elif strict_errors:
            raise LLMProviderAuthError("Invalid or missing Gemini API key.")
        else:
            logger.warning(
                "GeminiMultimodalProvider initialized without a valid LLM_API_KEY (or GEMINI_API_KEY); "
                "falling back to MockLLMProvider."
            )

    @classmethod
    def _strip_unsupported_schema_keys(cls, node: Any, *, preserve_dict_keys: bool = False) -> Any:
        if isinstance(node, list):
            return [cls._strip_unsupported_schema_keys(item) for item in node]
        if not isinstance(node, dict):
            return node

        cleaned: dict[str, Any] = {}
        for key, value in node.items():
            if not preserve_dict_keys and key == "default":
                continue
            if not preserve_dict_keys and key in ("properties", "$defs") and isinstance(value, dict):
                cleaned[key] = cls._strip_unsupported_schema_keys(value, preserve_dict_keys=True)
            else:
                cleaned[key] = cls._strip_unsupported_schema_keys(value, preserve_dict_keys=False)
        return cleaned

    @classmethod
    def _build_gemini_json_schema(cls, response_model: Type[BaseModel]) -> dict[str, Any]:
        """Build a Gemini-compatible JSON Schema from a Pydantic model without unsupported 'default' keys."""
        raw_schema = response_model.model_json_schema()
        return cls._strip_unsupported_schema_keys(raw_schema)

    def _build_contents(self, prompt: str, images: Optional[List[ImagePayload]]) -> list:
        from google.genai import types

        parts = []
        if images:
            for img in images:
                parts.append(f"[Figure {img.figure_id}]: {img.caption}")
                parts.append(types.Part.from_bytes(data=img.data_bytes, mime_type=img.mime_type))
        parts.append(prompt)
        return parts

    def _build_config(
        self,
        system_prompt: Optional[str],
        temperature: float,
        thinking_mode: str,
        response_model: Optional[Type[BaseModel]] = None,
    ):
        from google.genai import types

        budget = _THINKING_BUDGETS.get(thinking_mode.lower(), 0)
        cfg_kwargs: dict[str, Any] = {
            "temperature": temperature,
            "system_instruction": system_prompt,
            "max_output_tokens": settings.LLM_MAX_OUTPUT_TOKENS,
            "thinking_config": types.ThinkingConfig(thinking_budget=budget),
        }
        if response_model is not None:
            cfg_kwargs["response_mime_type"] = "application/json"
            cfg_kwargs["response_json_schema"] = self._build_gemini_json_schema(response_model)
        return types.GenerateContentConfig(**cfg_kwargs)

    @staticmethod
    def extract_usage(resp: Any) -> Optional[TokenUsage]:
        """Extract real input, output, and thinking token counts from a google-genai response."""
        meta = getattr(resp, "usage_metadata", None)
        if meta is None:
            return None
        prompt_tokens = int(getattr(meta, "prompt_token_count", 0) or 0)
        cand_tokens = int(getattr(meta, "candidates_token_count", 0) or 0)
        thought_tokens = int(getattr(meta, "thoughts_token_count", 0) or 0)
        total_tokens = int(getattr(meta, "total_token_count", 0) or 0)
        return TokenUsage(
            input_tokens=prompt_tokens,
            output_tokens=cand_tokens,
            thinking_tokens=thought_tokens,
            total_tokens=total_tokens,
            is_estimated=False,
        )

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.2,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> str:
        if not self._client:
            if self._strict_errors:
                raise LLMProviderAuthError("Invalid or missing Gemini API key.")
            return await self._fallback.generate(prompt, system_prompt, temperature, images, thinking_mode)
        try:
            resp = await self._client.aio.models.generate_content(
                model=self.model_name,
                contents=self._build_contents(prompt, images),
                config=self._build_config(system_prompt, temperature, thinking_mode),
            )
            return resp.text or ""
        except Exception as exc:
            if self._strict_errors:
                safe_msg = SecretSanitizer.sanitize_error(exc, [self._api_key])
                logger.error(f"Gemini strict generate error: {safe_msg}")
                raise LLMInferenceError(safe_msg) from exc
            logger.error(f"Gemini generate error: {exc}. Falling back to MockLLMProvider.")
            return await self._fallback.generate(prompt, system_prompt, temperature, images, thinking_mode)

    async def generate_structured_with_usage(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> StructuredResponse[T]:
        if not self._client:
            if self._strict_errors:
                raise LLMProviderAuthError("Invalid or missing Gemini API key.")
            return await self._fallback.generate_structured_with_usage(
                prompt, response_model, system_prompt, temperature, images, thinking_mode
            )
        try:
            resp = await self._client.aio.models.generate_content(
                model=self.model_name,
                contents=self._build_contents(prompt, images),
                config=self._build_config(system_prompt, temperature, thinking_mode, response_model),
            )
            if resp.parsed is not None and isinstance(resp.parsed, response_model):
                data = resp.parsed
            else:
                data = response_model.model_validate_json(resp.text or "{}")
            usage = self.extract_usage(resp) or self._estimate_usage(prompt, system_prompt, data, images)
            return StructuredResponse(data=data, usage=usage, model_name=self.model_name)
        except Exception as exc:
            if self._strict_errors:
                safe_msg = SecretSanitizer.sanitize_error(exc, [self._api_key])
                logger.error(f"Gemini strict structured error: {safe_msg}")
                raise LLMInferenceError(safe_msg) from exc
            logger.error(f"Gemini structured error: {exc}. Falling back to MockLLMProvider.")
            return await self._fallback.generate_structured_with_usage(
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

    async def aclose(self) -> None:
        if self._client is not None:
            aio_client = getattr(self._client, "aio", None)
            aclose_fn = getattr(aio_client, "aclose", None)
            if callable(aclose_fn):
                await aclose_fn()
