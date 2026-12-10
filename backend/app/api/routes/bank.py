from typing import List, Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_bank_service, get_current_user
from app.database.models.models import User
from app.schemas.bank_schemas import (
    FolderCreateRequest,
    FolderDeleteImpact,
    FolderRenameRequest,
    FolderResponse,
    FolderTreeResponse,
)
from app.schemas.schemas import PaperResponse
from app.services.bank_service import BankError, IBankService

router = APIRouter(prefix="/bank", tags=["Paper Bank"])


@router.get("/folders", response_model=FolderTreeResponse)
async def list_folders(
    current_user: User = Depends(get_current_user),
    bank_service: IBankService = Depends(get_bank_service),
):
    """List user's manually created Topic -> Year folder hierarchy and unfiled count."""
    return await bank_service.list_folder_tree(current_user.id)


@router.post("/folders", response_model=FolderResponse, status_code=status.HTTP_201_CREATED)
async def create_folder(
    data: FolderCreateRequest,
    current_user: User = Depends(get_current_user),
    bank_service: IBankService = Depends(get_bank_service),
):
    """Manually create a Topic folder (root) or 4-digit Year subfolder under a Topic."""
    try:
        return await bank_service.create_folder(current_user.id, data)
    except BankError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.patch("/folders/{folder_id}", response_model=FolderResponse)
async def rename_folder(
    folder_id: str,
    data: FolderRenameRequest,
    current_user: User = Depends(get_current_user),
    bank_service: IBankService = Depends(get_bank_service),
):
    """Rename a user-owned Topic or Year folder."""
    try:
        return await bank_service.rename_folder(current_user.id, folder_id, data)
    except BankError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.delete("/folders/{folder_id}", response_model=FolderDeleteImpact)
async def delete_folder(
    folder_id: str,
    mode: Literal["check", "move_to_unfiled", "delete_papers"] = Query(default="check"),
    current_user: User = Depends(get_current_user),
    bank_service: IBankService = Depends(get_bank_service),
):
    """Safely delete a folder (checks impact if non-empty unless move_to_unfiled or delete_papers is specified)."""
    try:
        return await bank_service.delete_folder(current_user.id, folder_id, mode=mode)
    except BankError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.get("/folders/{folder_id}/papers", response_model=List[PaperResponse])
async def list_folder_papers(
    folder_id: str,
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    bank_service: IBankService = Depends(get_bank_service),
):
    """List papers manually placed inside the selected Year (or Topic) folder."""
    try:
        return await bank_service.list_folder_papers(current_user.id, folder_id, search=search)
    except BankError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.get("/unfiled", response_model=List[PaperResponse])
async def list_unfiled_papers(
    search: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    bank_service: IBankService = Depends(get_bank_service),
):
    """List papers in the user's manual Unfiled staging area."""
    return await bank_service.list_unfiled_papers(current_user.id, search=search)
