"""Regression tests for Manual Paper Bank (Topic -> Year) and Zotero-Style Research Projects."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.regression


def test_paper_bank_zero_system_involvement_and_safe_delete_regression(api_ctx, register_user, make_pdf_bytes):
    client, _, _, _ = api_ctx
    _, headers = register_user(email="bank@prism.test")

    # Zero system involvement: new user starts with 0 folders
    tree0 = client.get("/api/v1/bank/folders", headers=headers).json()
    assert tree0["topics"] == []
    assert tree0["unfiled_count"] == 0

    # Uploading without folder_id stays Unfiled and NEVER auto-creates folders
    up = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("vision_2026.pdf", make_pdf_bytes("bank unfiled test"), "application/pdf")},
    )
    assert up.status_code == 201
    paper_id = up.json()["paper_id"]
    tree_after = client.get("/api/v1/bank/folders", headers=headers).json()
    assert tree_after["topics"] == []
    assert tree_after["unfiled_count"] == 1

    # Manual Topic -> Year folder hierarchy rules
    cv = client.post("/api/v1/bank/folders", headers=headers, json={"name": "Computer Vision", "folder_type": "TOPIC"})
    assert cv.status_code == 201
    cv_id = cv.json()["id"]

    # Reject non-year name and depth > 2
    assert (
        client.post(
            "/api/v1/bank/folders",
            headers=headers,
            json={"name": "invalid", "folder_type": "YEAR", "parent_id": cv_id},
        ).status_code
        == 400
    )

    yr_2026 = client.post(
        "/api/v1/bank/folders",
        headers=headers,
        json={"name": "2026", "folder_type": "YEAR", "parent_id": cv_id},
    )
    assert yr_2026.status_code == 201
    yr_id = yr_2026.json()["id"]

    assert (
        client.post(
            "/api/v1/bank/folders",
            headers=headers,
            json={"name": "2025", "folder_type": "YEAR", "parent_id": yr_id},
        ).status_code
        == 400
    )

    # Move paper into Topic -> Year and verify folder-scoped listing
    mv = client.patch(f"/api/v1/papers/{paper_id}/move", headers=headers, json={"folder_id": yr_id})
    assert mv.status_code == 200
    assert mv.json()["folder_id"] == yr_id

    folder_papers = client.get(f"/api/v1/bank/folders/{yr_id}/papers", headers=headers).json()
    assert [p["id"] for p in folder_papers] == [paper_id]

    # Safe delete check warns without deleting; move_to_unfiled deletes folder and preserves paper
    chk = client.delete(f"/api/v1/bank/folders/{yr_id}?mode=check", headers=headers).json()
    assert chk["deleted"] is False
    assert chk["papers_affected"] == 1

    deleted = client.delete(f"/api/v1/bank/folders/{yr_id}?mode=move_to_unfiled", headers=headers).json()
    assert deleted["deleted"] is True
    assert [p["id"] for p in client.get("/api/v1/bank/unfiled", headers=headers).json()] == [paper_id]


def test_research_projects_no_duplication_tags_and_citation_export_regression(api_ctx, register_user, make_pdf_bytes):
    client, _, _, _ = api_ctx
    _, headers = register_user(email="projects@prism.test")

    up = client.post(
        "/api/v1/papers/upload",
        headers=headers,
        files={"file": ("transformer.pdf", make_pdf_bytes("attention paper"), "application/pdf")},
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

    p1 = client.post("/api/v1/projects/", headers=headers, json={"title": "LLM Survey"}).json()
    p2 = client.post("/api/v1/projects/", headers=headers, json={"title": "Sequence Models"}).json()
    col = client.post(f"/api/v1/projects/{p1['id']}/collections", headers=headers, json={"name": "Foundations"}).json()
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

    # Duplicate link within same project blocked (409)
    assert client.post(f"/api/v1/projects/{p1['id']}/papers", headers=headers, json={"paper_id": paper_id}).status_code == 409

    # Single source of truth: linking to second project never duplicates Paper Bank records
    assert client.post(f"/api/v1/projects/{p2['id']}/papers", headers=headers, json={"paper_id": paper_id}).status_code == 201
    assert len(client.get("/api/v1/papers/", headers=headers).json()) == 1

    # BibTeX & RIS export
    bib = client.get(f"/api/v1/projects/{p1['id']}/export?format=bibtex", headers=headers)
    assert bib.status_code == 200 and "@inproceedings{" in bib.text and "Attention Is All You Need" in bib.text

    ris = client.get(f"/api/v1/projects/{p1['id']}/export?format=ris", headers=headers)
    assert ris.status_code == 200 and "TY  - CONF" in ris.text and "ER  - " in ris.text

    # Deleting a project never deletes the underlying paper from the Paper Bank
    assert client.delete(f"/api/v1/projects/{p1['id']}", headers=headers).status_code == 204
    assert client.get(f"/api/v1/papers/{paper_id}", headers=headers).status_code == 200
