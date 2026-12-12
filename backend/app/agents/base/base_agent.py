import time
from abc import ABC
from typing import List, Optional, Type, TypeVar
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import logger
from app.database.models.models import AgentRun
from app.domain.value_objects import AgentRunTelemetry, ImagePayload, ModelTier, TokenUsage
from app.providers.llm.base import BaseLLMProvider
from app.providers.llm.factory import LLMProviderFactory

T = TypeVar("T", bound=BaseModel)


class BaseAgent(ABC):
    """
    Abstract base class for Prism specialized agents.
    Supports model tiering, multimodal image attachments, configurable thinking mode,
    and real provider token usage telemetry.
    """

    def __init__(
        self,
        name: str,
        db: Optional[AsyncSession] = None,
        llm_provider: Optional[BaseLLMProvider] = None,
        tier: ModelTier = ModelTier.PRIMARY,
    ) -> None:
        self._name = name
        self._db = db
        self._tier = tier
        self._llm = llm_provider or LLMProviderFactory.create(tier=tier)
        self._last_telemetry: Optional[AgentRunTelemetry] = None

    @property
    def name(self) -> str:
        return self._name

    @property
    def tier(self) -> ModelTier:
        return self._tier

    @property
    def db(self) -> Optional[AsyncSession]:
        return self._db

    @property
    def llm(self) -> BaseLLMProvider:
        return self._llm

    @property
    def last_telemetry(self) -> Optional[AgentRunTelemetry]:
        return self._last_telemetry

    @staticmethod
    def telemetry_to_orm(telemetry: AgentRunTelemetry) -> AgentRun:
        """Convert an immutable AgentRunTelemetry record into an AgentRun ORM entity."""
        return AgentRun(
            user_id=telemetry.user_id,
            job_id=telemetry.job_id,
            paper_id=telemetry.paper_id,
            agent_name=telemetry.agent_name,
            model_name=telemetry.model_name,
            thinking_mode=telemetry.thinking_mode,
            input_tokens=telemetry.usage.input_tokens,
            output_tokens=telemetry.usage.billable_output_tokens,
            latency_seconds=telemetry.latency_seconds,
            status=telemetry.status,
            error_log=telemetry.error_log,
            retry_count=telemetry.retry_count,
        )

    async def run_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        job_id: Optional[str] = None,
        paper_id: Optional[str] = None,
        user_id: Optional[str] = None,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = "off",
        temperature: float = 0.1,
        retry_count: int = 0,
        persist_run: bool = True,
        telemetry_sink: Optional[List[AgentRunTelemetry]] = None,
    ) -> T:
        start_time = time.perf_counter()
        status = "COMPLETED"
        error_msg: Optional[str] = None
        usage = TokenUsage(is_estimated=True)
        resolved_model = getattr(self._llm, "model_name", "multimodal-llm")

        try:
            structured = await self._llm.generate_structured_with_usage(
                prompt=prompt,
                response_model=response_model,
                system_prompt=system_prompt,
                temperature=temperature,
                images=images,
                thinking_mode=thinking_mode,
            )
            usage = structured.usage
            resolved_model = structured.model_name
            return structured.data
        except Exception as exc:
            status = "FAILED"
            error_msg = str(exc)
            logger.error(f"Agent [{self._name}] execution failed: {exc}")
            raise
        finally:
            latency = time.perf_counter() - start_time
            telemetry = AgentRunTelemetry(
                agent_name=self._name,
                model_name=resolved_model,
                thinking_mode=thinking_mode,
                usage=usage,
                latency_seconds=latency,
                status=status,
                error_log=error_msg,
                retry_count=retry_count,
                job_id=job_id,
                paper_id=paper_id,
                user_id=user_id,
            )
            self._last_telemetry = telemetry
            if telemetry_sink is not None:
                telemetry_sink.append(telemetry)

            if persist_run and self._db is not None:
                try:
                    self._db.add(self.telemetry_to_orm(telemetry))
                    await self._db.flush()
                except Exception as log_err:
                    logger.warning(f"Failed to log AgentRun for {self._name}: {log_err}")