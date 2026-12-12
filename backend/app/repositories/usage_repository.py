from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Tuple
from sqlalchemy import or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database.models.models import AgentRun, Paper


class IUsageRepository(ABC):
    """Abstract repository interface for tenant-scoped AgentRun telemetry queries."""

    @abstractmethod
    async def user_owns_paper(self, user_id: str, paper_id: str) -> bool:
        """Return True if the paper exists and belongs to user_id."""
        pass

    @abstractmethod
    async def list_user_runs(
        self,
        user_id: str,
        since_utc: Optional[datetime] = None,
        paper_id: Optional[str] = None,
    ) -> List[Tuple[AgentRun, Optional[str]]]:
        """Return (AgentRun, paper_title) pairs for user_id ordered newest-first."""
        pass

    @abstractmethod
    async def list_recent_runs_for_rpm(
        self,
        user_id: str,
        since_utc: datetime,
        paper_id: Optional[str] = None,
    ) -> List[AgentRun]:
        """Return recent AgentRun rows since since_utc for live RPM computation."""
        pass


class SqlAlchemyUsageRepository(IUsageRepository):
    """SQLAlchemy implementation of IUsageRepository enforcing strict user_id scoping."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def user_owns_paper(self, user_id: str, paper_id: str) -> bool:
        stmt = select(Paper.id).where(Paper.id == paper_id, Paper.user_id == user_id)
        return (await self._session.execute(stmt)).scalar_one_or_none() is not None

    @staticmethod
    def _tenant_filter(user_id: str):
        return or_(AgentRun.user_id == user_id, Paper.user_id == user_id)

    async def list_user_runs(
        self,
        user_id: str,
        since_utc: Optional[datetime] = None,
        paper_id: Optional[str] = None,
    ) -> List[Tuple[AgentRun, Optional[str]]]:
        stmt = (
            select(AgentRun, Paper.title)
            .outerjoin(Paper, AgentRun.paper_id == Paper.id)
            .where(self._tenant_filter(user_id))
        )
        if since_utc is not None:
            stmt = stmt.where(AgentRun.created_at >= since_utc)
        if paper_id is not None:
            stmt = stmt.where(AgentRun.paper_id == paper_id)
        stmt = stmt.order_by(AgentRun.created_at.desc())
        rows = (await self._session.execute(stmt)).all()
        return [(run, title) for run, title in rows]

    async def list_recent_runs_for_rpm(
        self,
        user_id: str,
        since_utc: datetime,
        paper_id: Optional[str] = None,
    ) -> List[AgentRun]:
        stmt = (
            select(AgentRun)
            .outerjoin(Paper, AgentRun.paper_id == Paper.id)
            .where(self._tenant_filter(user_id), AgentRun.created_at >= since_utc)
        )
        if paper_id is not None:
            stmt = stmt.where(AgentRun.paper_id == paper_id)
        stmt = stmt.order_by(AgentRun.created_at.desc())
        return list((await self._session.execute(stmt)).scalars().all())
