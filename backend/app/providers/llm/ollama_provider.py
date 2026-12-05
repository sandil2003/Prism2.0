import base64
from typing import Any, Dict, List, Optional, Type, TypeVar
import httpx
from pydantic import BaseModel

from app.core.config import settings
from app.core.logging import logger
from app.domain.value_objects import ImagePayload
from app.providers.llm.base import BaseLLMProvider
from app.providers.llm.mock_provider import MockLLMProvider

T = TypeVar("T", bound=BaseModel)


class OllamaMultimodalProvider(BaseLLMProvider):
    """
    Local Ollama /api/chat provider for memory-efficient multimodal models
    (e.g., qwen3.5:9b, gemma4:e4b, gemma4:12b, gemma4:26b) with thinking toggle.
    """

    def __init__(
        self,
        model: str = settings.LLM_MODEL,
        base_url: str = settings.OLLAMA_BASE_URL,
        num_ctx: int = settings.OLLAMA_NUM_CTX,
    ) -> None:
        self.model_name = model
        self._base_url = base_url.rstrip("/")
        self._num_ctx = num_ctx
        self._fallback = MockLLMProvider()

    def build_payload(
        self,
        prompt: str,
        system_prompt: Optional[str],
        temperature: float,
        images: Optional[List[ImagePayload]],
        thinking_mode: str,
        response_model: Optional[Type[BaseModel]] = None,
    ) -> Dict[str, Any]:
        """Build an Ollama /api/chat payload (exposed cleanly for unit testing)."""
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
            async with httpx.AsyncClient(timeout=180.0) as client:
                resp = await client.post(f"{self._base_url}/api/chat", json=payload)
                resp.raise_for_status()
                return str(resp.json().get("message", {}).get("content", ""))
        except Exception as exc:
            logger.error(f"Ollama generate error: {exc}. Falling back to MockLLMProvider.")
            return await self._fallback.generate(prompt, system_prompt, temperature, images, thinking_mode)

    async def generate_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> T:
        payload = self.build_payload(prompt, system_prompt, temperature, images, thinking_mode, response_model)
        try:
            async with httpx.AsyncClient(timeout=240.0) as client:
                resp = await client.post(f"{self._base_url}/api/chat", json=payload)
                resp.raise_for_status()
                content = str(resp.json().get("message", {}).get("content", "{}"))
                return response_model.model_validate_json(content)
        except Exception as exc:
            logger.error(f"Ollama structured error: {exc}. Falling back to MockLLMProvider.")
            return await self._fallback.generate_structured(
                prompt, response_model, system_prompt, temperature, images, thinking_mode
            )
