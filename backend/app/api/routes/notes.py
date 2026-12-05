from typing import List, Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.dependencies import get_current_user, get_note_service
from app.database.models.models import User
from app.schemas.note_schemas import (
    NoteTemplateCreateRequest,
    NoteTemplateResponse,
    NoteTemplateUpdateRequest,
    PaperNoteCreateRequest,
    PaperNoteResponse,
    PaperNoteUpdateRequest,
)
from app.services.note_service import INoteService, NoteError

router = APIRouter(tags=["Structured Notes"])


@router.get("/note-templates", response_model=List[NoteTemplateResponse])
async def list_note_templates(
    current_user: User = Depends(get_current_user),
    note_service: INoteService = Depends(get_note_service),
):
    return await note_service.list_templates(current_user.id)


@router.post("/note-templates", response_model=NoteTemplateResponse, status_code=status.HTTP_201_CREATED)
async def create_note_template(
    data: NoteTemplateCreateRequest,
    current_user: User = Depends(get_current_user),
    note_service: INoteService = Depends(get_note_service),
):
    return await note_service.create_template(current_user.id, data)


@router.patch("/note-templates/{template_id}", response_model=NoteTemplateResponse)
async def update_note_template(
    template_id: str,
    data: NoteTemplateUpdateRequest,
    current_user: User = Depends(get_current_user),
    note_service: INoteService = Depends(get_note_service),
):
    try:
        return await note_service.update_template(current_user.id, template_id, data)
    except NoteError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.delete("/note-templates/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note_template(
    template_id: str,
    current_user: User = Depends(get_current_user),
    note_service: INoteService = Depends(get_note_service),
):
    try:
        await note_service.delete_template(current_user.id, template_id)
    except NoteError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.get("/papers/{paper_id}/notes", response_model=List[PaperNoteResponse])
async def list_paper_notes(
    paper_id: str,
    project_id: Optional[str] = Query(default=None),
    section_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    note_service: INoteService = Depends(get_note_service),
):
    try:
        return await note_service.list_paper_notes(
            current_user.id, paper_id, project_id=project_id, section_id=section_id
        )
    except NoteError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.post("/papers/{paper_id}/notes", response_model=PaperNoteResponse, status_code=status.HTTP_201_CREATED)
async def create_paper_note(
    paper_id: str,
    data: PaperNoteCreateRequest,
    current_user: User = Depends(get_current_user),
    note_service: INoteService = Depends(get_note_service),
):
    try:
        return await note_service.create_note(current_user.id, paper_id, data)
    except NoteError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.get("/notes/search", response_model=List[PaperNoteResponse])
async def search_notes(
    q: str = Query(..., min_length=1),
    project_id: Optional[str] = Query(default=None),
    paper_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    note_service: INoteService = Depends(get_note_service),
):
    return await note_service.search_notes(current_user.id, q, project_id=project_id, paper_id=paper_id)


@router.patch("/notes/{note_id}", response_model=PaperNoteResponse)
async def update_paper_note(
    note_id: str,
    data: PaperNoteUpdateRequest,
    current_user: User = Depends(get_current_user),
    note_service: INoteService = Depends(get_note_service),
):
    try:
        return await note_service.update_note(current_user.id, note_id, data)
    except NoteError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_paper_note(
    note_id: str,
    current_user: User = Depends(get_current_user),
    note_service: INoteService = Depends(get_note_service),
):
    try:
        await note_service.delete_note(current_user.id, note_id)
    except NoteError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)


@router.get("/notes/{note_id}/export")
async def export_paper_note(
    note_id: str,
    format: Literal["md", "pdf"] = Query(default="md"),
    current_user: User = Depends(get_current_user),
    note_service: INoteService = Depends(get_note_service),
):
    try:
        content, media_type, filename = await note_service.export_note(current_user.id, note_id, fmt=format)
    except NoteError as err:
        raise HTTPException(status_code=err.status_code, detail=err.detail)
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
