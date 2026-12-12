from abc import abstractmethod
from datetime import datetime
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import update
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
    async def fail_unfinished_jobs(
        self,
        error_message: str,
        started_before: Optional[datetime] = None,
        user_id: Optional[str] = None,
    ) -> int:
        """Mark non-terminal jobs (optionally only stale and/or user-scoped) as FAILED."""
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

    async def fail_unfinished_jobs(
        self,
        error_message: str,
        started_before: Optional[datetime] = None,
        user_id: Optional[str] = None,
    ) -> int:
        conditions = [AnalysisJob.status.notin_(("COMPLETED", "FAILED"))]
        if started_before is not None:
            conditions.append(AnalysisJob.started_at < started_before)
        if user_id is not None:
            conditions.append(
                AnalysisJob.paper_id.in_(select(Paper.id).where(Paper.user_id == user_id))
            )
        stmt = (
            update(AnalysisJob)
            .where(*conditions)
            .values(
                status="FAILED",
                current_step="Analysis interrupted",
                error_message=error_message,
                completed_at=datetime.utcnow(),
            )
            .execution_options(synchronize_session=False)
        )
        result = await self._session.execute(stmt)
        await self._session.flush()
        return result.rowcount or 0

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
