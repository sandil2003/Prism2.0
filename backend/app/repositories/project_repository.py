from abc import abstractmethod
from typing import Dict, List, Optional
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.database.models.models import Paper
from app.database.models.project_models import (
    ProjectCollection,
    ProjectPaper,
    ProjectPaperTag,
    ResearchProject,
    Tag,
)
from app.repositories.base_repository import IRepository, SqlAlchemyBaseRepository


class IProjectRepository(IRepository[ResearchProject]):
    """Data access contract for Zotero-style ResearchProjects, collections, links, and tags."""

    @abstractmethod
    async def list_user_projects(self, user_id: str, include_archived: bool = False) -> List[ResearchProject]:
        pass

    @abstractmethod
    async def get_user_project(self, user_id: str, project_id: str) -> Optional[ResearchProject]:
        pass

    @abstractmethod
    async def count_project_papers(self, user_id: str) -> Dict[str, int]:
        pass

    @abstractmethod
    async def list_collections(self, project_id: str) -> List[ProjectCollection]:
        pass

    @abstractmethod
    async def get_collection(self, project_id: str, collection_id: str) -> Optional[ProjectCollection]:
        pass

    @abstractmethod
    async def add_collection(self, col: ProjectCollection) -> ProjectCollection:
        pass

    @abstractmethod
    async def delete_collection(self, col: ProjectCollection) -> None:
        pass

    @abstractmethod
    async def list_project_papers(
        self,
        project_id: str,
        collection_id: Optional[str] = None,
        tag_id: Optional[str] = None,
        reading_status: Optional[str] = None,
        priority: Optional[str] = None,
    ) -> List[ProjectPaper]:
        pass

    @abstractmethod
    async def get_project_paper(self, project_id: str, paper_id: str) -> Optional[ProjectPaper]:
        pass

    @abstractmethod
    async def add_project_paper(self, link: ProjectPaper) -> ProjectPaper:
        pass

    @abstractmethod
    async def delete_project_paper(self, link: ProjectPaper) -> None:
        pass

    @abstractmethod
    async def replace_project_paper_tags(self, project_paper_id: str, tag_ids: List[str]) -> None:
        pass

    @abstractmethod
    async def list_user_tags(self, user_id: str) -> List[Tag]:
        pass

    @abstractmethod
    async def get_user_tag(self, user_id: str, tag_id: str) -> Optional[Tag]:
        pass

    @abstractmethod
    async def find_user_tag_by_name(self, user_id: str, normalized_name: str) -> Optional[Tag]:
        pass

    @abstractmethod
    async def add_tag(self, tag: Tag) -> Tag:
        pass

    @abstractmethod
    async def delete_tag(self, tag: Tag) -> None:
        pass


class SqlAlchemyProjectRepository(SqlAlchemyBaseRepository[ResearchProject], IProjectRepository):
    """SQLAlchemy implementation of IProjectRepository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, ResearchProject)

    async def list_user_projects(self, user_id: str, include_archived: bool = False) -> List[ResearchProject]:
        stmt = select(ResearchProject).where(ResearchProject.user_id == user_id)
        if not include_archived:
            stmt = stmt.where(ResearchProject.is_archived == False)  # noqa: E712
        stmt = stmt.order_by(ResearchProject.updated_at.desc())
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_user_project(self, user_id: str, project_id: str) -> Optional[ResearchProject]:
        stmt = select(ResearchProject).where(
            ResearchProject.id == project_id,
            ResearchProject.user_id == user_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def count_project_papers(self, user_id: str) -> Dict[str, int]:
        stmt = (
            select(ProjectPaper.project_id, func.count(ProjectPaper.id))
            .join(ResearchProject, ProjectPaper.project_id == ResearchProject.id)
            .where(ResearchProject.user_id == user_id)
            .group_by(ProjectPaper.project_id)
        )
        return {pid: int(cnt) for pid, cnt in (await self._session.execute(stmt)).all()}

    async def list_collections(self, project_id: str) -> List[ProjectCollection]:
        stmt = (
            select(ProjectCollection)
            .where(ProjectCollection.project_id == project_id)
            .order_by(ProjectCollection.sort_order.asc(), ProjectCollection.name.asc())
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_collection(self, project_id: str, collection_id: str) -> Optional[ProjectCollection]:
        stmt = select(ProjectCollection).where(
            ProjectCollection.id == collection_id,
            ProjectCollection.project_id == project_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def add_collection(self, col: ProjectCollection) -> ProjectCollection:
        self._session.add(col)
        await self._session.flush()
        return col

    async def delete_collection(self, col: ProjectCollection) -> None:
        # Promote linked papers to parent collection (or project root) before deleting sub-collection
        stmt = select(ProjectPaper).where(ProjectPaper.collection_id == col.id)
        for link in (await self._session.execute(stmt)).scalars().all():
            link.collection_id = col.parent_collection_id
        await self._session.delete(col)
        await self._session.flush()

    async def list_project_papers(
        self,
        project_id: str,
        collection_id: Optional[str] = None,
        tag_id: Optional[str] = None,
        reading_status: Optional[str] = None,
        priority: Optional[str] = None,
    ) -> List[ProjectPaper]:
        stmt = (
            select(ProjectPaper)
            .options(
                selectinload(ProjectPaper.paper),
                selectinload(ProjectPaper.tag_links).selectinload(ProjectPaperTag.tag),
            )
            .where(ProjectPaper.project_id == project_id)
        )
        if collection_id is not None:
            stmt = stmt.where(ProjectPaper.collection_id == collection_id)
        if reading_status is not None:
            stmt = stmt.where(ProjectPaper.reading_status == reading_status)
        if priority is not None:
            stmt = stmt.where(ProjectPaper.priority == priority)
        if tag_id is not None:
            stmt = stmt.join(ProjectPaperTag).where(ProjectPaperTag.tag_id == tag_id)

        stmt = stmt.order_by(ProjectPaper.added_at.desc())
        return list((await self._session.execute(stmt)).scalars().unique().all())

    async def get_project_paper(self, project_id: str, paper_id: str) -> Optional[ProjectPaper]:
        stmt = (
            select(ProjectPaper)
            .options(
                selectinload(ProjectPaper.paper),
                selectinload(ProjectPaper.tag_links).selectinload(ProjectPaperTag.tag),
            )
            .where(ProjectPaper.project_id == project_id, ProjectPaper.paper_id == paper_id)
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def add_project_paper(self, link: ProjectPaper) -> ProjectPaper:
        self._session.add(link)
        await self._session.flush()
        return link

    async def delete_project_paper(self, link: ProjectPaper) -> None:
        await self._session.delete(link)
        await self._session.flush()

    async def replace_project_paper_tags(self, project_paper_id: str, tag_ids: List[str]) -> None:
        existing_stmt = select(ProjectPaperTag).where(ProjectPaperTag.project_paper_id == project_paper_id)
        for item in (await self._session.execute(existing_stmt)).scalars().all():
            await self._session.delete(item)
        await self._session.flush()
        for tid in dict.fromkeys(tag_ids):
            self._session.add(ProjectPaperTag(project_paper_id=project_paper_id, tag_id=tid))
        await self._session.flush()

    async def list_user_tags(self, user_id: str) -> List[Tag]:
        stmt = select(Tag).where(Tag.user_id == user_id).order_by(Tag.name.asc())
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_user_tag(self, user_id: str, tag_id: str) -> Optional[Tag]:
        stmt = select(Tag).where(Tag.id == tag_id, Tag.user_id == user_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def find_user_tag_by_name(self, user_id: str, normalized_name: str) -> Optional[Tag]:
        stmt = select(Tag).where(Tag.user_id == user_id, Tag.normalized_name == normalized_name)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def add_tag(self, tag: Tag) -> Tag:
        self._session.add(tag)
        await self._session.flush()
        return tag

    async def delete_tag(self, tag: Tag) -> None:
        await self._session.delete(tag)
        await self._session.flush()
