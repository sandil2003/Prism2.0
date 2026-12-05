from abc import abstractmethod
from typing import Optional
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database.models.models import User
from app.database.models.auth_models import (
    UserBackgroundProfile,
    RefreshToken,
    OAuthAccount,
    OneTimeToken,
)
from app.repositories.base_repository import IRepository, SqlAlchemyBaseRepository


class IUserRepository(IRepository[User]):
    """Data access contract for users, background profiles, tokens, and OAuth links."""

    @abstractmethod
    async def get_by_email(self, email: str) -> Optional[User]:
        pass

    @abstractmethod
    async def get_profile_by_user_id(self, user_id: str) -> Optional[UserBackgroundProfile]:
        pass

    @abstractmethod
    async def upsert_profile(self, profile: UserBackgroundProfile) -> UserBackgroundProfile:
        pass

    @abstractmethod
    async def add_refresh_token(self, token: RefreshToken) -> RefreshToken:
        pass

    @abstractmethod
    async def get_refresh_token_by_hash(self, token_hash: str) -> Optional[RefreshToken]:
        pass

    @abstractmethod
    async def revoke_token_family(self, family_id: str) -> None:
        pass

    @abstractmethod
    async def revoke_all_user_refresh_tokens(self, user_id: str) -> None:
        pass

    @abstractmethod
    async def add_one_time_token(self, token: OneTimeToken) -> OneTimeToken:
        pass

    @abstractmethod
    async def get_one_time_token(self, token_hash: str, purpose: str) -> Optional[OneTimeToken]:
        pass

    @abstractmethod
    async def get_oauth_account(self, provider: str, provider_user_id: str) -> Optional[OAuthAccount]:
        pass

    @abstractmethod
    async def add_oauth_account(self, oauth_account: OAuthAccount) -> OAuthAccount:
        pass


class SqlAlchemyUserRepository(SqlAlchemyBaseRepository[User], IUserRepository):
    """SQLAlchemy implementation of IUserRepository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, User)

    async def get_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).where(User.email == email.strip().lower())
        res = await self._session.execute(stmt)
        return res.scalar_one_or_none()

    async def get_profile_by_user_id(self, user_id: str) -> Optional[UserBackgroundProfile]:
        stmt = select(UserBackgroundProfile).where(UserBackgroundProfile.user_id == user_id)
        res = await self._session.execute(stmt)
        return res.scalar_one_or_none()

    async def upsert_profile(self, profile: UserBackgroundProfile) -> UserBackgroundProfile:
        self._session.add(profile)
        await self._session.flush()
        return profile

    async def add_refresh_token(self, token: RefreshToken) -> RefreshToken:
        self._session.add(token)
        await self._session.flush()
        return token

    async def get_refresh_token_by_hash(self, token_hash: str) -> Optional[RefreshToken]:
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        res = await self._session.execute(stmt)
        return res.scalar_one_or_none()

    async def revoke_token_family(self, family_id: str) -> None:
        stmt = update(RefreshToken).where(RefreshToken.family_id == family_id).values(revoked=True)
        await self._session.execute(stmt)
        await self._session.flush()

    async def revoke_all_user_refresh_tokens(self, user_id: str) -> None:
        stmt = update(RefreshToken).where(RefreshToken.user_id == user_id).values(revoked=True)
        await self._session.execute(stmt)
        await self._session.flush()

    async def add_one_time_token(self, token: OneTimeToken) -> OneTimeToken:
        self._session.add(token)
        await self._session.flush()
        return token

    async def get_one_time_token(self, token_hash: str, purpose: str) -> Optional[OneTimeToken]:
        stmt = select(OneTimeToken).where(
            OneTimeToken.token_hash == token_hash,
            OneTimeToken.purpose == purpose,
        )
        res = await self._session.execute(stmt)
        return res.scalar_one_or_none()

    async def get_oauth_account(self, provider: str, provider_user_id: str) -> Optional[OAuthAccount]:
        stmt = select(OAuthAccount).where(
            OAuthAccount.provider == provider,
            OAuthAccount.provider_user_id == provider_user_id,
        )
        res = await self._session.execute(stmt)
        return res.scalar_one_or_none()

    async def add_oauth_account(self, oauth_account: OAuthAccount) -> OAuthAccount:
        self._session.add(oauth_account)
        await self._session.flush()
        return oauth_account
