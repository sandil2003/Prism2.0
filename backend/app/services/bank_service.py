import re
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Literal, Optional

from app.database.models.bank_models import BankFolder
from app.database.models.models import Paper
from app.repositories.bank_repository import IBankRepository
from app.schemas.bank_schemas import (
    FolderCreateRequest,
    FolderDeleteImpact,
    FolderRenameRequest,
    FolderResponse,
    FolderTreeResponse,
    TopicFolderTreeItem,
)
from app.schemas.schemas import PaperResponse
from app.services.storage.file_storage_service import IFileStorageService

_YEAR_PATTERN = re.compile(r"^(19|20|21)\d{2}$")


class BankError(Exception):
    """Domain exception for manual Paper Bank folder operations."""

    def __init__(self, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class IBankService(ABC):
    """
    Contract for strictly user-owned Topic -> Year Paper Bank organization.
    Invariant (US-5): zero automated folder creation or AI auto-sorting.
    """

    @abstractmethod
    async def list_folder_tree(self, user_id: str) -> FolderTreeResponse:
        pass

    @abstractmethod
    async def create_folder(self, user_id: str, data: FolderCreateRequest) -> FolderResponse:
        pass

    @abstractmethod
    async def rename_folder(self, user_id: str, folder_id: str, data: FolderRenameRequest) -> FolderResponse:
        pass

    @abstractmethod
    async def delete_folder(
        self,
        user_id: str,
        folder_id: str,
        mode: Literal["check", "move_to_unfiled", "delete_papers"] = "check",
    ) -> FolderDeleteImpact:
        pass

    @abstractmethod
    async def list_folder_papers(
        self, user_id: str, folder_id: str, search: Optional[str] = None
    ) -> List[PaperResponse]:
        pass

    @abstractmethod
    async def list_unfiled_papers(self, user_id: str, search: Optional[str] = None) -> List[PaperResponse]:
        pass


class BankService(IBankService):
    """Concrete implementation of IBankService enforcing manual Topic -> Year rules."""

    def __init__(self, bank_repo: IBankRepository, storage: IFileStorageService) -> None:
        self._bank_repo = bank_repo
        self._storage = storage

    @staticmethod
    def _validate_year_name(name: str) -> None:
        if not _YEAR_PATTERN.match(name) or not (1900 <= int(name) <= 2100):
            raise BankError("Year subfolder name must be a 4-digit year between 1900 and 2100.", 400)

    @staticmethod
    def _paper_to_response(paper: Paper) -> PaperResponse:
        return PaperResponse(
            id=paper.id,
            title=paper.title,
            authors=paper.authors or [],
            abstract=paper.abstract,
            file_size_bytes=paper.file_size_bytes,
            page_count=paper.page_count,
            publication_year=paper.publication_year,
            doi=paper.doi,
            venue=paper.venue,
            folder_id=paper.folder_id,
            source_type=paper.source_type or "UPLOAD",
            ocr_applied=bool(paper.ocr_applied),
            status="COMPLETED",
            progress_percentage=100.0,
            created_at=paper.created_at or datetime.utcnow(),
        )

    async def list_folder_tree(self, user_id: str) -> FolderTreeResponse:
        folders = await self._bank_repo.list_user_folders(user_id)
        counts, unfiled_count = await self._bank_repo.get_folder_paper_counts(user_id)

        topics_map: Dict[str, TopicFolderTreeItem] = {}
        years_by_topic: Dict[str, List[FolderResponse]] = {}

        for f in folders:
            if f.folder_type == "TOPIC":
                topics_map[f.id] = TopicFolderTreeItem(
                    id=f.id,
                    name=f.name,
                    paper_count=counts.get(f.id, 0),
                    years=[],
                    created_at=f.created_at or datetime.utcnow(),
                )
            elif f.folder_type == "YEAR" and f.parent_id:
                yr = FolderResponse(
                    id=f.id,
                    user_id=f.user_id,
                    parent_id=f.parent_id,
                    folder_type="YEAR",
                    name=f.name,
                    paper_count=counts.get(f.id, 0),
                    created_at=f.created_at or datetime.utcnow(),
                )
                years_by_topic.setdefault(f.parent_id, []).append(yr)

        topics: List[TopicFolderTreeItem] = []
        for tid, topic in topics_map.items():
            yrs = sorted(years_by_topic.get(tid, []), key=lambda y: y.name, reverse=True)
            topic.years = yrs
            topic.paper_count += sum(y.paper_count for y in yrs)
            topics.append(topic)

        topics.sort(key=lambda t: t.name.lower())
        return FolderTreeResponse(topics=topics, unfiled_count=unfiled_count)

    async def create_folder(self, user_id: str, data: FolderCreateRequest) -> FolderResponse:
        clean_name = data.name.strip()
        if not clean_name:
            raise BankError("Folder name cannot be empty.", 400)

        if data.folder_type == "TOPIC":
            if data.parent_id is not None:
                raise BankError("Topic folders must be created at root level (parent_id must be null).", 400)
        elif data.folder_type == "YEAR":
            if not data.parent_id:
                raise BankError("Year subfolders must belong to a Topic folder.", 400)
            parent = await self._bank_repo.get_user_folder(user_id, data.parent_id)
            if not parent:
                raise BankError("Parent Topic folder not found.", 404)
            if parent.folder_type != "TOPIC":
                raise BankError("Folder depth cannot exceed 2 levels (Topic -> Year).", 400)
            self._validate_year_name(clean_name)

        normalized = clean_name.lower()
        if await self._bank_repo.find_sibling(user_id, data.parent_id, normalized):
            raise BankError(f"A folder named '{clean_name}' already exists in this location.", 409)

        folder = BankFolder(
            user_id=user_id,
            parent_id=data.parent_id,
            folder_type=data.folder_type,
            name=clean_name,
            normalized_name=normalized,
        )
        await self._bank_repo.add(folder)
        return FolderResponse(
            id=folder.id,
            user_id=folder.user_id,
            parent_id=folder.parent_id,
            folder_type=folder.folder_type,
            name=folder.name,
            paper_count=0,
            created_at=folder.created_at or datetime.utcnow(),
        )

    async def rename_folder(self, user_id: str, folder_id: str, data: FolderRenameRequest) -> FolderResponse:
        folder = await self._bank_repo.get_user_folder(user_id, folder_id)
        if not folder:
            raise BankError("Folder not found.", 404)

        clean_name = data.name.strip()
        if not clean_name:
            raise BankError("Folder name cannot be empty.", 400)
        if folder.folder_type == "YEAR":
            self._validate_year_name(clean_name)

        normalized = clean_name.lower()
        existing = await self._bank_repo.find_sibling(user_id, folder.parent_id, normalized)
        if existing and existing.id != folder.id:
            raise BankError(f"A sibling folder named '{clean_name}' already exists.", 409)

        folder.name = clean_name
        folder.normalized_name = normalized
        await self._bank_repo.update(folder)

        counts, _ = await self._bank_repo.get_folder_paper_counts(user_id)
        return FolderResponse(
            id=folder.id,
            user_id=folder.user_id,
            parent_id=folder.parent_id,
            folder_type=folder.folder_type,
            name=folder.name,
            paper_count=counts.get(folder.id, 0),
            created_at=folder.created_at or datetime.utcnow(),
        )

    async def delete_folder(
        self,
        user_id: str,
        folder_id: str,
        mode: Literal["check", "move_to_unfiled", "delete_papers"] = "check",
    ) -> FolderDeleteImpact:
        folder = await self._bank_repo.get_user_folder(user_id, folder_id)
        if not folder:
            raise BankError("Folder not found.", 404)

        target_ids = [folder.id]
        if folder.folder_type == "TOPIC":
            target_ids.extend(await self._bank_repo.list_child_year_ids(user_id, folder.id))

        paper_cnt, proj_cnt, note_cnt = await self._bank_repo.get_delete_impact(user_id, target_ids)
        if mode == "check" and paper_cnt > 0:
            return FolderDeleteImpact(
                folder_id=folder.id,
                deleted=False,
                papers_affected=paper_cnt,
                project_links_affected=proj_cnt,
                notes_affected=note_cnt,
                message="Folder contains papers. Confirm with mode=move_to_unfiled or mode=delete_papers.",
            )

        if mode == "move_to_unfiled" and paper_cnt > 0:
            await self._bank_repo.move_papers_to_unfiled(user_id, target_ids)
        elif mode == "delete_papers" and paper_cnt > 0:
            papers = await self._bank_repo.get_papers_by_folder_ids(user_id, target_ids)
            for p in papers:
                if p.file_path:
                    await self._storage.delete_file(p.file_path)
                await self._bank_repo.session.delete(p)
            await self._bank_repo.session.flush()

        await self._bank_repo.delete(folder.id)
        return FolderDeleteImpact(
            folder_id=folder.id,
            deleted=True,
            papers_affected=paper_cnt,
            project_links_affected=proj_cnt,
            notes_affected=note_cnt,
            message="Folder deleted successfully.",
        )

    async def list_folder_papers(
        self, user_id: str, folder_id: str, search: Optional[str] = None
    ) -> List[PaperResponse]:
        folder = await self._bank_repo.get_user_folder(user_id, folder_id)
        if not folder:
            raise BankError("Folder not found.", 404)
        papers = await self._bank_repo.list_papers_in_folder(user_id, folder.id, search=search)
        return [self._paper_to_response(p) for p in papers]

    async def list_unfiled_papers(self, user_id: str, search: Optional[str] = None) -> List[PaperResponse]:
        papers = await self._bank_repo.list_papers_in_folder(user_id, None, search=search)
        return [self._paper_to_response(p) for p in papers]
