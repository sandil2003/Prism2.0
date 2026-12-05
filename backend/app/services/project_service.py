from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional, Tuple

from app.database.models.project_models import ProjectCollection, ProjectPaper, ResearchProject, Tag
from app.repositories.paper_repository import IPaperRepository
from app.repositories.project_repository import IProjectRepository
from app.schemas.project_schemas import (
    CollectionCreateRequest,
    CollectionResponse,
    CollectionUpdateRequest,
    ProjectCreateRequest,
    ProjectPaperLinkRequest,
    ProjectPaperResponse,
    ProjectPaperUpdateRequest,
    ProjectResponse,
    ProjectUpdateRequest,
    TagCreateRequest,
    TagResponse,
    TagUpdateRequest,
)
from app.services.citation_exporter import CitationExporter


class ProjectError(Exception):
    """Domain exception for Research Project operations."""

    def __init__(self, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class IProjectService(ABC):
    """Contract for Zotero-style reference-based Research Projects, collections, tags, and export."""

    @abstractmethod
    async def list_projects(self, user_id: str, include_archived: bool = False) -> List[ProjectResponse]:
        pass

    @abstractmethod
    async def create_project(self, user_id: str, data: ProjectCreateRequest) -> ProjectResponse:
        pass

    @abstractmethod
    async def get_project(self, user_id: str, project_id: str) -> ProjectResponse:
        pass

    @abstractmethod
    async def update_project(self, user_id: str, project_id: str, data: ProjectUpdateRequest) -> ProjectResponse:
        pass

    @abstractmethod
    async def delete_project(self, user_id: str, project_id: str) -> bool:
        pass

    @abstractmethod
    async def list_collections(self, user_id: str, project_id: str) -> List[CollectionResponse]:
        pass

    @abstractmethod
    async def create_collection(
        self, user_id: str, project_id: str, data: CollectionCreateRequest
    ) -> CollectionResponse:
        pass

    @abstractmethod
    async def update_collection(
        self, user_id: str, project_id: str, collection_id: str, data: CollectionUpdateRequest
    ) -> CollectionResponse:
        pass

    @abstractmethod
    async def delete_collection(self, user_id: str, project_id: str, collection_id: str) -> bool:
        pass

    @abstractmethod
    async def list_project_papers(
        self,
        user_id: str,
        project_id: str,
        collection_id: Optional[str] = None,
        tag_id: Optional[str] = None,
        reading_status: Optional[str] = None,
        priority: Optional[str] = None,
    ) -> List[ProjectPaperResponse]:
        pass

    @abstractmethod
    async def link_paper(
        self, user_id: str, project_id: str, data: ProjectPaperLinkRequest
    ) -> ProjectPaperResponse:
        pass

    @abstractmethod
    async def update_project_paper(
        self, user_id: str, project_id: str, paper_id: str, data: ProjectPaperUpdateRequest
    ) -> ProjectPaperResponse:
        pass

    @abstractmethod
    async def unlink_paper(self, user_id: str, project_id: str, paper_id: str) -> bool:
        pass

    @abstractmethod
    async def export_citations(
        self,
        user_id: str,
        project_id: str,
        fmt: str = "bibtex",
        collection_id: Optional[str] = None,
        paper_ids: Optional[List[str]] = None,
    ) -> Tuple[bytes, str, str]:
        pass

    @abstractmethod
    async def list_tags(self, user_id: str) -> List[TagResponse]:
        pass

    @abstractmethod
    async def create_tag(self, user_id: str, data: TagCreateRequest) -> TagResponse:
        pass

    @abstractmethod
    async def update_tag(self, user_id: str, tag_id: str, data: TagUpdateRequest) -> TagResponse:
        pass

    @abstractmethod
    async def delete_tag(self, user_id: str, tag_id: str) -> bool:
        pass


class ProjectService(IProjectService):
    """Concrete implementation of IProjectService."""

    def __init__(self, project_repo: IProjectRepository, paper_repo: IPaperRepository) -> None:
        self._project_repo = project_repo
        self._paper_repo = paper_repo

    @staticmethod
    def _to_project_response(project: ResearchProject, count: int) -> ProjectResponse:
        return ProjectResponse(
            id=project.id,
            user_id=project.user_id,
            title=project.title,
            description=project.description,
            research_question=project.research_question,
            is_archived=bool(project.is_archived),
            paper_count=count,
            created_at=project.created_at or datetime.utcnow(),
            updated_at=project.updated_at or datetime.utcnow(),
        )

    @staticmethod
    def _to_link_response(link: ProjectPaper) -> ProjectPaperResponse:
        paper = link.paper
        tags = [
            TagResponse(id=tl.tag.id, name=tl.tag.name, color=tl.tag.color)
            for tl in (link.tag_links or [])
            if tl.tag is not None
        ]
        return ProjectPaperResponse(
            id=link.id,
            project_id=link.project_id,
            paper_id=link.paper_id,
            collection_id=link.collection_id,
            reading_status=link.reading_status,
            priority=link.priority,
            paper_title=paper.title if paper else "",
            paper_authors=(paper.authors or []) if paper else [],
            publication_year=paper.publication_year if paper else None,
            venue=paper.venue if paper else None,
            doi=paper.doi if paper else None,
            tags=tags,
            added_at=link.added_at or datetime.utcnow(),
        )

    async def _require_project(self, user_id: str, project_id: str) -> ResearchProject:
        project = await self._project_repo.get_user_project(user_id, project_id)
        if not project:
            raise ProjectError("Research project not found.", 404)
        return project

    async def list_projects(self, user_id: str, include_archived: bool = False) -> List[ProjectResponse]:
        projects = await self._project_repo.list_user_projects(user_id, include_archived=include_archived)
        counts = await self._project_repo.count_project_papers(user_id)
        return [self._to_project_response(p, counts.get(p.id, 0)) for p in projects]

    async def create_project(self, user_id: str, data: ProjectCreateRequest) -> ProjectResponse:
        project = ResearchProject(
            user_id=user_id,
            title=data.title.strip(),
            description=data.description,
            research_question=data.research_question,
        )
        await self._project_repo.add(project)
        return self._to_project_response(project, 0)

    async def get_project(self, user_id: str, project_id: str) -> ProjectResponse:
        project = await self._require_project(user_id, project_id)
        counts = await self._project_repo.count_project_papers(user_id)
        return self._to_project_response(project, counts.get(project.id, 0))

    async def update_project(self, user_id: str, project_id: str, data: ProjectUpdateRequest) -> ProjectResponse:
        project = await self._require_project(user_id, project_id)
        if data.title is not None:
            project.title = data.title.strip()
        if data.description is not None:
            project.description = data.description
        if data.research_question is not None:
            project.research_question = data.research_question
        if data.is_archived is not None:
            project.is_archived = data.is_archived
        project.updated_at = datetime.utcnow()
        await self._project_repo.update(project)
        counts = await self._project_repo.count_project_papers(user_id)
        return self._to_project_response(project, counts.get(project.id, 0))

    async def delete_project(self, user_id: str, project_id: str) -> bool:
        project = await self._require_project(user_id, project_id)
        return await self._project_repo.delete(project.id)

    async def list_collections(self, user_id: str, project_id: str) -> List[CollectionResponse]:
        await self._require_project(user_id, project_id)
        cols = await self._project_repo.list_collections(project_id)
        return [
            CollectionResponse(
                id=c.id,
                project_id=c.project_id,
                parent_collection_id=c.parent_collection_id,
                name=c.name,
                sort_order=c.sort_order or 0,
            )
            for c in cols
        ]

    async def create_collection(
        self, user_id: str, project_id: str, data: CollectionCreateRequest
    ) -> CollectionResponse:
        await self._require_project(user_id, project_id)
        if data.parent_collection_id:
            parent = await self._project_repo.get_collection(project_id, data.parent_collection_id)
            if not parent:
                raise ProjectError("Parent collection not found in this project.", 404)
        col = ProjectCollection(
            project_id=project_id,
            parent_collection_id=data.parent_collection_id,
            name=data.name.strip(),
            sort_order=data.sort_order,
        )
        await self._project_repo.add_collection(col)
        return CollectionResponse(
            id=col.id,
            project_id=col.project_id,
            parent_collection_id=col.parent_collection_id,
            name=col.name,
            sort_order=col.sort_order or 0,
        )

    async def update_collection(
        self, user_id: str, project_id: str, collection_id: str, data: CollectionUpdateRequest
    ) -> CollectionResponse:
        await self._require_project(user_id, project_id)
        col = await self._project_repo.get_collection(project_id, collection_id)
        if not col:
            raise ProjectError("Collection not found.", 404)
        if data.name is not None:
            col.name = data.name.strip()
        if data.parent_collection_id is not None:
            if data.parent_collection_id == col.id:
                raise ProjectError("Collection cannot be its own parent.", 400)
            col.parent_collection_id = data.parent_collection_id
        if data.sort_order is not None:
            col.sort_order = data.sort_order
        await self._project_repo.session.flush()
        return CollectionResponse(
            id=col.id,
            project_id=col.project_id,
            parent_collection_id=col.parent_collection_id,
            name=col.name,
            sort_order=col.sort_order or 0,
        )

    async def delete_collection(self, user_id: str, project_id: str, collection_id: str) -> bool:
        await self._require_project(user_id, project_id)
        col = await self._project_repo.get_collection(project_id, collection_id)
        if not col:
            raise ProjectError("Collection not found.", 404)
        await self._project_repo.delete_collection(col)
        return True

    async def list_project_papers(
        self,
        user_id: str,
        project_id: str,
        collection_id: Optional[str] = None,
        tag_id: Optional[str] = None,
        reading_status: Optional[str] = None,
        priority: Optional[str] = None,
    ) -> List[ProjectPaperResponse]:
        await self._require_project(user_id, project_id)
        links = await self._project_repo.list_project_papers(
            project_id,
            collection_id=collection_id,
            tag_id=tag_id,
            reading_status=reading_status,
            priority=priority,
        )
        return [self._to_link_response(lnk) for lnk in links]

    async def _validate_user_tags(self, user_id: str, tag_ids: List[str]) -> None:
        for tid in tag_ids:
            if not await self._project_repo.get_user_tag(user_id, tid):
                raise ProjectError(f"Tag '{tid}' not found.", 404)

    async def link_paper(
        self, user_id: str, project_id: str, data: ProjectPaperLinkRequest
    ) -> ProjectPaperResponse:
        await self._require_project(user_id, project_id)
        paper = await self._paper_repo.get_user_paper(data.paper_id, user_id)
        if not paper:
            raise ProjectError("Paper not found in your Paper Bank.", 404)

        if data.collection_id:
            if not await self._project_repo.get_collection(project_id, data.collection_id):
                raise ProjectError("Collection not found in this project.", 404)

        if await self._project_repo.get_project_paper(project_id, data.paper_id):
            raise ProjectError("Paper is already linked to this project.", 409)

        await self._validate_user_tags(user_id, data.tag_ids)

        link = ProjectPaper(
            project_id=project_id,
            paper_id=data.paper_id,
            collection_id=data.collection_id,
            reading_status=data.reading_status,
            priority=data.priority,
        )
        await self._project_repo.add_project_paper(link)
        if data.tag_ids:
            await self._project_repo.replace_project_paper_tags(link.id, data.tag_ids)

        loaded = await self._project_repo.get_project_paper(project_id, data.paper_id)
        return self._to_link_response(loaded)  # type: ignore

    async def update_project_paper(
        self, user_id: str, project_id: str, paper_id: str, data: ProjectPaperUpdateRequest
    ) -> ProjectPaperResponse:
        await self._require_project(user_id, project_id)
        link = await self._project_repo.get_project_paper(project_id, paper_id)
        if not link:
            raise ProjectError("Paper is not linked to this project.", 404)

        if data.clear_collection:
            link.collection_id = None
        elif data.collection_id is not None:
            if not await self._project_repo.get_collection(project_id, data.collection_id):
                raise ProjectError("Collection not found in this project.", 404)
            link.collection_id = data.collection_id

        if data.reading_status is not None:
            link.reading_status = data.reading_status
        if data.priority is not None:
            link.priority = data.priority
        if data.tag_ids is not None:
            await self._validate_user_tags(user_id, data.tag_ids)
            await self._project_repo.replace_project_paper_tags(link.id, data.tag_ids)

        await self._project_repo.session.flush()
        loaded = await self._project_repo.get_project_paper(project_id, paper_id)
        return self._to_link_response(loaded)  # type: ignore

    async def unlink_paper(self, user_id: str, project_id: str, paper_id: str) -> bool:
        await self._require_project(user_id, project_id)
        link = await self._project_repo.get_project_paper(project_id, paper_id)
        if not link:
            raise ProjectError("Paper is not linked to this project.", 404)
        await self._project_repo.delete_project_paper(link)
        return True

    async def export_citations(
        self,
        user_id: str,
        project_id: str,
        fmt: str = "bibtex",
        collection_id: Optional[str] = None,
        paper_ids: Optional[List[str]] = None,
    ) -> Tuple[bytes, str, str]:
        project = await self._require_project(user_id, project_id)
        links = await self._project_repo.list_project_papers(project_id, collection_id=collection_id)
        papers = [lnk.paper for lnk in links if lnk.paper is not None]
        if paper_ids:
            allowed = set(paper_ids)
            papers = [p for p in papers if p.id in allowed]

        slug = "".join(c if c.isalnum() else "_" for c in project.title)[:40].strip("_") or "project"
        if fmt.lower() == "ris":
            content = CitationExporter.to_ris(papers)
            return content.encode("utf-8"), "application/x-research-info-systems", f"{slug}.ris"
        content = CitationExporter.to_bibtex(papers)
        return content.encode("utf-8"), "application/x-bibtex", f"{slug}.bib"

    async def list_tags(self, user_id: str) -> List[TagResponse]:
        tags = await self._project_repo.list_user_tags(user_id)
        return [TagResponse(id=t.id, name=t.name, color=t.color) for t in tags]

    async def create_tag(self, user_id: str, data: TagCreateRequest) -> TagResponse:
        clean = data.name.strip()
        norm = clean.lower()
        if await self._project_repo.find_user_tag_by_name(user_id, norm):
            raise ProjectError(f"Tag '{clean}' already exists.", 409)
        tag = Tag(user_id=user_id, name=clean, normalized_name=norm, color=data.color.strip())
        await self._project_repo.add_tag(tag)
        return TagResponse(id=tag.id, name=tag.name, color=tag.color)

    async def update_tag(self, user_id: str, tag_id: str, data: TagUpdateRequest) -> TagResponse:
        tag = await self._project_repo.get_user_tag(user_id, tag_id)
        if not tag:
            raise ProjectError("Tag not found.", 404)
        if data.name is not None:
            clean = data.name.strip()
            norm = clean.lower()
            existing = await self._project_repo.find_user_tag_by_name(user_id, norm)
            if existing and existing.id != tag.id:
                raise ProjectError(f"Tag '{clean}' already exists.", 409)
            tag.name = clean
            tag.normalized_name = norm
        if data.color is not None:
            tag.color = data.color.strip()
        await self._project_repo.session.flush()
        return TagResponse(id=tag.id, name=tag.name, color=tag.color)

    async def delete_tag(self, user_id: str, tag_id: str) -> bool:
        tag = await self._project_repo.get_user_tag(user_id, tag_id)
        if not tag:
            raise ProjectError("Tag not found.", 404)
        await self._project_repo.delete_tag(tag)
        return True
