from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


ProviderLiteral = Literal["gemini", "openai", "anthropic"]


class ProviderOptionResponse(BaseModel):
    provider: ProviderLiteral
    display_name: str
    default_model: str
    default_fast_model: str
    recommended_models: List[str]


class UserApiKeyUpsertRequest(BaseModel):
    provider: ProviderLiteral
    api_key: Optional[str] = Field(default=None, max_length=512)
    model_name: Optional[str] = Field(default=None, max_length=128)
    fast_model_name: Optional[str] = Field(default=None, max_length=128)
    set_active: bool = True

    @field_validator("api_key", "model_name", "fast_model_name", mode="before")
    @classmethod
    def _strip_optional_str(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = str(value).strip()
        return cleaned or None


class UserApiKeyTestRequest(BaseModel):
    provider: ProviderLiteral
    api_key: Optional[str] = Field(default=None, max_length=512)
    model_name: Optional[str] = Field(default=None, max_length=128)

    @field_validator("api_key", "model_name", mode="before")
    @classmethod
    def _strip_optional_str(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = str(value).strip()
        return cleaned or None


class UserApiKeyTestResponse(BaseModel):
    provider: ProviderLiteral
    model: str
    valid: bool
    message: str
    latency_ms: float


class UserApiKeyResponse(BaseModel):
    id: str
    provider: ProviderLiteral
    key_hint: str
    model_name: Optional[str] = None
    fast_model_name: Optional[str] = None
    is_active: bool
    validation_status: Literal["unverified", "valid", "invalid"]
    last_validated_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class UserApiKeysSummaryResponse(BaseModel):
    active_mode: Literal["byok", "system"]
    active_provider: Optional[ProviderLiteral] = None
    active_model: Optional[str] = None
    system_default_provider: str
    system_default_model: str
    keys: List[UserApiKeyResponse]
    supported_providers: List[ProviderOptionResponse]
