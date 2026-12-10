import asyncio
import re
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple

from app.core.cache import ICacheService
from app.core.config import settings
from app.core.logging import logger
from app.core.security import PasswordHasher, TokenManager
from app.database.models.auth_models import OAuthAccount, OneTimeToken, RefreshToken, UserBackgroundProfile
from app.database.models.models import User
from app.domain.value_objects import BackgroundProfileVO
from app.repositories.user_repository import IUserRepository
from app.schemas.auth_schemas import AuthTokenResponse, LoginRequest, SignupRequest, UserOut


class AuthError(Exception):
    """Domain authentication exception carrying an HTTP status code."""

    def __init__(self, detail: str, status_code: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.status_code = status_code


class IEmailService(ABC):
    """Abstract email sender for verification and password reset links."""

    @abstractmethod
    async def send_verification_email(self, email: str, token: str) -> None:
        pass

    @abstractmethod
    async def send_password_reset_email(self, email: str, token: str) -> None:
        pass


class ConsoleEmailService(IEmailService):
    """Default local adapter logging verification/reset tokens cleanly."""

    async def send_verification_email(self, email: str, token: str) -> None:
        logger.info(f"[Email] Verification token issued for {email}: {token}")

    async def send_password_reset_email(self, email: str, token: str) -> None:
        logger.info(f"[Email] Password reset token issued for {email}: {token}")


class IOAuthProvider(ABC):
    """Abstract OAuth 2.0 provider adapter."""

    @abstractmethod
    def get_authorization_url(self, provider: str, state: str, redirect_uri: str) -> str:
        pass

    @abstractmethod
    async def exchange_code(self, provider: str, code: str, redirect_uri: str) -> Dict[str, str]:
        """Return {'provider_user_id', 'email', 'name'}."""
        pass


class StubOAuthProvider(IOAuthProvider):
    """OAuth 2.0 adapter returning provider URLs when configured."""

    _ENDPOINTS = {
        "google": "https://accounts.google.com/o/oauth2/v2/auth",
        "github": "https://github.com/login/oauth/authorize",
    }

    def get_authorization_url(self, provider: str, state: str, redirect_uri: str) -> str:
        prov = provider.lower()
        if prov not in self._ENDPOINTS:
            raise AuthError(f"Unsupported OAuth provider: {provider}", 400)
        client_id = (
            settings.OAUTH_GOOGLE_CLIENT_ID if prov == "google" else settings.OAUTH_GITHUB_CLIENT_ID
        )
        if not client_id:
            raise AuthError(f"OAuth provider '{provider}' is not configured.", 501)
        return f"{self._ENDPOINTS[prov]}?client_id={client_id}&redirect_uri={redirect_uri}&state={state}&response_type=code"

    async def exchange_code(self, provider: str, code: str, redirect_uri: str) -> Dict[str, str]:
        raise AuthError(f"OAuth code exchange for '{provider}' requires live provider credentials.", 501)


class IAuthService(ABC):
    """Authentication and session lifecycle contract."""

    @abstractmethod
    async def signup(self, data: SignupRequest) -> AuthTokenResponse:
        pass

    @abstractmethod
    async def login(self, data: LoginRequest) -> AuthTokenResponse:
        pass

    @abstractmethod
    async def refresh_session(self, raw_refresh_token: str) -> AuthTokenResponse:
        pass

    @abstractmethod
    async def logout(self, access_jti: Optional[str], raw_refresh_token: Optional[str], all_sessions: bool = False, user_id: Optional[str] = None) -> None:
        pass

    @abstractmethod
    async def verify_email(self, raw_token: str) -> None:
        pass

    @abstractmethod
    async def request_password_reset(self, email: str) -> Optional[str]:
        pass

    @abstractmethod
    async def reset_password(self, raw_token: str, new_password: str) -> None:
        pass

    @abstractmethod
    async def oauth_login(self, provider: str, provider_user_id: str, email: str, name: Optional[str]) -> AuthTokenResponse:
        pass


class AuthService(IAuthService):
    """Concrete authentication service enforcing Argon2id, JWT, refresh rotation, and lockouts."""

    def __init__(
        self,
        user_repo: IUserRepository,
        cache: ICacheService,
        hasher: Optional[PasswordHasher] = None,
        tokens: Optional[TokenManager] = None,
        email_service: Optional[IEmailService] = None,
    ) -> None:
        self._user_repo = user_repo
        self._cache = cache
        self._hasher = hasher or PasswordHasher()
        self._tokens = tokens or TokenManager()
        self._email = email_service or ConsoleEmailService()

    @staticmethod
    def _validate_password_strength(password: str) -> None:
        if len(password) < 10 or not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
            raise AuthError("Password must be at least 10 characters and include letters and numbers.", 400)

    @staticmethod
    def _to_user_out(user: User, onboarding_completed: bool) -> UserOut:
        return UserOut(
            id=user.id,
            name=user.name,
            email=user.email,
            affiliation=user.affiliation,
            primary_field=user.primary_field,
            newsletter_subscribed=bool(user.newsletter_subscribed),
            email_verified=bool(user.email_verified),
            onboarding_completed=onboarding_completed,
            created_at=user.created_at or datetime.utcnow(),
        )

    async def _issue_tokens(self, user: User, onboarding_completed: bool, family_id: Optional[str] = None) -> AuthTokenResponse:
        access_token, _ = self._tokens.create_access_token(user.id, user.email)
        raw_refresh, refresh_hash = self._tokens.generate_refresh_token()
        db_refresh = RefreshToken(
            user_id=user.id,
            token_hash=refresh_hash,
            family_id=family_id or str(uuid.uuid4()),
            expires_at=datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            revoked=False,
        )
        await self._user_repo.add_refresh_token(db_refresh)
        return AuthTokenResponse(
            user=self._to_user_out(user, onboarding_completed),
            access_token=access_token,
            refresh_token=raw_refresh,
        )

    async def signup(self, data: SignupRequest) -> AuthTokenResponse:
        clean_email = data.email.strip().lower()
        self._validate_password_strength(data.password)

        if await self._user_repo.get_by_email(clean_email):
            raise AuthError("An account with this email address already exists.", 400)

        new_user = User(
            id=str(uuid.uuid4()),
            email=clean_email,
            name=data.name.strip(),
            hashed_password=await asyncio.to_thread(self._hasher.hash, data.password),
            affiliation=data.affiliation.strip() if data.affiliation else None,
            primary_field=data.primary_field.strip() if data.primary_field else None,
            newsletter_subscribed=data.newsletter_subscribed if data.newsletter_subscribed is not None else True,
            email_verified=False,
        )
        await self._user_repo.add(new_user)

        default_vo = BackgroundProfileVO(primary_field=new_user.primary_field)
        await self._user_repo.upsert_profile(
            UserBackgroundProfile(
                user_id=new_user.id,
                profile_hash=default_vo.profile_hash(),
                primary_field=new_user.primary_field,
                affiliation=new_user.affiliation,
                onboarding_completed=False,
            )
        )

        raw_verify, verify_hash = self._tokens.generate_refresh_token()
        await self._user_repo.add_one_time_token(
            OneTimeToken(
                user_id=new_user.id,
                purpose="verify_email",
                token_hash=verify_hash,
                expires_at=datetime.utcnow() + timedelta(hours=24),
            )
        )
        await self._email.send_verification_email(new_user.email, raw_verify)
        return await self._issue_tokens(new_user, onboarding_completed=False)

    async def login(self, data: LoginRequest) -> AuthTokenResponse:
        clean_email = data.email.strip().lower()
        rate_key = f"auth:fail:{clean_email}"
        user = await self._user_repo.get_by_email(clean_email)

        if user and user.locked_until and user.locked_until > datetime.utcnow():
            raise AuthError("Account temporarily locked due to repeated failed logins. Try again later.", 429)

        verified = bool(
            user
            and user.hashed_password
            and await asyncio.to_thread(self._hasher.verify, data.password, user.hashed_password)
        )
        if not verified:
            attempts = await self._cache.incr(rate_key, ttl_seconds=settings.LOCKOUT_MINUTES * 60)
            if user:
                user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
                if user.failed_login_attempts >= settings.MAX_FAILED_LOGINS:
                    user.locked_until = datetime.utcnow() + timedelta(minutes=settings.LOCKOUT_MINUTES)
                await self._user_repo.update(user)
                await self._user_repo.session.commit()
            if attempts >= settings.MAX_FAILED_LOGINS:
                raise AuthError("Too many failed login attempts. Account locked temporarily.", 429)
            raise AuthError("Invalid email or password.", 401)

        # Transparent upgrade of legacy PBKDF2 hashes to Argon2id
        if self._hasher.needs_rehash(user.hashed_password):
            user.hashed_password = await asyncio.to_thread(self._hasher.hash, data.password)
        user.failed_login_attempts = 0
        user.locked_until = None
        await self._user_repo.update(user)
        await self._cache.delete(rate_key)

        profile = await self._user_repo.get_profile_by_user_id(user.id)
        return await self._issue_tokens(user, onboarding_completed=bool(profile and profile.onboarding_completed))

    async def refresh_session(self, raw_refresh_token: str) -> AuthTokenResponse:
        if not raw_refresh_token:
            raise AuthError("Refresh token is required.", 401)

        token_hash = self._tokens.hash_token(raw_refresh_token)
        stored = await self._user_repo.get_refresh_token_by_hash(token_hash)
        if not stored:
            raise AuthError("Invalid refresh token.", 401)

        # Reuse detection: revoking a previously rotated token compromises the whole family
        if stored.revoked:
            await self._user_repo.revoke_token_family(stored.family_id)
            await self._user_repo.session.commit()
            raise AuthError("Refresh token reuse detected. Session family revoked.", 401)

        if stored.expires_at < datetime.utcnow():
            stored.revoked = True
            await self._user_repo.session.commit()
            raise AuthError("Refresh token expired.", 401)

        stored.revoked = True
        user = await self._user_repo.get_by_id(stored.user_id)
        if not user:
            raise AuthError("User not found.", 401)
        profile = await self._user_repo.get_profile_by_user_id(user.id)
        return await self._issue_tokens(
            user,
            onboarding_completed=bool(profile and profile.onboarding_completed),
            family_id=stored.family_id,
        )

    async def logout(
        self,
        access_jti: Optional[str],
        raw_refresh_token: Optional[str],
        all_sessions: bool = False,
        user_id: Optional[str] = None,
    ) -> None:
        if access_jti:
            await self._cache.set(
                f"auth:revoked_jti:{access_jti}",
                "1",
                ttl_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
            )
        if all_sessions and user_id:
            await self._user_repo.revoke_all_user_refresh_tokens(user_id)
        elif raw_refresh_token:
            stored = await self._user_repo.get_refresh_token_by_hash(self._tokens.hash_token(raw_refresh_token))
            if stored:
                stored.revoked = True

    async def verify_email(self, raw_token: str) -> None:
        record = await self._user_repo.get_one_time_token(self._tokens.hash_token(raw_token), "verify_email")
        if not record or record.used or record.expires_at < datetime.utcnow():
            raise AuthError("Invalid or expired verification token.", 400)
        record.used = True
        user = await self._user_repo.get_by_id(record.user_id)
        if user:
            user.email_verified = True
            await self._user_repo.update(user)

    async def request_password_reset(self, email: str) -> Optional[str]:
        user = await self._user_repo.get_by_email(email.strip().lower())
        if not user:
            return None
        raw_token, token_hash = self._tokens.generate_refresh_token()
        await self._user_repo.add_one_time_token(
            OneTimeToken(
                user_id=user.id,
                purpose="reset_password",
                token_hash=token_hash,
                expires_at=datetime.utcnow() + timedelta(minutes=30),
            )
        )
        await self._email.send_password_reset_email(user.email, raw_token)
        return raw_token

    async def reset_password(self, raw_token: str, new_password: str) -> None:
        self._validate_password_strength(new_password)
        record = await self._user_repo.get_one_time_token(self._tokens.hash_token(raw_token), "reset_password")
        if not record or record.used or record.expires_at < datetime.utcnow():
            raise AuthError("Invalid or expired reset token.", 400)
        record.used = True
        user = await self._user_repo.get_by_id(record.user_id)
        if not user:
            raise AuthError("User not found.", 404)
        user.hashed_password = await asyncio.to_thread(self._hasher.hash, new_password)
        user.failed_login_attempts = 0
        user.locked_until = None
        await self._user_repo.update(user)
        await self._user_repo.revoke_all_user_refresh_tokens(user.id)

    async def oauth_login(
        self, provider: str, provider_user_id: str, email: str, name: Optional[str]
    ) -> AuthTokenResponse:
        clean_email = email.strip().lower()
        oauth = await self._user_repo.get_oauth_account(provider.lower(), provider_user_id)
        user: Optional[User] = None
        if oauth:
            user = await self._user_repo.get_by_id(oauth.user_id)
        else:
            user = await self._user_repo.get_by_email(clean_email)
            if not user:
                user = User(
                    id=str(uuid.uuid4()),
                    email=clean_email,
                    name=(name or clean_email.split("@")[0]).strip(),
                    email_verified=True,
                )
                await self._user_repo.add(user)
                default_vo = BackgroundProfileVO()
                await self._user_repo.upsert_profile(
                    UserBackgroundProfile(user_id=user.id, profile_hash=default_vo.profile_hash())
                )
            await self._user_repo.add_oauth_account(
                OAuthAccount(user_id=user.id, provider=provider.lower(), provider_user_id=provider_user_id)
            )
        profile = await self._user_repo.get_profile_by_user_id(user.id)
        return await self._issue_tokens(user, onboarding_completed=bool(profile and profile.onboarding_completed))
