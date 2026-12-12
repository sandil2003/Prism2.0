from abc import abstractmethod
from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database.models.models import AnalysisJob, Paper
from app.repositories.base_repository import IRepository, SqlAlchemyBaseRepository


class IJobRepository(IRepository[AnalysisJob]):
    """Interface for AnalysisJob entity data operations."""

    @abstractmethod
    async def get_latest_for_paper(self, paper_id: str) -> Optional[AnalysisJob]:
        pass

    @abstractmethod
    async def get_user_job(self, job_id: str, user_id: str) -> Optional[AnalysisJob]:
        pass

    @abstractmethod
    async def get_active_for_user(self, user_id: str) -> Optional[AnalysisJob]:
        pass

    @abstractmethod
    async def update_progress(
        self,
        job_id: str,
        status: str,
        step: str,
        progress: float,
        error_message: Optional[str] = None,
    ) -> Optional[AnalysisJob]:
        pass


class SqlAlchemyJobRepository(SqlAlchemyBaseRepository[AnalysisJob], IJobRepository):
    """SQLAlchemy implementation of IJobRepository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, AnalysisJob)

    async def get_latest_for_paper(self, paper_id: str) -> Optional[AnalysisJob]:
        stmt = (
            select(AnalysisJob)
            .where(AnalysisJob.paper_id == paper_id)
            .order_by(AnalysisJob.started_at.desc())
        )
        return (await self._session.execute(stmt)).scalars().first()

    async def get_user_job(self, job_id: str, user_id: str) -> Optional[AnalysisJob]:
        stmt = (
            select(AnalysisJob)
            .join(Paper, AnalysisJob.paper_id == Paper.id)
            .where(AnalysisJob.id == job_id, Paper.user_id == user_id)
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def get_active_for_user(self, user_id: str) -> Optional[AnalysisJob]:
        stmt = (
            select(AnalysisJob)
            .join(Paper, AnalysisJob.paper_id == Paper.id)
            .where(
                Paper.user_id == user_id,
                AnalysisJob.status.notin_(("COMPLETED", "FAILED")),
            )
            .order_by(AnalysisJob.started_at.desc())
        )
        return (await self._session.execute(stmt)).scalars().first()

    async def update_progress(
        self,
        job_id: str,
        status: str,
        step: str,
        progress: float,
        error_message: Optional[str] = None,
    ) -> Optional[AnalysisJob]:
        job = await self.get_by_id(job_id)
        if not job:
            return None
        job.status = status
        job.current_step = step
        job.progress_percentage = progress
        if error_message is not None:
            job.error_message = error_message
        if status in ("COMPLETED", "FAILED"):
            job.completed_at = datetime.utcnow()
        await self._session.flush()
        return job
