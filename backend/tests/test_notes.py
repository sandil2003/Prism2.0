import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

import app.database.models  # noqa: F401
from app.api.dependencies import get_cache, get_db_session
from app.core.cache import InMemoryCacheService
from app.database.models.models import PaperSection
from app.database.session import Base
from app.main import app


@pytest_asyncio.fixture
async def notes_ctx():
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
    reg = client.post("/api/v1/auth/signup", json={"name": "NoteUser", "email": "notes@lab.org", "password": "Password123!"})
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    yield client, headers, session_maker
    app.dependency_overrides.clear()
    await engine.dispose()


@pytest_asyncio.fixture
async def seeded_paper_and_section(notes_ctx):
    client, headers, session_maker = notes_ctx
    up = client.post("/api/v1/papers/upload", headers=headers, files={"file": ("notes_paper.pdf", b"%PDF-1.4 note test", "application/pdf")})
    paper_id = up.json()["paper_id"]

    async with session_maker() as session:
        sec = PaperSection(
            paper_id=paper_id,
            section_number="2",
            title="Methodology",
            level=1,
            order_index=0,
            start_page=2,
            end_page=4,
            raw_content="Method details",
        )
        session.add(sec)
        await session.commit()
        section_id = sec.id

    proj = client.post("/api/v1/projects/", headers=headers, json={"title": "Thesis Lit Review"}).json()
    return client, headers, paper_id, section_id, proj["id"]


def test_presets_custom_template_snapshot_and_optimistic_notes(seeded_paper_and_section):
    client, headers, paper_id, section_id, project_id = seeded_paper_and_section

    # 1. Built-in 4 presets exist, with 7-section Standard Academic Summary as default
    templates = client.get("/api/v1/note-templates", headers=headers).json()
    assert len(templates) == 4
    default_tpl = next(t for t in templates if t["is_default"])
    assert default_tpl["name"] == "Standard Academic Summary"
    assert len(default_tpl["fields_schema"]) == 7

    # 2. Create custom template, create a note anchored to section & project, then edit template
    custom = client.post(
        "/api/v1/note-templates",
        headers=headers,
        json={
            "name": "Lab Quick Card",
            "fields_schema": [
                {"field_id": "idea", "label": "Core Idea", "field_type": "markdown", "required": True},
                {"field_id": "equation", "label": "Key Equation", "field_type": "markdown", "required": False},
            ],
        },
    ).json()

    note = client.post(
        f"/api/v1/papers/{paper_id}/notes",
        headers=headers,
        json={
            "template_id": custom["id"],
            "section_id": section_id,
            "project_id": project_id,
            "title": "Method Breakdown",
            "content_json": {"idea": "Uses residual skip connections", "equation": "$$y = F(x) + x$$"},
        },
    )
    assert note.status_code == 201
    note_data = note.json()
    assert note_data["revision"] == 1
    assert note_data["section_id"] == section_id
    assert note_data["project_id"] == project_id

    # Update custom template schema -> version bumps to 2, existing note retains version 1 snapshot
    upd_tpl = client.patch(
        f"/api/v1/note-templates/{custom['id']}",
        headers=headers,
        json={
            "fields_schema": [
                {"field_id": "different_field", "label": "Changed", "field_type": "markdown", "required": True}
            ]
        },
    ).json()
    assert upd_tpl["version"] == 2
    listed = client.get(f"/api/v1/papers/{paper_id}/notes?project_id={project_id}", headers=headers).json()
    assert listed[0]["template_version"] == 1
    assert [f["field_id"] for f in listed[0]["template_snapshot"]] == ["idea", "equation"]

    # 3. Optimistic revision check (valid bump -> rev 2; stale rev 1 -> 409 Conflict)
    ok_upd = client.patch(
        f"/api/v1/notes/{note_data['id']}",
        headers=headers,
        json={"expected_revision": 1, "content_json": {"idea": "Updated residual intuition", "equation": "$$y = F(x) + x$$"}},
    )
    assert ok_upd.status_code == 200
    assert ok_upd.json()["revision"] == 2

    stale_upd = client.patch(
        f"/api/v1/notes/{note_data['id']}",
        headers=headers,
        json={"expected_revision": 1, "title": "Stale Overwrite"},
    )
    assert stale_upd.status_code == 409

    # 4. Full-text search & Markdown/PDF export
    found = client.get("/api/v1/notes/search?q=residual", headers=headers).json()
    assert len(found) == 1

    md_exp = client.get(f"/api/v1/notes/{note_data['id']}/export?format=md", headers=headers)
    assert md_exp.status_code == 200
    assert "Updated residual intuition" in md_exp.text
