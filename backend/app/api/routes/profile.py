from fastapi import APIRouter, Depends

from app.api.dependencies import get_current_user, get_profile_service
from app.database.models.models import User
from app.schemas.auth_schemas import (
    BackgroundProfileResponse,
    BackgroundProfileUpdate,
    OnboardingRequest,
)
from app.services.profile_service import IProfileService

router = APIRouter(prefix="/profile", tags=["Profile & Onboarding"])


@router.post("/onboarding", response_model=BackgroundProfileResponse)
async def submit_onboarding(
    data: OnboardingRequest,
    current_user: User = Depends(get_current_user),
    profile_service: IProfileService = Depends(get_profile_service),
):
    """Save onboarding dimensions to calibrate AI explanations to the user's background."""
    return await profile_service.complete_onboarding(current_user.id, data)


@router.get("/background", response_model=BackgroundProfileResponse)
async def get_background_profile(
    current_user: User = Depends(get_current_user),
    profile_service: IProfileService = Depends(get_profile_service),
):
    """Retrieve the authenticated user's background profile and profile_hash."""
    return await profile_service.get_profile(current_user.id)


@router.put("/background", response_model=BackgroundProfileResponse)
async def update_background_profile(
    data: BackgroundProfileUpdate,
    current_user: User = Depends(get_current_user),
    profile_service: IProfileService = Depends(get_profile_service),
):
    """Update user background dimensions and recompute profile_hash."""
    return await profile_service.update_profile(current_user.id, data)
