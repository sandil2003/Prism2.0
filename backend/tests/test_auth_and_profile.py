import hashlib
import secrets
import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.database.models  # noqa: F401
from app.api.dependencies import get_cache, get_db_session
from app.core.cache import InMemoryCacheService
from app.core.security import PasswordHasher
from app.database.models.models import Paper, User
from app.database.session import Base
from app.main import app


@pytest_asyncio.fixture
async def client_ctx():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    cache = InMemoryCacheService()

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

    client = TestClient(app)
    yield client, session_maker, cache

    app.dependency_overrides.clear()
    await engine.dispose()


def test_argon2id_and_legacy_pbkdf2_migration():
    hasher = PasswordHasher()
    argon_hash = hasher.hash("StrongPass123!")
    assert argon_hash.startswith("$argon2")
    assert hasher.verify("StrongPass123!", argon_hash)
    assert not hasher.verify("WrongPass123!", argon_hash)
    assert not hasher.needs_rehash(argon_hash)

    salt = secrets.token_hex(16)
    legacy_key = hashlib.pbkdf2_hmac("sha256", b"LegacyPass123", salt.encode(), 100000).hex()
    legacy_hash = f"{salt}${legacy_key}"
    assert hasher.verify("LegacyPass123", legacy_hash)
    assert hasher.needs_rehash(legacy_hash)


def test_auth_lifecycle_lockout_and_tenant_isolation(client_ctx):
    client, _, _ = client_ctx

    # 1. Signup User A
    resp = client.post(
        "/api/v1/auth/signup",
        json={"name": "Alice", "email": "alice@example.com", "password": "Password123!"},
    )
    assert resp.status_code == 201
    data_a = resp.json()
    token_a = data_a["access_token"]
    refresh_a = data_a["refresh_token"]
    assert data_a["user"]["onboarding_completed"] is False

    # 2. Refresh rotation & reuse detection
    rot = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_a})
    assert rot.status_code == 200
    refresh_a2 = rot.json()["refresh_token"]
    assert refresh_a2 != refresh_a

    # Reusing already-rotated refresh_a revokes the family
    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_a})
    assert reuse.status_code == 401
    revoked_next = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_a2})
    assert revoked_next.status_code == 401

    # 3. Logout revokes access JWT immediately
    logout_resp = client.post("/api/v1/auth/logout", headers={"Authorization": f"Bearer {token_a}"})
    assert logout_resp.status_code == 204
    me_after = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a}"})
    assert me_after.status_code == 401

    # 4. Lockout after 5 failed logins
    for _ in range(5):
        bad = client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "WrongPassword1"})
        assert bad.status_code in (401, 429)
    locked = client.post("/api/v1/auth/login", json={"email": "alice@example.com", "password": "Password123!"})
    assert locked.status_code == 429

    # 5. Unauthenticated protected route returns 401
    assert client.get("/api/v1/papers/").status_code == 401


def test_onboarding_profile_hash_and_cross_tenant_isolation(client_ctx):
    client, session_maker, _ = client_ctx

    u1 = client.post("/api/v1/auth/signup", json={"name": "U1", "email": "u1@test.com", "password": "Password123!"}).json()
    u2 = client.post("/api/v1/auth/signup", json={"name": "U2", "email": "u2@test.com", "password": "Password123!"}).json()
    h1 = {"Authorization": f"Bearer {u1['access_token']}"}
    h2 = {"Authorization": f"Bearer {u2['access_token']}"}

    # Onboarding calibration
    ob1 = client.post(
        "/api/v1/profile/onboarding",
        headers=h1,
        json={
            "academic_level": "Undergraduate",
            "domain_familiarity": "Beginner",
            "math_comfort_level": "Conceptual",
            "preferred_explanation_style": "Intuitive",
        },
    )
    assert ob1.status_code == 200
    assert ob1.json()["onboarding_completed"] is True
    hash_undergrad = ob1.json()["profile_hash"]

    ob2 = client.put(
        "/api/v1/profile/background",
        headers=h1,
        json={"academic_level": "PhD", "math_comfort_level": "Formal"},
    )
    assert ob2.status_code == 200
    hash_phd = ob2.json()["profile_hash"]
    assert hash_phd != hash_undergrad

    # Upload paper as U1 and verify U2 cannot read it
    up = client.post(
        "/api/v1/papers/upload",
        headers=h1,
        files={"file": ("sample.pdf", b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF", "application/pdf")},
    )
    assert up.status_code == 201
    paper_id = up.json()["paper_id"]

    assert client.get(f"/api/v1/papers/{paper_id}", headers=h1).status_code == 200
    assert client.get(f"/api/v1/papers/{paper_id}", headers=h2).status_code == 404
