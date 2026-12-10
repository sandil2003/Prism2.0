from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional

from app.database.models.auth_models import UserBackgroundProfile
from app.domain.value_objects import BackgroundProfileVO
from app.repositories.user_repository import IUserRepository
from app.schemas.auth_schemas import (
    BackgroundProfileResponse,
    BackgroundProfileUpdate,
    OnboardingRequest,
)


class IProfileService(ABC):
    """Manages user background profiling and profile_hash computation."""

    @abstractmethod
    async def get_profile(self, user_id: str) -> BackgroundProfileResponse:
        pass

    @abstractmethod
    async def get_profile_vo(self, user_id: Optional[str]) -> BackgroundProfileVO:
        pass

    @abstractmethod
    async def complete_onboarding(self, user_id: str, data: OnboardingRequest) -> BackgroundProfileResponse:
        pass

    @abstractmethod
    async def update_profile(self, user_id: str, data: BackgroundProfileUpdate) -> BackgroundProfileResponse:
        pass


class ProfileService(IProfileService):
    """Concrete implementation of IProfileService."""

    def __init__(self, user_repo: IUserRepository) -> None:
        self._user_repo = user_repo

    @staticmethod
    def _to_vo(profile: Optional[UserBackgroundProfile]) -> BackgroundProfileVO:
        if not profile:
            return BackgroundProfileVO()
        return BackgroundProfileVO(
            academic_level=profile.academic_level,
            domain_familiarity=profile.domain_familiarity,
            math_comfort_level=profile.math_comfort_level,
            preferred_explanation_style=profile.preferred_explanation_style,
            primary_field=profile.primary_field,
        )

    @staticmethod
    def _to_response(profile: UserBackgroundProfile) -> BackgroundProfileResponse:
        return BackgroundProfileResponse(
            user_id=profile.user_id,
            academic_level=profile.academic_level,
            domain_familiarity=profile.domain_familiarity,
            math_comfort_level=profile.math_comfort_level,
            preferred_explanation_style=profile.preferred_explanation_style,
            affiliation=profile.affiliation,
            primary_field=profile.primary_field,
            profile_hash=profile.profile_hash,
            onboarding_completed=profile.onboarding_completed,
            updated_at=profile.updated_at or datetime.utcnow(),
        )

    async def _ensure_profile(self, user_id: str) -> UserBackgroundProfile:
        profile = await self._user_repo.get_profile_by_user_id(user_id)
        if profile:
            return profile
        default_vo = BackgroundProfileVO()
        profile = UserBackgroundProfile(
            user_id=user_id,
            academic_level=default_vo.academic_level,
            domain_familiarity=default_vo.domain_familiarity,
            math_comfort_level=default_vo.math_comfort_level,
            preferred_explanation_style=default_vo.preferred_explanation_style,
            profile_hash=default_vo.profile_hash(),
            onboarding_completed=False,
        )
        return await self._user_repo.upsert_profile(profile)

    async def get_profile(self, user_id: str) -> BackgroundProfileResponse:
        profile = await self._ensure_profile(user_id)
        return self._to_response(profile)

    async def get_profile_vo(self, user_id: Optional[str]) -> BackgroundProfileVO:
        if not user_id:
            return BackgroundProfileVO()
        profile = await self._user_repo.get_profile_by_user_id(user_id)
        return self._to_vo(profile)

    async def complete_onboarding(self, user_id: str, data: OnboardingRequest) -> BackgroundProfileResponse:
        profile = await self._ensure_profile(user_id)
        profile.academic_level = data.academic_level.strip()
        profile.domain_familiarity = data.domain_familiarity.strip()
        profile.math_comfort_level = data.math_comfort_level.strip()
        profile.preferred_explanation_style = data.preferred_explanation_style.strip()
        if data.affiliation is not None:
            profile.affiliation = data.affiliation.strip() or None
        if data.primary_field is not None:
            profile.primary_field = data.primary_field.strip() or None
        profile.profile_hash = self._to_vo(profile).profile_hash()
        profile.onboarding_completed = True
        profile.updated_at = datetime.utcnow()

        # Mirror optional affiliation/field onto User for convenience
        user = await self._user_repo.get_by_id(user_id)
        if user:
            if data.affiliation is not None:
                user.affiliation = profile.affiliation
            if data.primary_field is not None:
                user.primary_field = profile.primary_field

        await self._user_repo.upsert_profile(profile)
        return self._to_response(profile)

    async def update_profile(self, user_id: str, data: BackgroundProfileUpdate) -> BackgroundProfileResponse:
        profile = await self._ensure_profile(user_id)
        if data.academic_level is not None:
            profile.academic_level = data.academic_level.strip()
        if data.domain_familiarity is not None:
            profile.domain_familiarity = data.domain_familiarity.strip()
        if data.math_comfort_level is not None:
            profile.math_comfort_level = data.math_comfort_level.strip()
        if data.preferred_explanation_style is not None:
            profile.preferred_explanation_style = data.preferred_explanation_style.strip()
        if data.affiliation is not None:
            profile.affiliation = data.affiliation.strip() or None
        if data.primary_field is not None:
            profile.primary_field = data.primary_field.strip() or None

        profile.profile_hash = self._to_vo(profile).profile_hash()
        profile.onboarding_completed = True
        profile.updated_at = datetime.utcnow()
        await self._user_repo.upsert_profile(profile)
        return self._to_response(profile)
