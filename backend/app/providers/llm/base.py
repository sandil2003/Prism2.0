from abc import ABC, abstractmethod
from typing import List, Optional, Type, TypeVar
from pydantic import BaseModel

from app.domain.value_objects import ImagePayload

T = TypeVar("T", bound=BaseModel)


class BaseLLMProvider(ABC):
    """Abstract multimodal LLM provider supporting optional images and thinking budget."""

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
