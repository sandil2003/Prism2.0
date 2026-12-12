from abc import abstractmethod
from typing import List, Optional

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database.models.auth_models import UserApiKey
from app.repositories.base_repository import IRepository, SqlAlchemyBaseRepository


class IUserApiKeyRepository(IRepository[UserApiKey]):
    """Data access contract for user-owned encrypted LLM API keys."""

    @abstractmethod
    async def list_by_user(self, user_id: str) -> List[UserApiKey]:
        pass

    @abstractmethod
    async def get_by_user_and_provider(self, user_id: str, provider: str) -> Optional[UserApiKey]:
        pass

    @abstractmethod
    async def get_active_by_user(self, user_id: str) -> Optional[UserApiKey]:
        pass

    @abstractmethod
    async def deactivate_all_for_user(self, user_id: str) -> None:
        pass

    @abstractmethod
    async def delete_by_user_and_provider(self, user_id: str, provider: str) -> bool:
        pass


class SqlAlchemyUserApiKeyRepository(SqlAlchemyBaseRepository[UserApiKey], IUserApiKeyRepository):
    """SQLAlchemy implementation of IUserApiKeyRepository."""

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session, UserApiKey)

    async def list_by_user(self, user_id: str) -> List[UserApiKey]:
        stmt = (
            select(UserApiKey)
            .where(UserApiKey.user_id == user_id)
            .order_by(UserApiKey.provider.asc())
        )
        res = await self._session.execute(stmt)
        return list(res.scalars().all())

    async def get_by_user_and_provider(self, user_id: str, provider: str) -> Optional[UserApiKey]:
        stmt = select(UserApiKey).where(
            UserApiKey.user_id == user_id,
            UserApiKey.provider == provider.strip().lower(),
        )
        res = await self._session.execute(stmt)
        return res.scalar_one_or_none()

    async def get_active_by_user(self, user_id: str) -> Optional[UserApiKey]:
        stmt = select(UserApiKey).where(
            UserApiKey.user_id == user_id,
            UserApiKey.is_active == True,  # noqa: E712
        )
        res = await self._session.execute(stmt)
        return res.scalar_one_or_none()

    async def deactivate_all_for_user(self, user_id: str) -> None:
        stmt = (
            update(UserApiKey)
            .where(UserApiKey.user_id == user_id, UserApiKey.is_active == True)  # noqa: E712
            .values(is_active=False)
        )
        await self._session.execute(stmt)
        await self._session.flush()

    async def delete_by_user_and_provider(self, user_id: str, provider: str) -> bool:
        existing = await self.get_by_user_and_provider(user_id, provider)
        if not existing:
            return False
        await self._session.delete(existing)
        await self._session.flush()
        return True
