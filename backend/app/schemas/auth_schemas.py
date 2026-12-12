from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class SignupRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=10, max_length=128)
    affiliation: Optional[str] = None
    primary_field: Optional[str] = None
    newsletter_subscribed: Optional[bool] = True
    turnstile_token: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    password: str
    turnstile_token: Optional[str] = None


class RefreshTokenRequest(BaseModel):
    refresh_token: Optional[str] = None


class VerifyEmailRequest(BaseModel):
    token: str


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=10, max_length=128)


class UserOut(BaseModel):
    id: str
    name: Optional[str] = None
    email: str
    affiliation: Optional[str] = None
    primary_field: Optional[str] = None
    newsletter_subscribed: bool = True
    email_verified: bool = False
    onboarding_completed: bool = False
    created_at: datetime


class AuthTokenResponse(BaseModel):
    user: UserOut
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"


class OnboardingRequest(BaseModel):
    academic_level: str = Field(default="Undergraduate")
    domain_familiarity: str = Field(default="Beginner")
    math_comfort_level: str = Field(default="Conceptual")
    preferred_explanation_style: str = Field(default="Intuitive")
    affiliation: Optional[str] = None
    primary_field: Optional[str] = None


class BackgroundProfileUpdate(BaseModel):
    academic_level: Optional[str] = None
    domain_familiarity: Optional[str] = None
    math_comfort_level: Optional[str] = None
    preferred_explanation_style: Optional[str] = None
    affiliation: Optional[str] = None
    primary_field: Optional[str] = None


class BackgroundProfileResponse(BaseModel):
    user_id: str
    academic_level: str
    domain_familiarity: str
    math_comfort_level: str
    preferred_explanation_style: str
    affiliation: Optional[str] = None
    primary_field: Optional[str] = None
    profile_hash: str
    onboarding_completed: bool
    updated_at: datetime
