from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_api_key_service, get_current_user
from app.database.models.models import User
from app.schemas.api_key_schemas import (
    UserApiKeyResponse,
    UserApiKeysSummaryResponse,
    UserApiKeyTestRequest,
    UserApiKeyTestResponse,
    UserApiKeyUpsertRequest,
)
from app.services.api_key_service import (
    ApiKeyNotFoundError,
    ApiKeyValidationError,
    IUserApiKeyService,
)

router = APIRouter(prefix="/settings/api-keys", tags=["Settings & API Keys"])


@router.get("/", response_model=UserApiKeysSummaryResponse)
async def get_api_key_settings(
    current_user: User = Depends(get_current_user),
    api_key_service: IUserApiKeyService = Depends(get_api_key_service),
):
    """List the authenticated user's configured LLM API keys (masked) and active mode."""
    return await api_key_service.get_settings_summary(current_user.id)


@router.put("/", response_model=UserApiKeyResponse)
async def upsert_api_key(
    data: UserApiKeyUpsertRequest,
    current_user: User = Depends(get_current_user),
    api_key_service: IUserApiKeyService = Depends(get_api_key_service),
):
    """Save or update an encrypted personal API key and optional model overrides for a provider."""
    try:
        return await api_key_service.upsert_key(current_user.id, data)
    except ApiKeyValidationError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))


@router.post("/{provider}/activate", response_model=UserApiKeyResponse)
async def activate_api_key_provider(
    provider: str,
    current_user: User = Depends(get_current_user),
    api_key_service: IUserApiKeyService = Depends(get_api_key_service),
):
    """Switch active inference to a previously configured personal provider key."""
    try:
        return await api_key_service.activate_provider(current_user.id, provider)
    except ApiKeyValidationError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))
    except ApiKeyNotFoundError as err:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(err))


@router.post("/use-system", response_model=UserApiKeysSummaryResponse)
async def use_system_default_llm(
    current_user: User = Depends(get_current_user),
    api_key_service: IUserApiKeyService = Depends(get_api_key_service),
):
    """Deactivate all personal keys for the current user and revert to Prism's system default."""
    return await api_key_service.deactivate_all(current_user.id)


@router.delete("/{provider}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_api_key(
    provider: str,
    current_user: User = Depends(get_current_user),
    api_key_service: IUserApiKeyService = Depends(get_api_key_service),
):
    """Delete the user's stored API key for the specified provider."""
    try:
        deleted = await api_key_service.delete_key(current_user.id, provider)
    except ApiKeyValidationError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="API key not found for provider.")


@router.post("/test", response_model=UserApiKeyTestResponse)
async def test_api_key(
    data: UserApiKeyTestRequest,
    current_user: User = Depends(get_current_user),
    api_key_service: IUserApiKeyService = Depends(get_api_key_service),
):
    """Run a minimal-token connectivity check using either the submitted key or stored encrypted key."""
    try:
        return await api_key_service.test_key(current_user.id, data)
    except ApiKeyValidationError as err:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(err))
