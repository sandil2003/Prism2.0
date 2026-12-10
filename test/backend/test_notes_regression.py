"""Regression tests for Structured Paper Notes, Template Snapshots & Optimistic Locking."""

from __future__ import annotations

import asyncio

import pytest

from app.database.models.models import PaperSection

pytestmark = pytest.mark.regression


def test_structured_notes_presets_snapshots_optimistic_locking_and_export_regression(
    api_ctx, register_user, make_pdf_bytes
):
    client, session_maker, _, _ = api_ctx
    _, headers = register_user(email="notes@prism.test")

    up = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("notes_paper.pdf", make_pdf_bytes("structured notes test"), "application/pdf")},
    )
    assert up.status_code == 201
    paper_id = up.json()["paper_id"]

    async def _seed_section() -> str:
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
            return sec.id

    section_id = asyncio.run(_seed_section())
    project_id = client.post("/api/v1/projects/", headers=headers, json={"title": "Thesis Review"}).json()["id"]

    # 1. Built-in 4 presets with 7-section Standard Academic Summary default
    templates = client.get("/api/v1/note-templates", headers=headers).json()
    assert len(templates) == 4
    default_tpl = next(t for t in templates if t["is_default"])
    assert default_tpl["name"] == "Standard Academic Summary"
    assert len(default_tpl["fields_schema"]) == 7

    # 2. Custom template + note anchored to section & project preserves v1 snapshot after template edit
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

    created = client.post(
        f"/api/v1/papers/{paper_id}/notes",
        headers=headers,
        json={
            "template_id": custom["id"],
            "section_id": section_id,
            "project_id": project_id,
            "title": "Method Breakdown",
            "content_json": {"idea": "Residual skip connections", "equation": "$$y = F(x) + x$$"},
        },
    )
    assert created.status_code == 201
    note = created.json()
    assert note["revision"] == 1
    assert note["section_id"] == section_id
    assert note["project_id"] == project_id

    upd_tpl = client.patch(
        f"/api/v1/note-templates/{custom['id']}",
        headers=headers,
        json={"fields_schema": [{"field_id": "changed", "label": "Changed", "field_type": "markdown", "required": True}]},
    ).json()
    assert upd_tpl["version"] == 2

    listed = client.get(f"/api/v1/papers/{paper_id}/notes?project_id={project_id}", headers=headers).json()
    assert listed[0]["template_version"] == 1
    assert [f["field_id"] for f in listed[0]["template_snapshot"]] == ["idea", "equation"]

    # 3. Optimistic locking: valid expected_revision bumps to 2, stale revision returns 409 Conflict
    updated = client.patch(
        f"/api/v1/notes/{note['id']}",
        headers=headers,
        json={"title": "Method Breakdown v2", "expected_revision": 1},
    )
    assert updated.status_code == 200
    assert updated.json()["revision"] == 2

    stale = client.patch(
        f"/api/v1/notes/{note['id']}",
        headers=headers,
        json={"title": "Stale Edit", "expected_revision": 1},
    )
    assert stale.status_code == 409

    # 4. Search & Markdown export
    hits = client.get("/api/v1/notes/search?q=Residual", headers=headers).json()
    assert any(h["id"] == note["id"] for h in hits)

    md_exp = client.get(f"/api/v1/notes/{note['id']}/export?format=md", headers=headers)
    assert md_exp.status_code == 200
    assert "Method Breakdown v2" in md_exp.text
