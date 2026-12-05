from abc import abstractmethod
from typing import List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database.models.models import AnalysisJob, Paper, PaperSection
from app.repositories.base_repository import IRepository, SqlAlchemyBaseRepository


class IPaperRepository(IRepository[Paper]):
    """Interface for Paper entity data access operations."""

    @abstractmethod
    async def list_papers_with_latest_jobs(
        self, user_id: Optional[str] = None
    ) -> List[Tuple[Paper, Optional[AnalysisJob]]]:
        pass

    @abstractmethod
    async def get_paper_with_latest_job(
        self, paper_id: str, user_id: Optional[str] = None
    ) -> Optional[Tuple[Paper, Optional[AnalysisJob]]]:
        pass

    @abstractmethod
    async def get_by_sha256(self, user_id: str, content_sha256: str) -> Optional[Paper]:
        pass

    @abstractmethod
    async def get_user_paper(self, paper_id: str, user_id: str) -> Optional[Paper]:
        pass

    @abstractmethod
    async def get_sections_by_paper_id(self, paper_id: str) -> List[PaperSection]:
        pass


class SqlAlchemyPaperRepository(SqlAlchemyBaseRepository[Paper], IPaperRepository):
    """SQLAlchemy implementation of IPaperRepository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, Paper)

    async def list_papers_with_latest_jobs(
        self, user_id: Optional[str] = None
    ) -> List[Tuple[Paper, Optional[AnalysisJob]]]:
        stmt = select(Paper)
        if user_id is not None:
            stmt = stmt.where(Paper.user_id == user_id)
        stmt = stmt.order_by(Paper.created_at.desc())
        papers = (await self._session.execute(stmt)).scalars().all()

        results: List[Tuple[Paper, Optional[AnalysisJob]]] = []
        for p in papers:
            job_stmt = (
                select(AnalysisJob)
                .where(AnalysisJob.paper_id == p.id)
                .order_by(AnalysisJob.started_at.desc())
            )
            latest_job = (await self._session.execute(job_stmt)).scalars().first()
            results.append((p, latest_job))
        return results

    async def get_paper_with_latest_job(
        self, paper_id: str, user_id: Optional[str] = None
    ) -> Optional[Tuple[Paper, Optional[AnalysisJob]]]:
        stmt = select(Paper).where(Paper.id == paper_id)
        if user_id is not None:
            stmt = stmt.where(Paper.user_id == user_id)
        paper = (await self._session.execute(stmt)).scalar_one_or_none()
        if not paper:
            return None

        job_stmt = (
            select(AnalysisJob)
            .where(AnalysisJob.paper_id == paper.id)
            .order_by(AnalysisJob.started_at.desc())
        )
        latest_job = (await self._session.execute(job_stmt)).scalars().first()
        return (paper, latest_job)

    async def get_by_sha256(self, user_id: str, content_sha256: str) -> Optional[Paper]:
        stmt = select(Paper).where(Paper.user_id == user_id, Paper.content_sha256 == content_sha256)
        return (await self._session.execute(stmt)).scalars().first()

    async def get_user_paper(self, paper_id: str, user_id: str) -> Optional[Paper]:
        stmt = select(Paper).where(Paper.id == paper_id, Paper.user_id == user_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def get_sections_by_paper_id(self, paper_id: str) -> List[PaperSection]:
        stmt = (
            select(PaperSection)
            .where(PaperSection.paper_id == paper_id)
            .order_by(PaperSection.order_index.asc())
        )
        return list((await self._session.execute(stmt)).scalars().all())
