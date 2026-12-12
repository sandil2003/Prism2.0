from abc import abstractmethod
from typing import Sequence
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database.models.models import Citation
from app.repositories.base_repository import IRepository, SqlAlchemyBaseRepository


class ICitationRepository(IRepository[Citation]):
    """Interface for Citation entity data operations."""

    @abstractmethod
    async def get_by_paper_id(self, paper_id: str) -> Sequence[Citation]:
        """Fetch all citations belonging to a specific paper."""
        pass

    @abstractmethod
    async def add_batch(self, citations: Sequence[Citation]) -> Sequence[Citation]:
        """Persist a batch of citations."""
        pass

    @abstractmethod
    async def delete_by_paper_id(self, paper_id: str) -> int:
        """Delete all citations belonging to a specific paper and return deleted count."""
        pass


class SqlAlchemyCitationRepository(SqlAlchemyBaseRepository[Citation], ICitationRepository):
    """SQLAlchemy implementation of ICitationRepository."""

    def __init__(self, session: AsyncSession):
        super().__init__(session, Citation)

    async def get_by_paper_id(self, paper_id: str) -> Sequence[Citation]:
        stmt = select(Citation).where(Citation.paper_id == paper_id)
        res = await self._session.execute(stmt)
        return res.scalars().all()

    async def add_batch(self, citations: Sequence[Citation]) -> Sequence[Citation]:
        self._session.add_all(citations)
        await self._session.flush()
        return citations

    async def delete_by_paper_id(self, paper_id: str) -> int:
        stmt = delete(Citation).where(Citation.paper_id == paper_id)
        res = await self._session.execute(stmt)
        await self._session.flush()
        return int(res.rowcount or 0)
