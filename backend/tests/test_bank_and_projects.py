import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.database.models  # noqa: F401
from app.api.dependencies import get_cache, get_db_session
from app.core.cache import InMemoryCacheService
from app.database.session import Base
from app.main import app


@pytest_asyncio.fixture
async def authed_client():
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
    reg = client.post(
        "/api/v1/auth/signup",
        json={"name": "Researcher", "email": "res@lab.org", "password": "Password123!"},
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    yield client, headers

    app.dependency_overrides.clear()
    await engine.dispose()


def test_manual_paper_bank_and_zero_system_involvement(authed_client):
    client, headers = authed_client

    # Zero system involvement: newly registered user starts with 0 folders
    tree0 = client.get("/api/v1/bank/folders", headers=headers).json()
    assert tree0["topics"] == []
    assert tree0["unfiled_count"] == 0

    # Uploading a paper without folder_id keeps it Unfiled and NEVER auto-creates folders (US-5)
    up_unfiled = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("vision_2026.pdf", b"%PDF-1.4 unfiled test", "application/pdf")},
    )
    assert up_unfiled.status_code == 201
    paper1_id = up_unfiled.json()["paper_id"]
    tree_after = client.get("/api/v1/bank/folders", headers=headers).json()
    assert tree_after["topics"] == []
    assert tree_after["unfiled_count"] == 1

    # Manually create Topic -> Year folders
    cv = client.post(
        "/api/v1/bank/folders",
        headers=headers,
        json={"name": "Computer Vision", "folder_type": "TOPIC"},
    )
    assert cv.status_code == 201
    cv_id = cv.json()["id"]

    # Reject invalid year format and depth > 2
    bad_yr = client.post(
        "/api/v1/bank/folders",
        headers=headers,
        json={"name": "not-a-year", "folder_type": "YEAR", "parent_id": cv_id},
    )
    assert bad_yr.status_code == 400

    yr_2026 = client.post(
        "/api/v1/bank/folders",
        headers=headers,
        json={"name": "2026", "folder_type": "YEAR", "parent_id": cv_id},
    )
    assert yr_2026.status_code == 201
    yr_2026_id = yr_2026.json()["id"]

    # Depth > 2 rejected
    too_deep = client.post(
        "/api/v1/bank/folders",
        headers=headers,
        json={"name": "2025", "folder_type": "YEAR", "parent_id": yr_2026_id},
    )
    assert too_deep.status_code == 400

    # Manually move paper into Computer Vision -> 2026
    mv = client.patch(f"/api/v1/papers/{paper1_id}/move", headers=headers, json={"folder_id": yr_2026_id})
    assert mv.status_code == 200
    assert mv.json()["folder_id"] == yr_2026_id

    # Clicking 2026 displays only papers inside 2026 (US-2)
    yr_papers = client.get(f"/api/v1/bank/folders/{yr_2026_id}/papers", headers=headers).json()
    assert len(yr_papers) == 1
    assert yr_papers[0]["id"] == paper1_id

    # Safe folder deletion check mode warns before deleting non-empty folder
    chk = client.delete(f"/api/v1/bank/folders/{yr_2026_id}?mode=check", headers=headers).json()
    assert chk["deleted"] is False
    assert chk["papers_affected"] == 1

    # Move to unfiled and delete cleanly
    mv_del = client.delete(f"/api/v1/bank/folders/{yr_2026_id}?mode=move_to_unfiled", headers=headers).json()
    assert mv_del["deleted"] is True
    assert client.get("/api/v1/bank/unfiled", headers=headers).json()[0]["id"] == paper1_id


def test_zotero_research_projects_no_duplication_and_citation_export(authed_client):
    client, headers = authed_client

    # Upload 1 paper into Bank
    up = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("transformer_paper.pdf", b"%PDF-1.4 attention test", "application/pdf")},
    )
    paper_id = up.json()["paper_id"]
    client.patch(
        f"/api/v1/papers/{paper_id}/metadata",
        headers=headers,
        json={
            "title": "Attention Is All You Need",
            "authors": ["Ashish Vaswani", "Noam Shazeer"],
            "publication_year": 2017,
            "venue": "NeurIPS",
            "doi": "10.48550/arXiv.1706.03762",
        },
    )

    # Create 2 projects and link the SAME paper to both (many-to-many Zotero model)
    p1 = client.post("/api/v1/projects/", headers=headers, json={"title": "LLM Survey"}).json()
    p2 = client.post("/api/v1/projects/", headers=headers, json={"title": "Sequence Models"}).json()

    col = client.post(
        f"/api/v1/projects/{p1['id']}/collections",
        headers=headers,
        json={"name": "Foundations"},
    ).json()
    tag = client.post("/api/v1/tags/", headers=headers, json={"name": "Must Read", "color": "#EF4444"}).json()

    lnk1 = client.post(
        f"/api/v1/projects/{p1['id']}/papers",
        headers=headers,
        json={
            "paper_id": paper_id,
            "collection_id": col["id"],
            "reading_status": "KEY_REF",
            "priority": "HIGH",
            "tag_ids": [tag["id"]],
        },
    )
    assert lnk1.status_code == 201
    assert lnk1.json()["tags"][0]["name"] == "Must Read"

    # Linking same paper twice to same project blocked (409)
    dup_link = client.post(
        f"/api/v1/projects/{p1['id']}/papers",
        headers=headers,
        json={"paper_id": paper_id},
    )
    assert dup_link.status_code == 409

    # Link to second project succeeds without duplicating Bank papers
    assert client.post(f"/api/v1/projects/{p2['id']}/papers", headers=headers, json={"paper_id": paper_id}).status_code == 201
    assert len(client.get("/api/v1/papers/", headers=headers).json()) == 1

    # Export BibTeX & RIS
    bib = client.get(f"/api/v1/projects/{p1['id']}/export?format=bibtex", headers=headers)
    assert bib.status_code == 200
    assert "@inproceedings{" in bib.text
    assert "Attention Is All You Need" in bib.text

    ris = client.get(f"/api/v1/projects/{p1['id']}/export?format=ris", headers=headers)
    assert ris.status_code == 200
    assert "TY  - CONF" in ris.text
    assert "ER  - " in ris.text

    # Deleting a project NEVER deletes the paper from the Paper Bank
    assert client.delete(f"/api/v1/projects/{p1['id']}", headers=headers).status_code == 204
    assert client.get(f"/api/v1/papers/{paper_id}", headers=headers).status_code == 200
