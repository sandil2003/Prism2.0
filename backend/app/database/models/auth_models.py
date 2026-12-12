from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database.models.models import generate_uuid
from app.database.session import Base


class UserBackgroundProfile(Base):
    """Stores onboarding dimensions that tailor AI paper explanations to the user."""

    __tablename__ = "user_background_profiles"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    academic_level = Column(String, default="Undergraduate")
    domain_familiarity = Column(String, default="Beginner")
    math_comfort_level = Column(String, default="Conceptual")
    preferred_explanation_style = Column(String, default="Intuitive")
    affiliation = Column(String, nullable=True)
    primary_field = Column(String, nullable=True)
    profile_hash = Column(String, nullable=False, index=True)
    onboarding_completed = Column(Boolean, default=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="background_profile")


class RefreshToken(Base):
    """Hashed rotating refresh tokens grouped by family_id for reuse detection."""

    __tablename__ = "refresh_tokens"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String, unique=True, nullable=False, index=True)
    family_id = Column(String, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="refresh_tokens")


class OAuthAccount(Base):
    """Links third-party OAuth 2.0 identities (Google, GitHub) to a Prism user."""

    __tablename__ = "oauth_accounts"
    __table_args__ = (UniqueConstraint("provider", "provider_user_id", name="uq_oauth_provider_uid"),)

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = Column(String, nullable=False)  # google | github
    provider_user_id = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="oauth_accounts")


class OneTimeToken(Base):
    """Single-use hashed tokens for email verification and password reset."""

    __tablename__ = "one_time_tokens"

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    purpose = Column(String, nullable=False)  # verify_email | reset_password
    token_hash = Column(String, unique=True, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=False)
    used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class UserApiKey(Base):
    """Stores Fernet-encrypted per-user LLM provider API keys and model overrides."""

    __tablename__ = "user_api_keys"
    __table_args__ = (UniqueConstraint("user_id", "provider", name="uq_user_api_key_provider"),)

    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    provider = Column(String, nullable=False)  # gemini | openai | anthropic
    encrypted_api_key = Column(String, nullable=False)
    key_hint = Column(String, nullable=False)
    model_name = Column(String, nullable=True)
    fast_model_name = Column(String, nullable=True)
    is_active = Column(Boolean, default=False, nullable=False)
    validation_status = Column(String, default="unverified", nullable=False)  # unverified | valid | invalid
    last_validated_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="api_keys")
