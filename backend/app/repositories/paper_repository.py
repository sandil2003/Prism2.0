from abc import abstractmethod
from typing import List, Optional, Tuple
from sqlalchemy import delete as sa_delete, or_, update as sa_update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database.models.models import (
    AgentRun,
    AnalysisJob,
    AnalysisResult,
    Citation,
    Equation,
    Figure,
    Paper,
    PaperChunk,
    PaperSection,
    RelatedPaper,
    Visualization,
)
from app.database.models.note_models import PaperNote
from app.database.models.project_models import ProjectPaper, ProjectPaperTag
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

    async def delete(self, entity_id: str) -> bool:
        """Delete a paper safely in bottom-up FK dependency order while locking the paper row."""
        stmt = select(Paper).where(Paper.id == entity_id).with_for_update()
        paper = (await self._session.execute(stmt)).scalar_one_or_none()
        if not paper:
            return False

        job_ids_subq = select(AnalysisJob.id).where(AnalysisJob.paper_id == entity_id)
        pp_ids_subq = select(ProjectPaper.id).where(ProjectPaper.paper_id == entity_id)

        if paper.user_id is not None:
            await self._session.execute(
                sa_update(AgentRun)
                .where(
                    or_(AgentRun.paper_id == entity_id, AgentRun.job_id.in_(job_ids_subq)),
                    AgentRun.user_id.is_(None),
                )
                .values(user_id=paper.user_id)
            )
        await self._session.execute(
            sa_update(AgentRun)
            .where(or_(AgentRun.paper_id == entity_id, AgentRun.job_id.in_(job_ids_subq)))
            .values(paper_id=None, job_id=None)
        )
        await self._session.execute(sa_delete(Visualization).where(Visualization.paper_id == entity_id))
        await self._session.execute(sa_delete(RelatedPaper).where(RelatedPaper.paper_id == entity_id))
        await self._session.execute(sa_delete(PaperChunk).where(PaperChunk.paper_id == entity_id))
        await self._session.execute(sa_delete(Equation).where(Equation.paper_id == entity_id))
        await self._session.execute(sa_delete(Figure).where(Figure.paper_id == entity_id))
        await self._session.execute(sa_delete(Citation).where(Citation.paper_id == entity_id))
        await self._session.execute(sa_delete(PaperNote).where(PaperNote.paper_id == entity_id))
        await self._session.execute(
            sa_delete(ProjectPaperTag).where(ProjectPaperTag.project_paper_id.in_(pp_ids_subq))
        )
        await self._session.execute(sa_delete(ProjectPaper).where(ProjectPaper.paper_id == entity_id))
        await self._session.execute(sa_delete(AnalysisResult).where(AnalysisResult.paper_id == entity_id))
        await self._session.execute(sa_delete(AnalysisJob).where(AnalysisJob.paper_id == entity_id))
        await self._session.execute(
            sa_update(PaperSection).where(PaperSection.paper_id == entity_id).values(parent_section_id=None)
        )
        await self._session.execute(sa_delete(PaperSection).where(PaperSection.paper_id == entity_id))

        self._session.expunge(paper)
        await self._session.execute(sa_delete(Paper).where(Paper.id == entity_id))
        await self._session.flush()
        return True
