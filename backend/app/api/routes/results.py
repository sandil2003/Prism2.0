from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.api.dependencies import get_current_user, get_profile_service, get_results_service
from app.database.models.models import User
from app.schemas.schemas import FullAnalysisResultResponse
from app.services.profile_service import IProfileService
from app.services.results_service import IAnalysisResultsService

router = APIRouter(prefix="/results", tags=["Results"])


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


@router.post("/{paper_id}/regenerate", response_model=FullAnalysisResultResponse)
async def regenerate_for_active_profile(
    paper_id: str,
    current_user: User = Depends(get_current_user),
    profile_service: IProfileService = Depends(get_profile_service),
    results_service: IAnalysisResultsService = Depends(get_results_service),
):
    """Regenerate (or return cached) 4-5 Section Comprehension Document for the user's active profile."""
    profile_vo = await profile_service.get_profile_vo(current_user.id)
    result = await results_service.regenerate_for_profile(
        paper_id, user_id=current_user.id, profile=profile_vo
    )
    if not result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Paper not found.")
    return result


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
