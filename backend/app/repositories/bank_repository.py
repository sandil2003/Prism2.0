from abc import abstractmethod
from typing import Dict, List, Optional, Tuple
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database.models.bank_models import BankFolder
from app.database.models.models import Paper
from app.database.models.project_models import ProjectPaper
from app.database.models.note_models import PaperNote
from app.repositories.base_repository import IRepository, SqlAlchemyBaseRepository


class IBankRepository(IRepository[BankFolder]):
    """Data access contract for user-owned Topic -> Year Paper Bank folders."""

    @abstractmethod
    async def get_user_folder(self, user_id: str, folder_id: str) -> Optional[BankFolder]:
        pass

    @abstractmethod
    async def list_user_folders(self, user_id: str) -> List[BankFolder]:
        pass

    @abstractmethod
    async def find_sibling(self, user_id: str, parent_id: Optional[str], normalized_name: str) -> Optional[BankFolder]:
        pass

    @abstractmethod
    async def get_folder_paper_counts(self, user_id: str) -> Tuple[Dict[str, int], int]:
        """Return (map of folder_id -> paper count, unfiled paper count)."""
        pass

    @abstractmethod
    async def list_papers_in_folder(
        self, user_id: str, folder_id: Optional[str], search: Optional[str] = None
    ) -> List[Paper]:
        pass

    @abstractmethod
    async def list_child_year_ids(self, user_id: str, topic_folder_id: str) -> List[str]:
        pass

    @abstractmethod
    async def get_delete_impact(self, user_id: str, folder_ids: List[str]) -> Tuple[int, int, int]:
        """Return (paper_count, project_link_count, note_count) for the given folder IDs."""
        pass

    @abstractmethod
    async def move_papers_to_unfiled(self, user_id: str, folder_ids: List[str]) -> None:
        pass

    @abstractmethod
    async def get_papers_by_folder_ids(self, user_id: str, folder_ids: List[str]) -> List[Paper]:
        pass


class SqlAlchemyBankRepository(SqlAlchemyBaseRepository[BankFolder], IBankRepository):
    """SQLAlchemy implementation of IBankRepository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, BankFolder)

    async def get_user_folder(self, user_id: str, folder_id: str) -> Optional[BankFolder]:
        stmt = select(BankFolder).where(BankFolder.id == folder_id, BankFolder.user_id == user_id)
        res = await self._session.execute(stmt)
        return res.scalar_one_or_none()

    async def list_user_folders(self, user_id: str) -> List[BankFolder]:
        stmt = select(BankFolder).where(BankFolder.user_id == user_id).order_by(BankFolder.name.asc())
        res = await self._session.execute(stmt)
        return list(res.scalars().all())

    async def find_sibling(
        self, user_id: str, parent_id: Optional[str], normalized_name: str
    ) -> Optional[BankFolder]:
        stmt = select(BankFolder).where(
            BankFolder.user_id == user_id,
            BankFolder.parent_id == parent_id,
            BankFolder.normalized_name == normalized_name,
        )
        res = await self._session.execute(stmt)
        return res.scalar_one_or_none()

    async def get_folder_paper_counts(self, user_id: str) -> Tuple[Dict[str, int], int]:
        stmt = (
            select(Paper.folder_id, func.count(Paper.id))
            .where(Paper.user_id == user_id)
            .group_by(Paper.folder_id)
        )
        res = await self._session.execute(stmt)
        counts: Dict[str, int] = {}
        unfiled = 0
        for fid, cnt in res.all():
            if fid is None:
                unfiled = int(cnt)
            else:
                counts[fid] = int(cnt)
        return counts, unfiled

    async def list_papers_in_folder(
        self, user_id: str, folder_id: Optional[str], search: Optional[str] = None
    ) -> List[Paper]:
        stmt = select(Paper).where(Paper.user_id == user_id, Paper.folder_id == folder_id)
        if search:
            term = f"%{search.strip()}%"
            stmt = stmt.where(Paper.title.ilike(term))
        stmt = stmt.order_by(Paper.created_at.desc())
        res = await self._session.execute(stmt)
        return list(res.scalars().all())

    async def list_child_year_ids(self, user_id: str, topic_folder_id: str) -> List[str]:
        stmt = select(BankFolder.id).where(
            BankFolder.user_id == user_id,
            BankFolder.parent_id == topic_folder_id,
        )
        res = await self._session.execute(stmt)
        return [row[0] for row in res.all()]

    async def get_delete_impact(self, user_id: str, folder_ids: List[str]) -> Tuple[int, int, int]:
        if not folder_ids:
            return 0, 0, 0
        paper_ids_stmt = select(Paper.id).where(Paper.user_id == user_id, Paper.folder_id.in_(folder_ids))
        paper_ids = [r[0] for r in (await self._session.execute(paper_ids_stmt)).all()]
        if not paper_ids:
            return 0, 0, 0

        proj_count_stmt = select(func.count(ProjectPaper.id)).where(ProjectPaper.paper_id.in_(paper_ids))
        note_count_stmt = select(func.count(PaperNote.id)).where(PaperNote.paper_id.in_(paper_ids))
        proj_count = int((await self._session.execute(proj_count_stmt)).scalar() or 0)
        note_count = int((await self._session.execute(note_count_stmt)).scalar() or 0)
        return len(paper_ids), proj_count, note_count

    async def move_papers_to_unfiled(self, user_id: str, folder_ids: List[str]) -> None:
        if not folder_ids:
            return
        papers = await self.get_papers_by_folder_ids(user_id, folder_ids)
        for paper in papers:
            paper.folder_id = None
        await self._session.flush()

    async def get_papers_by_folder_ids(self, user_id: str, folder_ids: List[str]) -> List[Paper]:
        if not folder_ids:
            return []
        stmt = select(Paper).where(Paper.user_id == user_id, Paper.folder_id.in_(folder_ids))
        res = await self._session.execute(stmt)
        return list(res.scalars().all())
