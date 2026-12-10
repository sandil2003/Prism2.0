from typing import List
from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_current_user, get_project_service
from app.database.models.models import User
from app.schemas.project_schemas import TagCreateRequest, TagResponse, TagUpdateRequest
from app.services.project_service import IProjectService, ProjectError

router = APIRouter(prefix="/tags", tags=["Tags"])


@router.get("/", response_model=List[TagResponse])
async def list_tags(
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    return await project_service.list_tags(current_user.id)


@router.post("/", response_model=TagResponse, status_code=status.HTTP_201_CREATED)
async def create_tag(
    data: TagCreateRequest,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        return await project_service.create_tag(current_user.id, data)
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.patch("/{tag_id}", response_model=TagResponse)
async def update_tag(
    tag_id: str,
    data: TagUpdateRequest,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        return await project_service.update_tag(current_user.id, tag_id, data)
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tag(
    tag_id: str,
    current_user: User = Depends(get_current_user),
    project_service: IProjectService = Depends(get_project_service),
):
    try:
        await project_service.delete_tag(current_user.id, tag_id)
    except ProjectError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)
