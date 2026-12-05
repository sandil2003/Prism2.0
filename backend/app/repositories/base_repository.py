from abc import ABC, abstractmethod
from typing import Generic, TypeVar, Type, Optional, Sequence
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

T = TypeVar("T")


class IRepository(Generic[T], ABC):
    """Generic repository interface defining standard CRUD operations."""

    @abstractmethod
    async def get_by_id(self, entity_id: str) -> Optional[T]:
        """Fetch entity by its unique identifier."""
        pass

    @abstractmethod
    async def list_all(self) -> Sequence[T]:
        """Retrieve all entities."""
        pass

    @abstractmethod
    async def add(self, entity: T) -> T:
        """Persist a new entity instance."""
        pass

    @abstractmethod
    async def update(self, entity: T) -> T:
        """Update an existing entity."""
        pass

    @abstractmethod
    async def delete(self, entity_id: str) -> bool:
        """Delete an entity by its identifier."""
        pass


class SqlAlchemyBaseRepository(IRepository[T]):
    """Generic SQLAlchemy implementation of IRepository."""

    def __init__(self, session: AsyncSession, model_class: Type[T]):
        self._session = session
        self._model_class = model_class

    @property
    def session(self) -> AsyncSession:
        return self._session

    async def get_by_id(self, entity_id: str) -> Optional[T]:
        stmt = select(self._model_class).where(getattr(self._model_class, "id") == entity_id)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_all(self) -> Sequence[T]:
        stmt = select(self._model_class)
        result = await self._session.execute(stmt)
        return result.scalars().all()

    async def add(self, entity: T) -> T:
        self._session.add(entity)
        await self._session.flush()
        return entity

    async def update(self, entity: T) -> T:
        await self._session.flush()
        return entity

    async def delete(self, entity_id: str) -> bool:
        entity = await self.get_by_id(entity_id)
        if entity:
            await self._session.delete(entity)
            await self._session.flush()
            return True
        return False
