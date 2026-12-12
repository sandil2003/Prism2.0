from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Generic, List, Optional, Type, TypeVar
from pydantic import BaseModel

from app.domain.value_objects import ImagePayload, TokenUsage

T = TypeVar("T", bound=BaseModel)


class LLMInferenceError(RuntimeError):
    """Raised when strict BYOK inference fails and fallback to mock is disallowed."""


class LLMProviderAuthError(LLMInferenceError):
    """Raised when a required provider API key is missing, invalid, or rejected."""


@dataclass(frozen=True)
class StructuredResponse(Generic[T]):
    """Immutable structured LLM response paired with real provider token accounting."""

    data: T
    usage: TokenUsage
    model_name: str


class BaseLLMProvider(ABC):
    """Abstract multimodal LLM provider supporting optional images, thinking budget, and usage telemetry."""

    model_name: str = "multimodal-llm"

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.2,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> str:
        """Generate plain text output."""
        pass

    @abstractmethod
    async def generate_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> T:
        """Generate structured output validated against a Pydantic model."""
        pass

    async def generate_structured_with_usage(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        temperature: float = 0.1,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> StructuredResponse[T]:
        """Generate structured output along with token usage metadata."""
        data = await self.generate_structured(
            prompt=prompt,
            response_model=response_model,
            system_prompt=system_prompt,
            temperature=temperature,
            images=images,
            thinking_mode=thinking_mode,
        )
        usage = self._estimate_usage(prompt, system_prompt, data, images)
        return StructuredResponse(data=data, usage=usage, model_name=getattr(self, "model_name", "multimodal-llm"))

    @staticmethod
    def _estimate_usage(
        prompt: str,
        system_prompt: Optional[str],
        data: Optional[BaseModel],
        images: Optional[List[ImagePayload]] = None,
    ) -> TokenUsage:
        """Fallback estimator used only when a provider does not expose usage metadata."""
        text_in = f"{system_prompt or ''} {prompt}"
        img_tokens = len(images or []) * 258
        input_tokens = (len(text_in.split()) * 4 // 3) + img_tokens
        output_tokens = len(data.model_dump_json().split()) * 4 // 3 if data is not None else 0
        return TokenUsage(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            thinking_tokens=0,
            is_estimated=True,
        )

    async def aclose(self) -> None:
        """Release pooled network/SDK resources cleanly on application shutdown."""
        return None
