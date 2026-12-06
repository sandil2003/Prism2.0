from __future__ import annotations

import uuid
from typing import List

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.database.models  # noqa: F401
from app.api.dependencies import get_cache, get_db_session
from app.core.config import settings
from app.core.cache import InMemoryCacheService
from app.core.security import PasswordHasher, TokenManager
from app.database.models.models import Paper, PaperChunk
from app.database.session import Base
from app.main import app
from app.repositories.user_repository import SqlAlchemyUserRepository
from app.schemas.auth_schemas import LoginRequest, SignupRequest
from app.services.auth_service import AuthError, AuthService, StubOAuthProvider
from app.services.retrieval.vector_retriever import VectorRetriever
from tests.support.builders import ApiAuthHelper, SyntheticPdfFactory


class ServiceCoverageHarness:
    """Encapsulates isolated SQLite session & TestClient lifecycle for service branch tests."""

    def __init__(self, session_maker: async_sessionmaker[AsyncSession], cache: InMemoryCacheService) -> None:
        self.session_maker = session_maker
        self.cache = cache


@pytest_asyncio.fixture
async def cov_ctx(monkeypatch):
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
    monkeypatch.setattr("app.api.routes.papers._spawn_pipeline_task", lambda job_id: None)

    client = TestClient(app)
    yield client, ServiceCoverageHarness(session_maker, cache)

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest.mark.unit
def test_bank_and_project_extended_crud_branches(cov_ctx):
    client, _ = cov_ctx
    auth = ApiAuthHelper(client)
    actor = auth.create_actor(prefix="cov")

    # Bank validation & rename branches
    bad_empty = client.post("/api/v1/bank/folders", headers=actor.headers, json={"name": "   ", "folder_type": "TOPIC"})
    assert bad_empty.status_code == 400

    bad_year_root = client.post("/api/v1/bank/folders", headers=actor.headers, json={"name": "2026", "folder_type": "YEAR"})
    assert bad_year_root.status_code == 400

    topic = client.post("/api/v1/bank/folders", headers=actor.headers, json={"name": "Robotics", "folder_type": "TOPIC"}).json()
    year = client.post(
        "/api/v1/bank/folders", headers=actor.headers, json={"name": "2025", "folder_type": "YEAR", "parent_id": topic["id"]}
    ).json()

    # Depth > 2 rejected
    deep = client.post(
        "/api/v1/bank/folders", headers=actor.headers, json={"name": "2026", "folder_type": "YEAR", "parent_id": year["id"]}
    )
    assert deep.status_code == 400

    # Rename Topic & Year
    ren = client.patch(f"/api/v1/bank/folders/{topic['id']}", headers=actor.headers, json={"name": "Autonomous Robotics"})
    assert ren.status_code == 200 and ren.json()["name"] == "Autonomous Robotics"

    # Upload paper, edit metadata, list unfiled, delete empty folder
    pdf = SyntheticPdfFactory.build(title="Robotics Control")
    up = client.post(
        "/api/v1/papers/upload",
        headers=actor.headers,
        data={"folder_id": year["id"]},
        files={"file": (pdf.filename, pdf.content, pdf.content_type)},
    )
    paper_id = up.json()["paper_id"]
    upd_meta = client.patch(
        f"/api/v1/papers/{paper_id}/metadata",
        headers=actor.headers,
        json={"title": "Updated Control Paper", "publication_year": 2025, "venue": "ICRA"},
    )
    assert upd_meta.status_code == 200 and upd_meta.json()["venue"] == "ICRA"

    # Move paper to unfiled & query unfiled search
    mv = client.patch(f"/api/v1/papers/{paper_id}/move", headers=actor.headers, json={"folder_id": None})
    assert mv.status_code == 200 and mv.json()["folder_id"] is None
    unfiled = client.get("/api/v1/bank/unfiled?search=Updated", headers=actor.headers)
    assert unfiled.status_code == 200 and len(unfiled.json()) == 1

    # Test sections, citations & folder papers routes
    assert client.get(f"/api/v1/papers/{paper_id}/sections", headers=actor.headers).status_code == 200
    assert client.get(f"/api/v1/papers/{paper_id}/citations", headers=actor.headers).status_code == 200
    assert client.get(f"/api/v1/bank/folders/{topic['id']}/papers", headers=actor.headers).status_code == 200

    # Delete now-empty year & topic folders cleanly
    del_yr = client.delete(f"/api/v1/bank/folders/{year['id']}", headers=actor.headers)
    assert del_yr.status_code == 200 and del_yr.json()["deleted"] is True
    del_tp = client.delete(f"/api/v1/bank/folders/{topic['id']}", headers=actor.headers)
    assert del_tp.status_code == 200 and del_tp.json()["deleted"] is True

    # Project full CRUD, archive filter, collections update/delete, tag update/delete, unlink
    proj = client.post("/api/v1/projects/", headers=actor.headers, json={"title": "Survey Alpha", "description": "D1"}).json()
    pid = proj["id"]
    upd_p = client.patch(f"/api/v1/projects/{pid}", headers=actor.headers, json={"title": "Survey Beta", "is_archived": True})
    assert upd_p.status_code == 200 and upd_p.json()["is_archived"] is True
    assert client.get("/api/v1/projects/?include_archived=false", headers=actor.headers).json() == []
    assert len(client.get("/api/v1/projects/?include_archived=true", headers=actor.headers).json()) == 1

    col1 = client.post(f"/api/v1/projects/{pid}/collections", headers=actor.headers, json={"name": "C1"}).json()
    upd_c = client.patch(
        f"/api/v1/projects/{pid}/collections/{col1['id']}", headers=actor.headers, json={"name": "C1 Renamed", "sort_order": 2}
    )
    assert upd_c.status_code == 200 and upd_c.json()["name"] == "C1 Renamed"

    tag = client.post("/api/v1/tags/", headers=actor.headers, json={"name": "Survey", "color": "#1EB36E"}).json()
    upd_tag = client.patch(f"/api/v1/tags/{tag['id']}", headers=actor.headers, json={"name": "SurveyCore", "color": "#248FAD"})
    assert upd_tag.status_code == 200 and upd_tag.json()["name"] == "SurveyCore"

    lnk = client.post(
        f"/api/v1/projects/{pid}/papers",
        headers=actor.headers,
        json={"paper_id": paper_id, "collection_id": col1["id"], "reading_status": "TO_READ", "priority": "LOW", "tag_ids": [tag["id"]]},
    )
    assert lnk.status_code == 201

    upd_lnk = client.patch(
        f"/api/v1/projects/{pid}/papers/{paper_id}",
        headers=actor.headers,
        json={"reading_status": "KEY_REF", "priority": "HIGH", "clear_collection": True},
    )
    assert upd_lnk.status_code == 200 and upd_lnk.json()["reading_status"] == "KEY_REF"

    assert client.delete(f"/api/v1/projects/{pid}/collections/{col1['id']}", headers=actor.headers).status_code == 204
    assert client.delete(f"/api/v1/projects/{pid}/papers/{paper_id}", headers=actor.headers).status_code == 204
    assert client.delete(f"/api/v1/tags/{tag['id']}", headers=actor.headers).status_code == 204
    assert client.delete(f"/api/v1/projects/{pid}", headers=actor.headers).status_code == 204
    assert client.delete(f"/api/v1/papers/{paper_id}", headers=actor.headers).status_code == 204


@pytest.mark.unit
@pytest.mark.asyncio
async def test_vector_retriever_and_auth_oauth_branches(cov_ctx, monkeypatch):
    client, harness = cov_ctx

    # 1. VectorRetriever full async retrieval + section filter + edge cases
    async with harness.session_maker() as db:
        paper = Paper(
            id="vec-paper-1",
            user_id="u-vec",
            title="Vector Test Paper",
            file_path="storage/vec.pdf",
            file_size_bytes=512,
        )
        db.add(paper)
        await db.flush()
        db.add_all(
            [
                PaperChunk(
                    id="c1",
                    paper_id="vec-paper-1",
                    chunk_index=0,
                    content="Transformer self attention equation",
                    embedding=[1.0, 0.0, 0.0],
                    metadata_info={"section_title": "Methodology"},
                ),
                PaperChunk(
                    id="c2",
                    paper_id="vec-paper-1",
                    chunk_index=1,
                    content="Experimental ablation metrics",
                    embedding=[0.0, 1.0, 0.0],
                    metadata_info={"section_title": "Experiments"},
                ),
            ]
        )
        await db.commit()

        retriever = VectorRetriever(db)
        # Mock embed_text to match dimension 3
        async def _fake_embed(_text: str) -> List[float]:
            return [0.95, 0.05, 0.0]

        retriever.provider.embed_text = _fake_embed  # type: ignore[method-assign]
        hits = await retriever.retrieve_relevant_chunks("vec-paper-1", "attention", top_k=1)
        assert len(hits) == 1 and hits[0].id == "c1"

        sec_hits = await retriever.retrieve_relevant_chunks("vec-paper-1", "metrics", top_k=2, section_filter="Experiments")
        assert len(sec_hits) == 1 and sec_hits[0].id == "c2"

        empty_hits = await retriever.retrieve_relevant_chunks("missing-paper", "query", top_k=2)
        assert empty_hits == []
        assert VectorRetriever._cosine_similarity([], [1.0]) == 0.0
        assert VectorRetriever._cosine_similarity([0.0, 0.0], [1.0, 0.0]) == 0.0

    # 2. AuthService OAuth + forgot_password + StubOAuthProvider
    monkeypatch.setattr(settings, "OAUTH_GOOGLE_CLIENT_ID", "test-google-client-id")
    async with harness.session_maker() as db:
        repo = SqlAlchemyUserRepository(db)
        svc = AuthService(repo, harness.cache, PasswordHasher(), TokenManager())
        oauth = StubOAuthProvider()
        url = oauth.get_authorization_url("google", "st123", "http://localhost:3000/cb")
        assert "google" in url
        with pytest.raises(AuthError):
            oauth.get_authorization_url("unknown", "st", "http://localhost:3000/cb")

        auth_res = await svc.oauth_login("github", "gh-uid-123", "gh_user@prism-test.local", "GitHub Researcher")
        assert auth_res.access_token
        auth_res2 = await svc.oauth_login("github", "gh-uid-123", "gh_user@prism-test.local", "GitHub Researcher")
        assert auth_res2.access_token
        await svc.request_password_reset(auth_res.user.email)
        await svc.request_password_reset("nonexistent@prism-test.local")
        await db.commit()

        # Trigger OAuth authorize HTTP endpoint + note search, PDF export, and delete branches
        assert client.get("/api/v1/auth/oauth/google").status_code == 200

        # Trigger note search, PDF export, and delete branches
        actor_headers = {"Authorization": f"Bearer {auth_res.access_token}"}
        pdf = SyntheticPdfFactory.build(title="Note Coverage Paper")
        up = client.post(
            "/api/v1/papers/upload",
            headers=actor_headers,
            files={"file": (pdf.filename, pdf.content, pdf.content_type)},
        )
        assert up.status_code == 201
        pid = up.json()["paper_id"]
        note_res = client.post(
            f"/api/v1/papers/{pid}/notes",
            headers=actor_headers,
            json={"title": "Coverage Note", "content_json": {"problem_statement": "Alpha token"}},
        )
        assert note_res.status_code == 201
        nid = note_res.json()["id"]
        assert client.get("/api/v1/notes/search?q=Alpha", headers=actor_headers).status_code == 200
        pdf_exp = client.get(f"/api/v1/notes/{nid}/export?format=pdf", headers=actor_headers)
        assert pdf_exp.status_code == 200 and pdf_exp.content.startswith(b"%PDF-")
        assert client.delete(f"/api/v1/notes/{nid}", headers=actor_headers).status_code == 204
        await db.commit()
