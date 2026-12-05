from typing import List, Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.dependencies import get_current_user, get_project_service
from app.database.models.models import User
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
)
from app.services.project_service import IProjectService, ProjectError

router = APIRouter(prefix="/projects", tags=["Research Projects"])


@router.get("/", response_model=List[ProjectResponse])
async def list_projects(
    include_archived: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    return await project_service.list_projects(current_user.id, include_archived=include_archived)


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    data: ProjectCreateRequest,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    return await project_service.create_project(current_user.id, data)


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        return await project_service.get_project(current_user.id, project_id)
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: str,
    data: ProjectUpdateRequest,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        return await project_service.update_project(current_user.id, project_id, data)
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        await project_service.delete_project(current_user.id, project_id)
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.get("/{project_id}/collections", response_model=List[CollectionResponse])
async def list_collections(
    project_id: str,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        return await project_service.list_collections(current_user.id, project_id)
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.post("/{project_id}/collections", response_model=CollectionResponse, status_code=status.HTTP_201_CREATED)
async def create_collection(
    project_id: str,
    data: CollectionCreateRequest,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        return await project_service.create_collection(current_user.id, project_id, data)
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.patch("/{project_id}/collections/{collection_id}", response_model=CollectionResponse)
async def update_collection(
    project_id: str,
    collection_id: str,
    data: CollectionUpdateRequest,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        return await project_service.update_collection(current_user.id, project_id, collection_id, data)
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.delete("/{project_id}/collections/{collection_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_collection(
    project_id: str,
    collection_id: str,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        await project_service.delete_collection(current_user.id, project_id, collection_id)
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.get("/{project_id}/papers", response_model=List[ProjectPaperResponse])
async def list_project_papers(
    project_id: str,
    collection_id: Optional[str] = Query(default=None),
    tag_id: Optional[str] = Query(default=None),
    reading_status: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        return await project_service.list_project_papers(
            current_user.id,
            project_id,
            collection_id=collection_id,
            tag_id=tag_id,
            reading_status=reading_status,
            priority=priority,
        )
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.post("/{project_id}/papers", response_model=ProjectPaperResponse, status_code=status.HTTP_201_CREATED)
async def link_paper_to_project(
    project_id: str,
    data: ProjectPaperLinkRequest,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        return await project_service.link_paper(current_user.id, project_id, data)
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.patch("/{project_id}/papers/{paper_id}", response_model=ProjectPaperResponse)
async def update_project_paper(
    project_id: str,
    paper_id: str,
    data: ProjectPaperUpdateRequest,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        return await project_service.update_project_paper(current_user.id, project_id, paper_id, data)
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.delete("/{project_id}/papers/{paper_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unlink_paper_from_project(
    project_id: str,
    paper_id: str,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        await project_service.unlink_paper(current_user.id, project_id, paper_id)
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.get("/{project_id}/export")
async def export_project_citations(
    project_id: str,
    format: Literal["bibtex", "ris"] = Query(default="bibtex"),
    collection_id: Optional[str] = Query(default=None),
    paper_ids: Optional[List[str]] = Query(default=None),
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        content, media_type, filename = await project_service.export_citations(
            current_user.id,
            project_id,
            fmt=format,
            collection_id=collection_id,
            paper_ids=paper_ids,
        )
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
