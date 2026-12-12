from typing import Literal
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.api.dependencies import (
    get_api_key_service,
    get_cache,
    get_current_user,
    get_db_session,
    get_file_storage_service,
    get_job_dispatcher,
    get_profile_service,
    get_results_service,
)
from app.core.cache import ICacheService
from app.core.security import enforce_daily_analysis_quota
from app.database.models.models import User
from app.database.session import build_session_maker_from_session
from app.schemas.schemas import FullAnalysisResultResponse, RegenerationResponse
from app.services.api_key_service import IUserApiKeyService
from app.services.profile_service import IProfileService
from app.services.results_service import IAnalysisResultsService
from app.services.storage.file_storage_service import IFileStorageService
from app.workers.dispatcher import IJobDispatcher

router = APIRouter(prefix="/results", tags=["Results"])


def _session_maker_from_db(db: AsyncSession) -> async_sessionmaker[AsyncSession]:
    return build_session_maker_from_session(db)


@router.get("/{paper_id}", response_model=FullAnalysisResultResponse)
async def get_analysis_results(
    paper_id: str,
    current_user: User = Depends(get_current_user),
    profile_service: IProfileService = Depends(get_profile_service),
    results_service: IAnalysisResultsService = Depends(get_results_service),
):
    """Retrieve profile-matched 4-5 Section Comprehension Document, figures, and math visuals."""
    profile_vo = await profile_service.get_profile_vo(current_user.id)
    result = await results_service.get_analysis_result(
        paper_id, user_id=current_user.id, profile_hash=profile_vo.profile_hash()
    )
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis results not ready or paper not found.",
        )
    return result


@router.post("/{paper_id}/regenerate", response_model=RegenerationResponse)
async def regenerate_for_active_profile(
    paper_id: str,
    response: Response,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
    cache: ICacheService = Depends(get_cache),
    storage: IFileStorageService = Depends(get_file_storage_service),
    profile_service: IProfileService = Depends(get_profile_service),
    results_service: IAnalysisResultsService = Depends(get_results_service),
    dispatcher: IJobDispatcher = Depends(get_job_dispatcher),
    api_key_service: IUserApiKeyService = Depends(get_api_key_service),
):
    """
    Return cached comprehension immediately (200 OK) or enqueue an async multimodal
    regeneration job (202 Accepted) that streams progress over /api/v1/jobs/{job_id}/events.
    """
    profile_vo = await profile_service.get_profile_vo(current_user.id)
    regen = await results_service.enqueue_regeneration_for_profile(
        paper_id, user_id=current_user.id, profile=profile_vo
    )
    if not regen:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found.")

    if regen.status == "CACHED":
        response.status_code = status.HTTP_200_OK
        return regen

    if not await api_key_service.has_active_user_key(current_user.id):
        await enforce_daily_analysis_quota(current_user.id, cache)
    # Commit the AnalysisJob row before dispatching the async background worker
    await db.commit()
    session_maker = _session_maker_from_db(db)
    await dispatcher.dispatch_regeneration(
        job_id=regen.job_id,
        paper_id=paper_id,
        user_id=current_user.id,
        profile=profile_vo,
        session_maker=session_maker,
        cache=cache,
        storage_service=storage,
        background_tasks=background_tasks,
    )
    response.status_code = status.HTTP_202_ACCEPTED
    return regen


@router.get("/{paper_id}/export")
async def export_comprehension_document(
    paper_id: str,
    format: Literal["md", "pdf"] = Query(default="md"),
    current_user: User = Depends(get_current_user),
    profile_service: IProfileService = Depends(get_profile_service),
    results_service: IAnalysisResultsService = Depends(get_results_service),
):
    """Export the 4-5 Section Comprehension Document as Markdown (.md) or PDF (.pdf)."""
    profile_vo = await profile_service.get_profile_vo(current_user.id)
    exported = await results_service.export_comprehension(
        paper_id,
        user_id=current_user.id,
        fmt=format,
        profile_hash=profile_vo.profile_hash(),
    )
    if not exported:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Comprehension document not found.")

    content, media_type, filename = exported
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

@router.get("/{paper_id}/figures/{figure_id}/image")
async def get_figure_image(
    paper_id: str,
    figure_id: str,
    current_user: User = Depends(get_current_user),
    results_service: IAnalysisResultsService = Depends(get_results_service),
):
    """Stream an authenticated, tenant-scoped extracted paper figure image."""
    payload = await results_service.get_figure_image(paper_id, figure_id, user_id=current_user.id)
    if not payload:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Figure image not found.")
    data, media_type = payload
    return Response(
        content=data,
        media_type=media_type,
        headers={"Cache-Control": "private, max-age=86400"},
    )