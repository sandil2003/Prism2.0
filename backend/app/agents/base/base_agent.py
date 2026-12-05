import time
from abc import ABC
from typing import List, Optional, Type, TypeVar
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.database.models.models import AgentRun
from app.domain.value_objects import ImagePayload
from app.providers.llm.base import BaseLLMProvider
from app.providers.llm.factory import LLMProviderFactory

T = TypeVar("T", bound=BaseModel)


class BaseAgent(ABC):
    """
    Abstract base class for all Prism specialized agents.
    Supports multimodal image attachments, configurable thinking mode, and AgentRun logging.
    """

    def __init__(
        self,
        name: str,
        db: Optional[AsyncSession] = None,
        llm_provider: Optional[BaseLLMProvider] = None,
    ) -> None:
        self._name = name
        self._db = db
        self._llm = llm_provider or LLMProviderFactory.create()

    @property
    def name(self) -> str:
        return self._name

    @property
    def db(self) -> Optional[AsyncSession]:
        return self._db

    @property
    def llm(self) -> BaseLLMProvider:
        return self._llm

    async def run_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        job_id: Optional[str] = None,
        paper_id: Optional[str] = None,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
    ) -> T:
        start_time = time.time()
        status = "COMPLETED"
        error_msg = None
        result = None

        try:
            result = await self._llm.generate_structured(
                prompt=prompt,
                response_model=response_model,
                system_prompt=system_prompt,
                images=images,
                thinking_mode=thinking_mode,
            )
            return result
        except Exception as exc:
            status = "FAILED"
            error_msg = str(exc)
            logger.error(f"Agent [{self._name}] execution failed: {exc}")
            raise
        finally:
            latency = time.time() - start_time
            input_tokens = len(prompt.split()) * 4 // 3
            output_tokens = len(str(result).split()) * 4 // 3 if result else 0

            if self._db:
                try:
                    agent_run = AgentRun(
                        job_id=job_id,
                        paper_id=paper_id,
                        agent_name=self._name,
                        model_name=getattr(self._llm, "model_name", "multimodal-llm"),
                        thinking_mode=thinking_mode,
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                        latency_seconds=latency,
                        status=status,
                        error_log=error_msg,
                    )
                    self._db.add(agent_run)
                    await self._db.flush()
                except Exception as log_err:
                    logger.warning(f"Failed to log AgentRun for {self._name}: {log_err}")
