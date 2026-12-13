"""Shared regression test fixtures for Prism 2.0 backend tests."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Tuple

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# Ensure backend package (`app.*`) is importable whether pytest runs from repo root or backend/.
REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Keep the regression suite hermetic even when .env is configured for live Gemini testing.
os.environ["LLM_PROVIDER"] = "mock"
os.environ["LLM_FAST_PROVIDER"] = "mock"
os.environ["LLM_API_KEY"] = "mock_key"
os.environ["EMBEDDING_PROVIDER"] = "mock"
os.environ["PLANNER_EXTERNAL_SEARCH_ENABLED"] = "false"
os.environ["PLANNER_WEB_SEARCH_ENABLED"] = "false"

import app.database.models  # noqa: E402, F401 - register all ORM models before create_all
from app.api.dependencies import (  # noqa: E402
    get_cache,
    get_db_session,
    get_file_storage_service,
)
from app.core.cache import InMemoryCacheService  # noqa: E402
from app.database.session import Base  # noqa: E402
from app.main import app  # noqa: E402
from app.services.storage.file_storage_service import LocalDiskFileStorageService  # noqa: E402


@pytest_asyncio.fixture
async def api_ctx(tmp_path: Path):
    """Isolated FastAPI TestClient backed by in-memory SQLite, in-memory cache, and temp file storage."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    cache = InMemoryCacheService()
    storage = LocalDiskFileStorageService(base_storage_dir=str(tmp_path / "storage"))

    async def override_db():
        async with session_maker() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db_session] = override_db
    app.dependency_overrides[get_cache] = lambda: cache
    app.dependency_overrides[get_file_storage_service] = lambda: storage

    client = TestClient(app)
    yield client, session_maker, cache, storage

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.fixture
def register_user(api_ctx) -> Callable[[str, str, str], Tuple[Dict[str, Any], Dict[str, str]]]:
    """Helper factory to register a user and return (signup_payload, auth_headers)."""
    client, _, _, _ = api_ctx

    def _register(
        email: str = "researcher@prism.test",
        password: str = "Password123!",
        name: str = "Prism Researcher",
    ) -> Tuple[Dict[str, Any], Dict[str, str]]:
        resp = client.post(
            "/api/v1/auth/signup",
            json={"name": name, "email": email, "password": password},
        )
        assert resp.status_code == 201, f"Signup failed: {resp.status_code} {resp.text}"
        payload = resp.json()
        headers = {"Authorization": f"Bearer {payload['access_token']}"}
        return payload, headers

    return _register


@pytest.fixture
def make_pdf_bytes() -> Callable[[str], bytes]:
    """Generate distinct minimal valid %PDF- byte payloads for upload regression tests."""

    def _build(body: str = "Prism 2.0 regression paper content") -> bytes:
        return f"%PDF-1.4\n% {body}\n%%EOF\n".encode("utf-8")

    return _build
