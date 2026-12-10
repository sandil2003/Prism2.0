import asyncio
import base64
from typing import Any, Dict, List, Optional, Type, TypeVar
import httpx
from pydantic import BaseModel

from app.core.config import settings
from app.core.logging import logger
from app.domain.value_objects import ImagePayload, TokenUsage
from app.providers.llm.base import BaseLLMProvider, StructuredResponse
from app.providers.llm.mock_provider import MockLLMProvider

T = TypeVar("T", bound=BaseModel)


class OllamaMultimodalProvider(BaseLLMProvider):
    """
    Local Ollama /api/chat provider with pooled httpx.AsyncClient reuse,
    asyncio.Semaphore concurrency limiting, and real prompt_eval_count/eval_count accounting.
    """

    def __init__(
        self,
        model: str = settings.LLM_MODEL,
        base_url: str = settings.OLLAMA_BASE_URL,
        num_ctx: int = settings.OLLAMA_NUM_CTX,
        max_concurrency: int = settings.OLLAMA_MAX_CONCURRENCY,
    ) -> None:
        self.model_name = model
        self._base_url = base_url.rstrip("/")
        self._num_ctx = num_ctx
        self._max_concurrency = max(1, max_concurrency)
        self._semaphore = asyncio.Semaphore(self._max_concurrency)
        self._http_client: Optional[httpx.AsyncClient] = None
        self._fallback = MockLLMProvider()

    @property
    def max_concurrency(self) -> int:
        return self._max_concurrency

    def _get_http_client(self) -> httpx.AsyncClient:
        if self._http_client is None or self._http_client.is_closed:
            limits = httpx.Limits(
                max_connections=self._max_concurrency + 2,
                max_keepalive_connections=self._max_concurrency + 1,
            )
            self._http_client = httpx.AsyncClient(
                base_url=self._base_url,
                timeout=httpx.Timeout(240.0, connect=15.0),
                limits=limits,
            )
        return self._http_client

    async def aclose(self) -> None:
        if self._http_client is not None and not self._http_client.is_closed:
            await self._http_client.aclose()
            self._http_client = None

    def build_payload(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        images: Optional[List[ImagePayload]],
        thinking_mode: str,
        response_model: Optional[Type[BaseModel]] = None,
    ) -> Dict[str, Any]:
        messages: List[Dict[str, Any]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        user_msg: Dict[str, Any] = {"role": "user", "content": prompt}
        if images:
            caption_notes = "\n".join(f"- Figure {img.figure_id}: {img.caption}" for img in images)
            user_msg["content"] = f"{prompt}\n\nAttached Key Figures:\n{caption_notes}"
            user_msg["images"] = [base64.b64encode(img.data_bytes).decode("ascii") for img in images]
        messages.append(user_msg)

        payload: Dict[str, Any] = {
            "model": self.model_name,
            "messages": messages,
            "stream": False,
            "think": thinking_mode.lower() != "off",
            "options": {
                "temperature": temperature,
                "num_ctx": self._num_ctx,
            },
        }
        if response_model is not None:
            payload["format"] = response_model.model_json_schema()
        return payload

    @staticmethod
    def extract_usage(body: Dict[str, Any]) -> Optional[TokenUsage]:
        if "prompt_eval_count" not in body and "eval_count" not in body:
            return None
        prompt_tokens = int(body.get("prompt_eval_count", 0) or 0)
        eval_tokens = int(body.get("eval_count", 0) or 0)
        return TokenUsage(
            input_tokens=prompt_tokens,
            output_tokens=eval_tokens,
            thinking_tokens=0,
            total_tokens=prompt_tokens + eval_tokens,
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
        payload = self.build_payload(prompt, system_prompt, temperature, images, thinking_mode)
        try:
            async with self._semaphore:
                client = self._get_http_client()
                resp = await client.post("/api/chat", json=payload)
                resp.raise_for_status()
                return str(resp.json().get("message", {}).get("content", ""))
        except Exception as exc:
            logger.error(f"Ollama generate error: {exc}. Falling back to MockLLMProvider.")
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
        payload = self.build_payload(prompt, system_prompt, temperature, images, thinking_mode, response_model)
        try:
            async with self._semaphore:
                client = self._get_http_client()
                resp = await client.post("/api/chat", json=payload)
                resp.raise_for_status()
                body = resp.json()
                content = str(body.get("message", {}).get("content", "{}"))
                data = response_model.model_validate_json(content)
                usage = self.extract_usage(body) or self._estimate_usage(prompt, system_prompt, data, images)
                return StructuredResponse(data=data, usage=usage, model_name=self.model_name)
        except Exception as exc:
            logger.error(f"Ollama structured error: {exc}. Falling back to MockLLMProvider.")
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
