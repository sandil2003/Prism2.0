from typing import Any, AsyncGenerator, Dict, List, Tuple
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.core.config import settings


def _normalize_async_database_url(database_url: str) -> str:
    """
    Normalize raw Neon/Postgres URLs (e.g. `postgresql://...?sslmode=require&channel_binding=require`)
    into an asyncpg-compatible SQLAlchemy URL (`postgresql+asyncpg://...?ssl=require`).
    """
    url = (database_url or "").strip()
    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://"):]

    if not url.startswith("postgresql+asyncpg://"):
        return url

    parts = urlsplit(url)
    if not parts.query:
        return url

    cleaned_params: List[Tuple[str, str]] = []
    has_ssl = False
    ssl_value: str | None = None

    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        lower_key = key.lower()
        if lower_key == "channel_binding":
            # asyncpg does not accept channel_binding as a connect() keyword argument
            continue
        if lower_key == "sslmode":
            mode = value.strip().lower()
            if mode in ("require", "verify-ca", "verify-full", "prefer"):
                ssl_value = "require"
            elif mode == "disable":
                ssl_value = "disable"
            continue
        if lower_key == "ssl":
            has_ssl = True
        cleaned_params.append((key, value))

    if ssl_value and not has_ssl:
        cleaned_params.append(("ssl", ssl_value))

    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(cleaned_params), parts.fragment))


def _build_engine_kwargs(database_url: str) -> Dict[str, Any]:
    normalized_url = _normalize_async_database_url(database_url)
    kwargs: Dict[str, Any] = {
        "echo": False,
        "future": True,
        "pool_pre_ping": True,
    }
    if normalized_url.startswith("postgresql+asyncpg://"):
        # Disable asyncpg prepared statement cache for Neon PgBouncer (-pooler) compatibility
        # and bound pool size / recycle window for 512 MB containers + 5-min Neon auto-suspend.
        kwargs["connect_args"] = {"statement_cache_size": 0}
        kwargs["pool_size"] = 3
        kwargs["max_overflow"] = 5
        kwargs["pool_recycle"] = 240
    return kwargs


_resolved_database_url = _normalize_async_database_url(settings.DATABASE_URL)
engine = create_async_engine(_resolved_database_url, **_build_engine_kwargs(_resolved_database_url))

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
