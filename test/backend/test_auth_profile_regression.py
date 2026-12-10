"""Regression tests for Authentication, Onboarding Profile, and Cross-Tenant Isolation."""

from __future__ import annotations

import hashlib
import secrets

import pytest

from app.core.security import PasswordHasher

pytestmark = [pytest.mark.regression, pytest.mark.security]


def test_password_hashing_argon2id_and_legacy_pbkdf2_regression():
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


def test_auth_lifecycle_refresh_rotation_logout_and_lockout_regression(api_ctx, register_user):
    client, _, _, _ = api_ctx
    signup, headers = register_user(email="alice@prism.test", password="Password123!", name="Alice")
    assert signup["user"]["onboarding_completed"] is False

    # GET /auth/me embeds background profile to avoid sequential client waterfalls
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["profile"] is not None
    assert "profile_hash" in me.json()["profile"]

    # Refresh token rotation + reuse detection revokes entire token family
    refresh_1 = signup["refresh_token"]
    rotated = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
    assert rotated.status_code == 200
    refresh_2 = rotated.json()["refresh_token"]
    assert refresh_2 != refresh_1

    assert client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1}).status_code == 401
    assert client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_2}).status_code == 401

    # Logout revokes access JWT JTI immediately
    assert client.post("/api/v1/auth/logout", headers=headers).status_code == 204
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401

    # Account lockout after 5 failed login attempts
    for _ in range(5):
        bad = client.post("/api/v1/auth/login", json={"email": "alice@prism.test", "password": "WrongPassword1"})
        assert bad.status_code in (401, 429)
    assert client.post("/api/v1/auth/login", json={"email": "alice@prism.test", "password": "Password123!"}).status_code == 429

    # Protected routes reject unauthenticated traffic
    assert client.get("/api/v1/papers/").status_code == 401
    assert client.get("/api/v1/bank/folders").status_code == 401
    assert client.get("/api/v1/projects/").status_code == 401


def test_onboarding_profile_hash_and_cross_tenant_isolation_regression(api_ctx, register_user, make_pdf_bytes):
    client, _, _, _ = api_ctx
    _, h_owner = register_user(email="owner@prism.test")
    _, h_other = register_user(email="other@prism.test")

    # Onboarding calibration produces deterministic profile_hash that changes with profile dimensions
    ob_ug = client.post(
        "/api/v1/profile/onboarding",
        headers=h_owner,
        json={
            "academic_level": "Undergraduate",
            "domain_familiarity": "Beginner",
            "math_comfort_level": "Conceptual",
            "preferred_explanation_style": "Intuitive",
        },
    )
    assert ob_ug.status_code == 200
    hash_ug = ob_ug.json()["profile_hash"]
    assert ob_ug.json()["onboarding_completed"] is True

    ob_phd = client.put(
        "/api/v1/profile/background",
        headers=h_owner,
        json={
            "academic_level": "PhD",
            "domain_familiarity": "Expert",
            "math_comfort_level": "Formal Proofs",
            "preferred_explanation_style": "Formal",
        },
    )
    assert ob_phd.status_code == 200
    assert ob_phd.json()["profile_hash"] != hash_ug

    # Seed owner resources across Paper Bank, Papers, Projects, Tags, and Notes
    topic = client.post("/api/v1/bank/folders", headers=h_owner, json={"name": "NLP", "folder_type": "TOPIC"}).json()
    up = client.post(
        "/api/v1/papers/upload",
        headers=h_owner,
        files={"file": ("tenant.pdf", make_pdf_bytes("owner private paper"), "application/pdf")},
    )
    assert up.status_code == 201
    paper_id = up.json()["paper_id"]
    job_id = up.json()["id"]

    proj = client.post("/api/v1/projects/", headers=h_owner, json={"title": "Private Project"}).json()
    tag = client.post("/api/v1/tags/", headers=h_owner, json={"name": "PrivateTag"}).json()
    note = client.post(
        f"/api/v1/papers/{paper_id}/notes",
        headers=h_owner,
        json={"title": "Private Note", "content_json": {"problem_statement": "Confidential"}},
    ).json()

    # Cross-tenant BOLA / IDOR checks: other user must be denied across all domain resources
    assert client.get(f"/api/v1/papers/{paper_id}", headers=h_other).status_code in (403, 404)
    assert client.delete(f"/api/v1/papers/{paper_id}", headers=h_other).status_code in (403, 404)
    assert client.get(f"/api/v1/jobs/{job_id}", headers=h_other).status_code in (403, 404)
    assert client.get(f"/api/v1/results/{paper_id}", headers=h_other).status_code in (403, 404)
    assert client.patch(f"/api/v1/bank/folders/{topic['id']}", headers=h_other, json={"name": "Hijack"}).status_code in (403, 404)
    assert client.delete(f"/api/v1/projects/{proj['id']}", headers=h_other).status_code in (403, 404)
    assert client.delete(f"/api/v1/tags/{tag['id']}", headers=h_other).status_code in (403, 404)
    assert (
        client.patch(
            f"/api/v1/notes/{note['id']}",
            headers=h_other,
            json={"title": "Hijack", "expected_revision": 1},
        ).status_code
        in (403, 404)
    )
