import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import (
    get_api_key_service,
    get_cache,
    get_current_user,
    get_db_session,
    get_file_storage_service,
    get_job_dispatcher,
    get_paper_service,
)
from app.core.cache import ICacheService
from app.core.config import settings
from app.core.security import enforce_daily_analysis_quota, sanitize_filename
from app.database.models.models import User
from app.schemas.bank_schemas import MovePaperRequest
from app.schemas.schemas import (
    AnalysisJobResponse,
    CitationResponse,
    ConfirmUploadRequest,
    PaperImportRequest,
    PaperMetadataUpdate,
    PaperResponse,
    PaperSectionResponse,
    PresignedUploadUrlRequest,
    PresignedUploadUrlResponse,
)
from app.services.api_key_service import IUserApiKeyService
from app.services.paper_service import DuplicatePaperError, IPaperService, PaperNotFoundError
from app.services.storage.file_storage_service import IFileStorageService
from app.workers.dispatcher import IJobDispatcher

router = APIRouter(prefix="/papers", tags=["Papers"])


@router.post("/upload-url", response_model=PresignedUploadUrlResponse)
async def create_presigned_upload_url(
    data: PresignedUploadUrlRequest,
    current_user: User = Depends(get_current_user),
    storage_service: IFileStorageService = Depends(get_file_storage_service),
):
    """Issue a short-lived SigV4 presigned PUT URL for direct-to-S3/B2 uploads (<=50 MB)."""
    max_bytes = settings.MAX_FILE_SIZE_MB * 1024 * 1024
    if data.content_type not in settings.ALLOWED_FILE_TYPES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only application/pdf uploads are allowed.")
    if data.file_size_bytes > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File exceeds {settings.MAX_FILE_SIZE_MB} MB upload limit.",
        )

    presigner = getattr(storage_service, "generate_presigned_upload_url", None)
    if not callable(presigner):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Direct presigned upload requires STORAGE_BACKEND=s3.",
        )

    safe_name = sanitize_filename(data.filename)
    object_key = f"uploads/{current_user.id}/{uuid.uuid4()}_{safe_name}"
    ttl = settings.S3_PRESIGNED_TTL_SECONDS
    upload_url = presigner(object_key=object_key, content_type=data.content_type, ttl_seconds=ttl)
    return PresignedUploadUrlResponse(upload_url=upload_url, object_key=object_key, expires_in_seconds=ttl)


@router.post("/confirm-upload", response_model=AnalysisJobResponse, status_code=status.HTTP_201_CREATED)
async def confirm_presigned_upload(
    data: ConfirmUploadRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    cache: ICacheService = Depends(get_cache),
    paper_service: IPaperService = Depends(get_paper_service),
    dispatcher: IJobDispatcher = Depends(get_job_dispatcher),
    api_key_service: IUserApiKeyService = Depends(get_api_key_service),
):
    """Validate a direct-to-S3 uploaded PDF (%PDF- & SHA-256 dedup) and start analysis."""
    if not await api_key_service.has_active_user_key(current_user.id):
        await enforce_daily_analysis_quota(current_user.id, cache)
    try:
        job = await paper_service.confirm_presigned_upload(
            object_key=data.object_key,
            filename=data.filename,
            user_id=current_user.id,
            folder_id=data.folder_id,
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
    await dispatcher.dispatch_analysis(job.id)
    return AnalysisJobResponse(
        id=job.id,
        paper_id=job.paper_id,
        status=job.status,
        current_step=job.current_step,
        progress_percentage=job.progress_percentage,
        started_at=job.started_at,
    )


@router.post("/upload", response_model=AnalysisJobResponse, status_code=status.HTTP_201_CREATED)
async def upload_paper(
    file: UploadFile = File(...),
    folder_id: Optional[str] = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    cache: ICacheService = Depends(get_cache),
    paper_service: IPaperService = Depends(get_paper_service),
    dispatcher: IJobDispatcher = Depends(get_job_dispatcher),
    api_key_service: IUserApiKeyService = Depends(get_api_key_service),
):
    """Upload PDF into an explicit Bank folder (or Unfiled), deduplicate via SHA-256, and start analysis."""
    if not await api_key_service.has_active_user_key(current_user.id):
        await enforce_daily_analysis_quota(current_user.id, cache)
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
    await dispatcher.dispatch_analysis(job.id)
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
    cache: ICacheService = Depends(get_cache),
    paper_service: IPaperService = Depends(get_paper_service),
    dispatcher: IJobDispatcher = Depends(get_job_dispatcher),
    api_key_service: IUserApiKeyService = Depends(get_api_key_service),
):
    """Import an open-access paper by arXiv ID/URL or DOI."""
    if not await api_key_service.has_active_user_key(current_user.id):
        await enforce_daily_analysis_quota(current_user.id, cache)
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
    await dispatcher.dispatch_analysis(job.id)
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


@router.post("/{paper_id}/citations/reextract", response_model=List[CitationResponse])
async def reextract_paper_citations(
    paper_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    paper_service: IPaperService = Depends(get_paper_service),
):
    """Re-extract citations from the stored PDF via Docling (zero LLM) and refresh persisted references."""
    try:
        citations = await paper_service.reextract_paper_citations(paper_id, user_id=current_user.id)
        await db.commit()
        return citations
    except PaperNotFoundError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except FileNotFoundError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))
    except RuntimeError as err:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(err))
