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
