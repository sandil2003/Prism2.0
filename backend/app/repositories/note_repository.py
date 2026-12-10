from abc import abstractmethod
from typing import List, Optional
from sqlalchemy import or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database.models.note_models import NoteTemplate, PaperNote
from app.repositories.base_repository import IRepository, SqlAlchemyBaseRepository


class INoteRepository(IRepository[PaperNote]):
    """Data access contract for NoteTemplates and structured PaperNotes."""

    @abstractmethod
    async def list_templates(self, user_id: str) -> List[NoteTemplate]:
        pass

    @abstractmethod
    async def get_template(self, template_id: str) -> Optional[NoteTemplate]:
        pass

    @abstractmethod
    async def get_default_template(self) -> Optional[NoteTemplate]:
        pass

    @abstractmethod
    async def add_template(self, template: NoteTemplate) -> NoteTemplate:
        pass

    @abstractmethod
    async def delete_template(self, template: NoteTemplate) -> None:
        pass

    @abstractmethod
    async def list_paper_notes(
        self,
        user_id: str,
        paper_id: str,
        project_id: Optional[str] = None,
        section_id: Optional[str] = None,
    ) -> List[PaperNote]:
        pass

    @abstractmethod
    async def get_user_note(self, user_id: str, note_id: str) -> Optional[PaperNote]:
        pass

    @abstractmethod
    async def search_notes(
        self,
        user_id: str,
        query: str,
        project_id: Optional[str] = None,
        paper_id: Optional[str] = None,
    ) -> List[PaperNote]:
        pass


class SqlAlchemyNoteRepository(SqlAlchemyBaseRepository[PaperNote], INoteRepository):
    """SQLAlchemy implementation of INoteRepository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, PaperNote)

    async def list_templates(self, user_id: str) -> List[NoteTemplate]:
        stmt = (
            select(NoteTemplate)
            .where(or_(NoteTemplate.is_system_preset == True, NoteTemplate.user_id == user_id))  # noqa: E712
            .order_by(NoteTemplate.is_system_preset.desc(), NoteTemplate.is_default.desc(), NoteTemplate.name.asc())
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_template(self, template_id: str) -> Optional[NoteTemplate]:
        stmt = select(NoteTemplate).where(NoteTemplate.id == template_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def get_default_template(self) -> Optional[NoteTemplate]:
        stmt = select(NoteTemplate).where(NoteTemplate.is_system_preset == True, NoteTemplate.is_default == True)  # noqa: E712
        return (await self._session.execute(stmt)).scalars().first()

    async def add_template(self, template: NoteTemplate) -> NoteTemplate:
        self._session.add(template)
        await self._session.flush()
        return template

    async def delete_template(self, template: NoteTemplate) -> None:
        await self._session.delete(template)
        await self._session.flush()

    async def list_paper_notes(
        self,
        user_id: str,
        paper_id: str,
        project_id: Optional[str] = None,
        section_id: Optional[str] = None,
    ) -> List[PaperNote]:
        stmt = select(PaperNote).where(PaperNote.user_id == user_id, PaperNote.paper_id == paper_id)
        if project_id is not None:
            # Show global notes (project_id IS NULL) plus notes scoped to the active project
            stmt = stmt.where(or_(PaperNote.project_id == None, PaperNote.project_id == project_id))  # noqa: E711
        if section_id is not None:
            stmt = stmt.where(PaperNote.section_id == section_id)
        stmt = stmt.order_by(PaperNote.updated_at.desc())
        return list((await self._session.execute(stmt)).scalars().all())

    async def get_user_note(self, user_id: str, note_id: str) -> Optional[PaperNote]:
        stmt = select(PaperNote).where(PaperNote.id == note_id, PaperNote.user_id == user_id)
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def search_notes(
        self,
        user_id: str,
        query: str,
        project_id: Optional[str] = None,
        paper_id: Optional[str] = None,
    ) -> List[PaperNote]:
        term = f"%{query.strip()}%"
        stmt = select(PaperNote).where(
            PaperNote.user_id == user_id,
            or_(PaperNote.title.ilike(term), PaperNote.rendered_markdown.ilike(term)),
        )
        if project_id is not None:
            stmt = stmt.where(PaperNote.project_id == project_id)
        if paper_id is not None:
            stmt = stmt.where(PaperNote.paper_id == paper_id)
        stmt = stmt.order_by(PaperNote.updated_at.desc())
        return list((await self._session.execute(stmt)).scalars().all())
