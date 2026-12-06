from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Dict, Optional

from fastapi.testclient import TestClient


@dataclass(frozen=True)
class TestUserCredentials:
    """Immutable value object representing test user signup/login credentials."""

    name: str
    email: str
    password: str
    affiliation: str = "Prism QA Lab"
    primary_field: str = "Computer Science"


@dataclass(frozen=True)
class SyntheticPdfArtifact:
    """Immutable value object holding generated synthetic PDF bytes and metadata."""

    filename: str
    content: bytes
    content_type: str = "application/pdf"


@dataclass(frozen=True)
class AuthenticatedActor:
    """Immutable value object representing an authenticated user session for tests."""

    user_id: str
    email: str
    access_token: str
    refresh_token: str

    @property
    def headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self.access_token}"}


class SyntheticPdfFactory:
    """Builds valid minimal PDF-1.4 byte payloads with configurable size and unique markers."""

    @staticmethod
    def build(
        *,
        title: str = "Synthetic Paper",
        body_text: str = "Attention mechanisms enable structured reasoning across academic corpora.",
        target_bytes: int = 0,
        unique_salt: Optional[str] = None,
    ) -> SyntheticPdfArtifact:
        salt = unique_salt or uuid.uuid4().hex
        safe_body = body_text.replace("(", "[").replace(")", "]")
        stream_content = f"BT /F1 12 Tf 72 720 Td ({title} - {salt[:12]} - {safe_body}) Tj ET"
        header = (
            "%PDF-1.4\n"
            f"% PrismTestSalt: {salt}\n"
            "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
            "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
            "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >> endobj\n"
            f"4 0 obj << /Length {len(stream_content)} >> stream\n{stream_content}\nendstream\nendobj\n"
        ).encode("utf-8")
        trailer = b"\ntrailer << /Root 1 0 R >>\n%%EOF\n"

        if target_bytes > len(header) + len(trailer):
            pad_len = target_bytes - len(header) - len(trailer)
            padding = b"%" + (b"0" * max(0, pad_len - 2)) + b"\n"
            payload = header + padding + trailer
        else:
            payload = header + trailer

        return SyntheticPdfArtifact(filename=f"paper_{salt[:8]}.pdf", content=payload)


class ApiAuthHelper:
    """Encapsulates user registration, onboarding, and header construction for TestClient suites."""

    def __init__(self, client: TestClient, api_prefix: str = "/api/v1") -> None:
        self._client = client
        self._prefix = api_prefix

    def create_actor(
        self,
        *,
        prefix: str = "qa",
        complete_onboarding: bool = True,
    ) -> AuthenticatedActor:
        creds = TestUserCredentials(
            name=f"{prefix.upper()} Researcher",
            email=f"{prefix}_{uuid.uuid4().hex[:10]}@prism-test.local",
            password="StrongPassword123!",
        )
        resp = self._client.post(
            f"{self._prefix}/auth/signup",
            json={
                "name": creds.name,
                "email": creds.email,
                "password": creds.password,
                "affiliation": creds.affiliation,
                "primary_field": creds.primary_field,
            },
        )
        if resp.status_code != 201:
            raise AssertionError(f"Signup failed ({resp.status_code}): {resp.text}")
        data = resp.json()
        actor = AuthenticatedActor(
            user_id=data["user"]["id"],
            email=creds.email,
            access_token=data["access_token"],
            refresh_token=data["refresh_token"],
        )
        if complete_onboarding:
            ob = self._client.post(
                f"{self._prefix}/profile/onboarding",
                headers=actor.headers,
                json={
                    "academic_level": "PhD",
                    "domain_familiarity": "Intermediate",
                    "math_comfort_level": "Applied",
                    "preferred_explanation_style": "Balanced",
                },
            )
            if ob.status_code != 200:
                raise AssertionError(f"Onboarding failed ({ob.status_code}): {ob.text}")
        return actor
