import asyncio
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_db_session, get_paper_service
from app.core.logging import logger
from app.database.models.models import User
from app.schemas.bank_schemas import MovePaperRequest
from app.schemas.schemas import (
    AnalysisJobResponse,
    CitationResponse,
    PaperImportRequest,
    PaperMetadataUpdate,
    PaperResponse,
    PaperSectionResponse,
)
from app.services.paper_service import DuplicatePaperError, IPaperService, PaperNotFoundError
from app.workers.pipeline_worker import PipelineWorker

router = APIRouter(prefix="/papers", tags=["Papers"])


def _spawn_pipeline_task(job_id: str) -> None:
    logger.info(f"Triggering background processing for job {job_id}")

    async def _run_job(jid: str) -> None:
        from app.database.session import AsyncSessionLocal
        async with AsyncSessionLocal() as session:
            await PipelineWorker.process_analysis_job(jid, session)

    asyncio.create_task(_run_job(job_id))


@router.post("/upload", response_model=AnalysisJobResponse, status_code=status.HTTP_201_CREATED)
async def upload_paper(
    file: UploadFile = File(...),
    folder_id: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    paper_service: IPaperService = Depends(get_paper_service),
):
    """Upload PDF into an explicit Bank folder (or Unfiled), deduplicate via SHA-256, and start analysis."""
    file_bytes = await file.read()

    try:
        job = await paper_service.upload_paper(
            filename=file.filename or "paper.pdf",
            content_type=file.content_type or "",
            file_bytes=file_bytes,
            user_id=current_user.id,
            folder_id=folder_id,
        )
    except DuplicatePaperError as dup_err:
        existing = dup_err.existing_paper
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": "This PDF already exists in your Paper Bank.",
                "existing_paper_id": existing.id,
                "existing_title": existing.title,
                "folder_id": existing.folder_id,
            },
        )
    except ValueError as val_err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(val_err))

    await db.commit()
    _spawn_pipeline_task(job.id)
    return AnalysisJobResponse(
        id=job.id,
        paper_id=job.paper_id,
        status=job.status,
        current_step=job.current_step,
        progress_percentage=job.progress_percentage,
        started_at=job.started_at,
    )


@router.post("/import", response_model=AnalysisJobResponse, status_code=status.HTTP_201_CREATED)
async def import_paper(
    data: PaperImportRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    paper_service: IPaperService = Depends(get_paper_service),
):
    """Import an open-access paper by arXiv ID/URL or DOI."""
    try:
        job = await paper_service.import_paper(data.source, user_id=current_user.id, folder_id=data.folder_id)
    except DuplicatePaperError as dup_err:
        existing = dup_err.existing_paper
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "message": "This paper already exists in your Paper Bank.",
                "existing_paper_id": existing.id,
                "existing_title": existing.title,
                "folder_id": existing.folder_id,
            },
        )
    except ValueError as val_err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(val_err))

    await db.commit()
    _spawn_pipeline_task(job.id)
    return AnalysisJobResponse(
        id=job.id,
        paper_id=job.paper_id,
        status=job.status,
        current_step=job.current_step,
        progress_percentage=job.progress_percentage,
        started_at=job.started_at,
    )


@router.get("/", response_model=List[PaperResponse])
async def list_papers(
    current_user: User = Depends(get_current_user),
    paper_service: IPaperService = Depends(get_paper_service),
):
    """Retrieve all papers owned by the authenticated user."""
    return await paper_service.list_papers(user_id=current_user.id)


@router.get("/{paper_id}", response_model=PaperResponse)
async def get_paper(
    paper_id: str,
    current_user: User = Depends(get_current_user),
    paper_service: IPaperService = Depends(get_paper_service),
):
    paper = await paper_service.get_paper(paper_id, user_id=current_user.id)
    if not paper:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")
    return paper


@router.patch("/{paper_id}/move", response_model=PaperResponse)
async def move_paper(
    paper_id: str,
    data: MovePaperRequest,
    current_user: User = Depends(get_current_user),
    paper_service: IPaperService = Depends(get_paper_service),
):
    """Manually move a paper between Year folders (or to Unfiled with folder_id=null)."""
    try:
        return await paper_service.move_paper(paper_id, user_id=current_user.id, folder_id=data.folder_id)
    except PaperNotFoundError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except ValueError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))


@router.patch("/{paper_id}/metadata", response_model=PaperResponse)
async def update_paper_metadata(
    paper_id: str,
    data: PaperMetadataUpdate,
    current_user: User = Depends(get_current_user),
    paper_service: IPaperService = Depends(get_paper_service),
):
    try:
        return await paper_service.update_metadata(paper_id, user_id=current_user.id, data=data)
    except PaperNotFoundError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))


@router.delete("/{paper_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_paper(
    paper_id: str,
    current_user: User = Depends(get_current_user),
    paper_service: IPaperService = Depends(get_paper_service),
):
    deleted = await paper_service.delete_paper(paper_id, user_id=current_user.id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found")


@router.get("/{paper_id}/sections", response_model=List[PaperSectionResponse])
async def get_paper_sections(
    paper_id: str,
    current_user: User = Depends(get_current_user),
    paper_service: IPaperService = Depends(get_paper_service),
):
    try:
        return await paper_service.get_paper_sections(paper_id, user_id=current_user.id)
    except PaperNotFoundError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))


@router.get("/{paper_id}/citations", response_model=List[CitationResponse])
async def get_paper_citations(
    paper_id: str,
    current_user: User = Depends(get_current_user),
    paper_service: IPaperService = Depends(get_paper_service),
):
    try:
        return await paper_service.get_paper_citations(paper_id, user_id=current_user.id)
    except PaperNotFoundError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
