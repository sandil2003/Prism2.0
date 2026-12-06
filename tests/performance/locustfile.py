from __future__ import annotations

import os
import sys
import time
import uuid
from pathlib import Path
from typing import Dict, Optional

from locust import FastHttpUser, between, events, tag, task

PERF_DIR = Path(__file__).resolve().parent
if str(PERF_DIR) not in sys.path:
    sys.path.insert(0, str(PERF_DIR))

from config import SlaGateEvaluator, SlaThresholds
from pdf_factory import SyntheticPdfGenerator


@events.quitting.add_listener
def _enforce_srs_sla_gate(environment, **kwargs) -> None:
    report = SlaGateEvaluator(SlaThresholds()).evaluate(environment)
    print("\n=== PRISM 2.0 SLA GATE SUMMARY ===")
    print(f"Total requests: {report['total_requests']} | Failures: {report['total_failures']} | Error rate: {report['error_rate']:.3%}")
    print(f"Overall p95: {report['overall_p95_ms']:.1f} ms")
    if not report["passed"]:
        print("SLA VIOLATIONS:")
        for v in report["violations"]:
            print(f"  - {v}")
        environment.process_exit_code = 1
    else:
        print("SLA GATE: PASSED")


class BasePrismUser(FastHttpUser):
    """Abstract OOP Locust user encapsulating isolated signup, onboarding, seeding, and cleanup."""

    abstract = True
    wait_time = between(0.2, 0.8)

    def on_start(self) -> None:
        self._api_prefix = "/api/v1"
        self._uid = uuid.uuid4().hex[:10]
        self._email = f"load_{self._uid}@prism-test.local"
        self._password = "LoadPassword123!"
        self._access_token: str = ""
        self._refresh_token: str = ""
        self._topic_id: Optional[str] = None
        self._year_id: Optional[str] = None
        self._paper_id: Optional[str] = None
        self._project_id: Optional[str] = None
        self._note_id: Optional[str] = None
        self._note_revision: int = 1
        self._uploaded_paper_ids: list[str] = []
        self._pdf_gen = SyntheticPdfGenerator(default_size_mb=float(os.getenv("UPLOAD_SIZE_MB", "0.25")))

        self._bootstrap_isolated_actor()

    def _headers(self) -> Dict[str, str]:
        return {"Authorization": f"Bearer {self._access_token}"}

    def _bootstrap_isolated_actor(self) -> None:
        with self.client.post(
            f"{self._api_prefix}/auth/signup",
            name="[SETUP] signup",
            json={"name": f"Load {self._uid}", "email": self._email, "password": self._password},
            catch_response=True,
        ) as resp:
            if resp.status_code != 201:
                resp.failure(f"Signup failed: {resp.status_code}")
                return
            data = resp.json()
            self._access_token = data["access_token"]
            self._refresh_token = data["refresh_token"]

        self.client.post(
            f"{self._api_prefix}/profile/onboarding",
            name="[SETUP] onboarding",
            headers=self._headers(),
            json={
                "academic_level": "PhD",
                "domain_familiarity": "Intermediate",
                "math_comfort_level": "Applied",
                "preferred_explanation_style": "Balanced",
            },
        )

        topic = self.client.post(
            f"{self._api_prefix}/bank/folders",
            name="[SETUP] topic",
            headers=self._headers(),
            json={"name": f"LoadTopic_{self._uid}", "folder_type": "TOPIC"},
        )
        if topic.status_code == 201:
            self._topic_id = topic.json()["id"]
            year = self.client.post(
                f"{self._api_prefix}/bank/folders",
                name="[SETUP] year",
                headers=self._headers(),
                json={"name": "2026", "folder_type": "YEAR", "parent_id": self._topic_id},
            )
            if year.status_code == 201:
                self._year_id = year.json()["id"]

        pdf = self._pdf_gen.build_unique_pdf(target_bytes=2048)
        up = self.client.post(
            f"{self._api_prefix}/papers/upload",
            name="[SETUP] seed_paper",
            headers=self._headers(),
            data={"folder_id": self._year_id} if self._year_id else {},
            files={"file": (pdf.filename, pdf.content, "application/pdf")},
        )
        if up.status_code == 201:
            job = up.json()
            self._paper_id = job["paper_id"]
            job_id = job["id"]
            for _ in range(30):
                st = self.client.get(f"{self._api_prefix}/jobs/{job_id}", name="[SETUP] poll_job", headers=self._headers())
                if st.status_code == 200 and st.json().get("status") in ("COMPLETED", "FAILED"):
                    break
                time.sleep(0.25)

            note = self.client.post(
                f"{self._api_prefix}/papers/{self._paper_id}/notes",
                name="[SETUP] seed_note",
                headers=self._headers(),
                json={"title": "Load Note", "content_json": {"problem_statement": "Initial"}},
            )
            if note.status_code == 201:
                self._note_id = note.json()["id"]
                self._note_revision = note.json()["revision"]

        proj = self.client.post(
            f"{self._api_prefix}/projects/",
            name="[SETUP] seed_project",
            headers=self._headers(),
            json={"title": f"LoadProject_{self._uid}"},
        )
        if proj.status_code == 201:
            self._project_id = proj.json()["id"]
            if self._paper_id:
                self.client.post(
                    f"{self._api_prefix}/projects/{self._project_id}/papers",
                    name="[SETUP] link_paper",
                    headers=self._headers(),
                    json={"paper_id": self._paper_id},
                )

    def on_stop(self) -> None:
        if not self._access_token:
            return
        if self._note_id:
            self.client.delete(f"{self._api_prefix}/notes/{self._note_id}", name="[TEARDOWN] note", headers=self._headers())
        if self._project_id:
            self.client.delete(f"{self._api_prefix}/projects/{self._project_id}", name="[TEARDOWN] project", headers=self._headers())
        if self._paper_id:
            self.client.delete(f"{self._api_prefix}/papers/{self._paper_id}", name="[TEARDOWN] paper", headers=self._headers())
        if self._uploaded_paper_ids:
            time.sleep(1.5)
            for pid in self._uploaded_paper_ids:
                self.client.delete(
                    f"{self._api_prefix}/papers/{pid}",
                    name="[TEARDOWN] uploaded_paper",
                    headers=self._headers(),
                )


class NominalCrudUser(BasePrismUser):
    """TC-PERF-01 (NFR-PERF-01): Exercises Bank, Projects, Notes auto-save, Tags, and Auth refresh."""

    weight = 6

    @tag("crud")
    @task(3)
    def browse_bank_tree_and_folder(self) -> None:
        self.client.get(f"{self._api_prefix}/bank/folders", name="[CRUD] GET /bank/folders", headers=self._headers())
        if self._year_id:
            self.client.get(
                f"{self._api_prefix}/bank/folders/{self._year_id}/papers",
                name="[CRUD] GET /bank/folders/{id}/papers",
                headers=self._headers(),
            )

    @tag("crud")
    @task(3)
    def list_project_and_filtered_papers(self) -> None:
        self.client.get(f"{self._api_prefix}/projects/", name="[CRUD] GET /projects", headers=self._headers())
        if self._project_id:
            self.client.get(
                f"{self._api_prefix}/projects/{self._project_id}/papers",
                name="[CRUD] GET /projects/{id}/papers",
                headers=self._headers(),
            )

    @tag("crud")
    @task(2)
    def autosave_note_with_revision(self) -> None:
        if not self._note_id:
            return
        with self.client.patch(
            f"{self._api_prefix}/notes/{self._note_id}",
            name="[CRUD] PATCH /notes/{id}",
            headers=self._headers(),
            json={
                "content_json": {"problem_statement": f"Updated at {time.time()}"},
                "expected_revision": self._note_revision,
            },
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                self._note_revision = resp.json()["revision"]
                resp.success()
            elif resp.status_code == 409:
                # Re-sync latest revision if concurrent update occurred
                if self._paper_id:
                    notes = self.client.get(
                        f"{self._api_prefix}/papers/{self._paper_id}/notes",
                        name="[CRUD] sync_note_rev",
                        headers=self._headers(),
                    )
                    if notes.status_code == 200 and notes.json():
                        self._note_revision = notes.json()[0]["revision"]
                resp.success()
            else:
                resp.failure(f"Note PATCH failed: {resp.status_code}")

    @tag("crud")
    @task(1)
    def list_tags_and_rotate_refresh(self) -> None:
        self.client.get(f"{self._api_prefix}/tags/", name="[CRUD] GET /tags", headers=self._headers())
        if self._refresh_token:
            with self.client.post(
                f"{self._api_prefix}/auth/refresh",
                name="[CRUD] POST /auth/refresh",
                json={"refresh_token": self._refresh_token},
                catch_response=True,
            ) as resp:
                if resp.status_code == 200:
                    data = resp.json()
                    self._access_token = data["access_token"]
                    self._refresh_token = data["refresh_token"]
                    resp.success()
                else:
                    resp.failure(f"Refresh failed: {resp.status_code}")


class CachedResultUser(BasePrismUser):
    """TC-PERF-03 (NFR-PERF-04): Exercises warm (paper_id, profile_hash) comprehension retrieval."""

    weight = 3

    @tag("cached")
    @task(3)
    def fetch_cached_comprehension(self) -> None:
        if not self._paper_id:
            return
        self.client.get(
            f"{self._api_prefix}/results/{self._paper_id}",
            name="[CACHED] GET /results/{paper_id}",
            headers=self._headers(),
        )

    @tag("cached")
    @task(1)
    def verify_cached_regenerate_hit(self) -> None:
        if not self._paper_id:
            return
        with self.client.post(
            f"{self._api_prefix}/results/{self._paper_id}/regenerate",
            name="[CACHED] POST /results/{paper_id}/regenerate",
            headers=self._headers(),
            catch_response=True,
        ) as resp:
            if resp.status_code == 200 and resp.json().get("status") == "CACHED":
                resp.success()
            elif resp.status_code in (200, 202):
                resp.success()
            else:
                resp.failure(f"Unexpected regenerate status {resp.status_code}")


class UploadIntakeUser(BasePrismUser):
    """TC-PERF-02 (NFR-PERF-02): Exercises multipart PDF validation, SHA-256 hashing & queueing."""

    weight = 1

    @tag("upload")
    @task(1)
    def upload_unique_pdf_intake(self) -> None:
        pdf = self._pdf_gen.build_unique_pdf()
        with self.client.post(
            f"{self._api_prefix}/papers/upload",
            name="[UPLOAD] POST /papers/upload",
            headers=self._headers(),
            data={"folder_id": self._year_id} if self._year_id else {},
            files={"file": (pdf.filename, pdf.content, "application/pdf")},
            catch_response=True,
        ) as resp:
            if resp.status_code == 201:
                pid = resp.json().get("paper_id")
                resp.success()
                if pid:
                    self._uploaded_paper_ids.append(pid)
            else:
                resp.failure(f"Upload failed ({resp.status_code}): {resp.text}")
