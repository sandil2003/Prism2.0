from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.dependencies import get_current_user, get_usage_service
from app.database.models.models import User
from app.domain.value_objects import UsageWindow
from app.schemas.usage_schemas import UsageSummaryResponse
from app.services.usage_service import IUsageService

router = APIRouter(prefix="/usage", tags=["Usage"])


@router.get("/summary", response_model=UsageSummaryResponse)
async def get_usage_summary(
    window: Literal["15m", "1h", "24h", "7d", "all"] = Query(default="24h"),
    paper_id: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    usage_service: IUsageService = Depends(get_usage_service),
):
    """Return tenant-scoped LLM token consumption, rolling RPM metrics, and daily quota summary."""
    summary = await usage_service.get_usage_summary(
        user_id=current_user.id,
        window=UsageWindow(window),
        paper_id=paper_id,
    )
    if summary is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Paper not found.",
        )
    return summary
