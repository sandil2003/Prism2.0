from abc import abstractmethod
from typing import Optional, Sequence
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database.models.models import AnalysisResult, Figure, Visualization
from app.repositories.base_repository import IRepository, SqlAlchemyBaseRepository


class IAnalysisResultRepository(IRepository[AnalysisResult]):
    """Interface for AnalysisResult, Figure, and Visualization data access."""

    @abstractmethod
    async def get_by_paper_id(self, paper_id: str) -> Optional[AnalysisResult]:
        pass

    @abstractmethod
    async def get_by_paper_and_profile(self, paper_id: str, profile_hash: str) -> Optional[AnalysisResult]:
        pass

    @abstractmethod
    async def get_visualizations_by_paper_id(self, paper_id: str) -> Sequence[Visualization]:
        pass

    @abstractmethod
    async def get_figures_by_paper_id(self, paper_id: str) -> Sequence[Figure]:
        pass

    @abstractmethod
    async def add_visualization(self, visualization: Visualization) -> Visualization:
        pass


class SqlAlchemyAnalysisResultRepository(SqlAlchemyBaseRepository[AnalysisResult], IAnalysisResultRepository):
    """SQLAlchemy implementation of IAnalysisResultRepository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, AnalysisResult)

    async def get_by_paper_id(self, paper_id: str) -> Optional[AnalysisResult]:
        stmt = (
            select(AnalysisResult)
            .where(AnalysisResult.paper_id == paper_id)
            .order_by(AnalysisResult.created_at.desc())
        )
        return (await self._session.execute(stmt)).scalars().first()

    async def get_by_paper_and_profile(self, paper_id: str, profile_hash: str) -> Optional[AnalysisResult]:
        stmt = (
            select(AnalysisResult)
            .where(AnalysisResult.paper_id == paper_id, AnalysisResult.profile_hash == profile_hash)
            .order_by(AnalysisResult.created_at.desc())
        )
        return (await self._session.execute(stmt)).scalars().first()

    async def get_visualizations_by_paper_id(self, paper_id: str) -> Sequence[Visualization]:
        stmt = select(Visualization).where(Visualization.paper_id == paper_id)
        return (await self._session.execute(stmt)).scalars().all()

    async def get_figures_by_paper_id(self, paper_id: str) -> Sequence[Figure]:
        stmt = select(Figure).where(Figure.paper_id == paper_id).order_by(Figure.page_number.asc())
        return (await self._session.execute(stmt)).scalars().all()

    async def add_visualization(self, visualization: Visualization) -> Visualization:
        self._session.add(visualization)
        await self._session.flush()
        return visualization
