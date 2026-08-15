import time
from typing import Type, TypeVar, Optional
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from app.providers.llm.base import BaseLLMProvider
from app.providers.llm.langchain_provider import LangChainLLMProvider
from app.database.models.models import AgentRun
from app.core.logging import logger

T = TypeVar("T", bound=BaseModel)

class BaseAgent:
    """Base class for all Prism specialized agents with observability and database run logging."""

    def __init__(self, name: str, db: Optional[AsyncSession] = None, llm_provider: Optional[BaseLLMProvider] = None):
        self.name = name
        self.db = db
        self.llm = llm_provider or LangChainLLMProvider()

    async def run_structured(
        self,
        prompt: str,
        response_model: Type[T],
        system_prompt: Optional[str] = None,
        job_id: Optional[str] = None,
        paper_id: Optional[str] = None
    ) -> T:
        start_time = time.time()
        status = "COMPLETED"
        error_msg = None
        result = None

        try:
            result = await self.llm.generate_structured(
                prompt=prompt,
                response_model=response_model,
                system_prompt=system_prompt
            )
            return result
        except Exception as e:
            status = "FAILED"
            error_msg = str(e)
            logger.error(f"Agent [{self.name}] execution failed: {e}")
            raise e
        finally:
            latency = time.time() - start_time
            # Rough token estimate
            input_tokens = len(prompt.split()) * 4 // 3
            output_tokens = len(str(result).split()) * 4 // 3 if result else 0

            if self.db:
                try:
                    agent_run = AgentRun(
                        job_id=job_id,
                        paper_id=paper_id,
                        agent_name=self.name,
                        model_name=getattr(self.llm, "model_name", "langchain-model"),
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                        latency_seconds=latency,
                        status=status,
                        error_log=error_msg
                    )
                    self.db.add(agent_run)
                    await self.db.flush()
                except Exception as log_err:
                    logger.warning(f"Failed to log AgentRun: {log_err}")
