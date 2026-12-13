from typing import Any, AsyncGenerator, Dict
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.core.config import settings


def _build_engine_kwargs(database_url: str) -> Dict[str, Any]:
    kwargs: Dict[str, Any] = {
        "echo": False,
        "future": True,
        "pool_pre_ping": True,
    }
    if database_url.startswith("postgresql+asyncpg://"):
        # Disable asyncpg prepared statement cache for Neon PgBouncer (-pooler) compatibility
        # and bound pool size / recycle window for 512 MB containers + 5-min Neon auto-suspend.
        kwargs["connect_args"] = {"statement_cache_size": 0}
        kwargs["pool_size"] = 3
        kwargs["max_overflow"] = 5
        kwargs["pool_recycle"] = 240
    return kwargs


engine = create_async_engine(settings.DATABASE_URL, **_build_engine_kwargs(settings.DATABASE_URL))

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

Base = declarative_base()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


def build_session_maker_from_session(db: AsyncSession) -> async_sessionmaker[AsyncSession]:
    """Build an async_sessionmaker targeting the same AsyncEngine as an existing AsyncSession."""
    if isinstance(db, AsyncSession):
        bind = db.bind
        if isinstance(bind, AsyncEngine):
            return async_sessionmaker(bind=bind, class_=AsyncSession, expire_on_commit=False, autoflush=False)
        if isinstance(bind, Engine):
            return async_sessionmaker(
                bind=AsyncEngine(bind), class_=AsyncSession, expire_on_commit=False, autoflush=False
            )
    return AsyncSessionLocal
