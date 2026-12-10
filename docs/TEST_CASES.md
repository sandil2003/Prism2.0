# Master Test Cases Specification (`PRISM-TC-2.0`)
## Requirements-Traceable Functional, Security, Accessibility & Performance Test Cases

Reference baseline: [SRS.md](./SRS.md) & [TEST_PLAN.md](./TEST_PLAN.md).

---

## Suite A: Automated Manual E2E Test Cases (Playwright + axe-core)

### A1. Authentication & User Background Onboarding (`US-3`)

| TC ID | SRS Ref | Priority | Preconditions | Test Steps & Data | Expected Pass Criteria | Automated Spec |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-E2E-AUTH-01** | `FR-AUTH-01`, `FR-AUTH-02` | P0 | Backend & Frontend online; fresh unique email `qa_<uuid>@prism-test.local`. | 1. Navigate to `/signup`.<br>2. Enter Name, Email, Password (`StrongPass123!`), Affiliation, Primary Field.<br>3. Submit form. | Redirects to `/onboarding`; JWT access token stored; `onboarding_completed === false`. | `frontend/tests/e2e/specs/auth-onboarding.spec.ts` |
| **TC-E2E-AUTH-02** | `FR-AUTH-01` | P0 | Existing registered email in system. | 1. Submit `/signup` with short password (`short1`) -> verify client/server block.<br>2. Submit valid password with existing email -> observe error banner. | Inline validation message shown; duplicate email returns `400` and prevents navigation. | `frontend/tests/e2e/specs/auth-onboarding.spec.ts` |
| **TC-E2E-AUTH-03** | `FR-AUTH-02`, `FR-AUTH-03` | P0 | Registered & onboarded user. | 1. Sign in at `/login`.<br>2. Reload `/dashboard` -> verify session persists.<br>3. Click Logout in TopNav.<br>4. Navigate directly to `/dashboard` & call `/auth/me` with prior JWT. | Reload stays authenticated; Logout clears session, redirects to `/login`, and revoked JWT returns `401`. | `frontend/tests/e2e/specs/auth-onboarding.spec.ts` |
| **TC-E2E-AUTH-04** | `FR-AUTH-06` | P1 | Dedicated throwaway registered user. | 1. Submit 5 consecutive wrong passwords at `/login`.<br>2. Submit the **correct** password on attempt #6. | Attempt #6 is blocked (`429`) with lockout message displayed in UI. | `frontend/tests/e2e/specs/auth-onboarding.spec.ts` |
| **TC-E2E-PROF-01** | `FR-PROF-01` | P0 | Newly signed-up user on `/onboarding`. | 1. Step 1: Select `PhD`.<br>2. Step 2: Select `Expert`.<br>3. Step 3: Select `Formal`.<br>4. Step 4: Select `Concise` and click Finish. | Navigates to `/dashboard`; `/settings` displays saved 4 attributes and computed `profile_hash`. | `frontend/tests/e2e/specs/auth-onboarding.spec.ts` |
| **TC-E2E-PROF-02** | `FR-PROF-01` | P1 | Newly signed-up user on `/onboarding`. | 1. Click **Skip with defaults**. | Redirects to `/dashboard`; `/settings` shows default profile persisted (`Undergraduate`/`Beginner`/`Conceptual`/`Intuitive`). | `frontend/tests/e2e/specs/auth-onboarding.spec.ts` |
| **TC-E2E-PROF-03** | `FR-PROF-02`, `FR-PROF-03` | P0 | Paper analyzed under `Undergraduate` profile. | 1. Open `/settings`, update `academic_level` to `PhD`, save.<br>2. Open analyzed paper `/papers/{id}/summary`.<br>3. Observe mismatch banner & click **Regenerate**.<br>4. Switch profile back to `Undergraduate` and regenerate again. | Mismatch indicator appears; first regeneration produces new `profile_hash`; switching back returns cached result (`CACHED`) immediately without re-running pipeline. | `frontend/tests/e2e/specs/auth-onboarding.spec.ts` |

### A2. Personal Paper Bank & Zero System Involvement (`US-2`, `US-5`)

| TC ID | SRS Ref | Priority | Preconditions | Test Steps & Data | Expected Pass Criteria | Automated Spec |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-E2E-BANK-01** | `FR-BANK-02` (`US-5`) | P0 | Freshly onboarded user with 0 folders. | 1. Open `/bank` -> verify empty Topic tree.<br>2. Upload a 2026 Computer Vision PDF to `Unfiled`.<br>3. Reload `/bank`. | `0` Topic folders and `0` Year folders exist before and after upload; paper appears exclusively in `Unfiled`. | `frontend/tests/e2e/specs/paper-bank.spec.ts` |
| **TC-E2E-BANK-02** | `FR-BANK-01`, `FR-BANK-04` (`US-2`) | P0 | Authenticated user on `/bank`. | 1. Create Topic `Computer Vision`.<br>2. Create Year `2026` and `2025` under it.<br>3. Upload/move Paper A to `2026` and Paper B to `2025`.<br>4. Click `Computer Vision` -> `2026`. | Only Paper A is listed in `Computer Vision / 2026`; Paper B is excluded. | `frontend/tests/e2e/specs/paper-bank.spec.ts` |
| **TC-E2E-BANK-03** | `FR-BANK-03` | P1 | Topic `Computer Vision` exists. | 1. Attempt creating Topic `computer vision` (case-insensitive duplicate).<br>2. Attempt creating Year `"abc"` and `"1800"`. | UI surfaces duplicate conflict (`409`) and invalid year validation error (`400`) without creating folders. | `frontend/tests/e2e/specs/paper-bank.spec.ts` |
| **TC-E2E-BANK-04** | `FR-BANK-05` | P1 | Paper A in `2026`, linked to a Project & has a Note. | 1. Move Paper A from `2026` to `2025`.<br>2. Verify `2026` count decrements, `2025` displays Paper A.<br>3. Verify Project link, Notes, and Comprehension Result remain intact. | Atomic move preserves all references, notes, and analysis cache. | `frontend/tests/e2e/specs/paper-bank.spec.ts` |
| **TC-E2E-BANK-05** | `FR-BANK-06` | P0 | Non-empty Year folder containing a paper. | 1. Click Delete on Year folder -> inspect `SafeDeleteFolderModal` impact counts -> click **Cancel**.<br>2. Trigger Delete -> choose **Move to Unfiled**.<br>3. Create another folder + paper -> Delete -> choose **Delete Permanently**. | Cancel preserves everything; `Move to Unfiled` keeps paper in `Unfiled`; `Delete Permanently` removes folder and contained paper cleanly. | `frontend/tests/e2e/specs/paper-bank.spec.ts` |
| **TC-E2E-BANK-06** | `FR-BANK-04` | P2 | Two distinct papers inside `2026`. | 1. Type partial title of Paper A into Bank search input. | Only matching Paper A remains visible; clearing search restores both. | `frontend/tests/e2e/specs/paper-bank.spec.ts` |

### A3. Paper Ingestion & Flagship 4–5 Section Comprehension Document (`US-1`)

| TC ID | SRS Ref | Priority | Preconditions | Test Steps & Data | Expected Pass Criteria | Automated Spec |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-E2E-ING-01** | `FR-ING-01`, `FR-ING-07` | P0 | User has `Computer Vision / 2026` folder. | 1. Open `UploadPaperModal`, choose `Computer Vision / 2026`, attach valid synthetic PDF.<br>2. Submit -> observe Sidebar live job indicator and wait for completion. | Job completes (`100%`), redirects to `/papers/{id}/summary` showing processed paper. | `frontend/tests/e2e/specs/ingestion-comprehension.spec.ts` |
| **TC-E2E-ING-02** | `FR-ING-01`, `NFR-SEC-04` | P0 | User opens `UploadPaperModal`. | 1. Attempt selecting `.txt` file -> verify client rejection.<br>2. Attempt uploading spoofed `evil.pdf` containing non-`%PDF-` bytes via API/upload. | Client rejects non-`.pdf`; server rejects spoofed `%PDF-` bytes with `400 Bad Request`. | `frontend/tests/e2e/specs/ingestion-comprehension.spec.ts` |
| **TC-E2E-ING-03** | `FR-ING-02` | P0 | Identical PDF bytes already uploaded by same user. | 1. Upload exact same PDF file again in `UploadPaperModal`. | `409 Conflict` duplicate banner appears showing existing paper title and working **Open Existing** button. | `frontend/tests/e2e/specs/ingestion-comprehension.spec.ts` |
| **TC-E2E-ING-04** | `FR-ING-03` | P1 | User opens `UploadPaperModal` Import tab (mocked external arXiv/DOI route). | 1. Submit valid arXiv ID `2401.00001` -> verify queued job.<br>2. Submit paywalled DOI `10.1000/paywall` -> verify clear manual-upload fallback guidance. | Open-access import queues ingestion; paywalled DOI surfaces actionable prompt without unhandled error. | `frontend/tests/e2e/specs/ingestion-comprehension.spec.ts` |
| **TC-E2E-COMP-01** | `FR-COMP-01`, `FR-COMP-03`, `NFR-AI-04` | P0 | Completed paper analysis. | 1. Open `/papers/{id}/summary`.<br>2. Count rendered comprehension sections & outline items.<br>3. Inspect KaTeX `.katex` elements and any inline images. | Strictly `4 <= section_count <= 5`; outline jump links work; `0` `.katex-error` elements; all visible `<img>` elements have `naturalWidth > 0`. | `frontend/tests/e2e/specs/ingestion-comprehension.spec.ts` |
| **TC-E2E-COMP-02** | `FR-COMP-04`, `NFR-AI-02` | P1 | Completed paper analysis. | 1. Inspect provenance/validation section on `/papers/{id}/summary`. | Author-stated vs. AI-inferred insights are visibly distinguished; validation confidence score is displayed. | `frontend/tests/e2e/specs/ingestion-comprehension.spec.ts` |
| **TC-E2E-COMP-03** | `FR-COMP-03` | P1 | Completed paper analysis. | 1. Navigate to Math Intuition (`/intuition`), Citation Map (`/citations`), and Future Work (`/future`). | Each tab renders without runtime/console errors or broken requests. | `frontend/tests/e2e/specs/ingestion-comprehension.spec.ts` |
| **TC-E2E-COMP-04** | `FR-COMP-03` | P0 | Completed paper on `/papers/{id}/summary`. | 1. Click **Export Markdown** -> inspect downloaded `.md` file.<br>2. Click **Export PDF** -> inspect downloaded `.pdf` file. | Both downloads succeed; `.md` is non-empty and contains section headings; `.pdf` starts with `%PDF-`. | `frontend/tests/e2e/specs/ingestion-comprehension.spec.ts` |

### A4. Zotero-Style Research Projects (`US-4`)

| TC ID | SRS Ref | Priority | Preconditions | Test Steps & Data | Expected Pass Criteria | Automated Spec |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-E2E-PROJ-01** | `FR-PROJ-01` | P0 | 1 paper in Bank. | 1. Create Project `Vision Survey`, link Bank paper.<br>2. Archive & unarchive project.<br>3. Delete Project.<br>4. Navigate to `/bank`. | Project CRUD works cleanly; deleting Project removes project references while Bank paper remains intact. | `frontend/tests/e2e/specs/research-projects.spec.ts` |
| **TC-E2E-PROJ-02** | `FR-PROJ-02` | P0 | 1 paper in Bank, Projects A & B. | 1. Link same paper to Project A and Project B via `LinkPaperModal`.<br>2. Verify `/bank` still lists only 1 paper.<br>3. Verify already-linked paper cannot be duplicated in Project A. | Many-to-many reference linking creates 0 duplicate Bank papers. | `frontend/tests/e2e/specs/research-projects.spec.ts` |
| **TC-E2E-PROJ-03** | `FR-PROJ-03` | P1 | Project with linked paper. | 1. Create sub-collection `Baselines`, assign paper to it.<br>2. Delete `Baselines` sub-collection. | Deleting sub-collection keeps paper linked in Project root (`collection_id = null`). | `frontend/tests/e2e/specs/research-projects.spec.ts` |
| **TC-E2E-PROJ-04** | `FR-PROJ-04` | P1 | Project with 2 linked papers. | 1. Create Tag `Core` (`#248FAD`), apply to Paper 1, set status `KEY_REF` and priority `HIGH`.<br>2. Filter by status `KEY_REF` and tag `Core`. | Filtered list shows only Paper 1; clearing filters restores both papers. | `frontend/tests/e2e/specs/research-projects.spec.ts` |
| **TC-E2E-PROJ-05** | `FR-PROJ-05` | P0 | Project with linked paper. | 1. Click **Export BibTeX** -> verify `.bib` download.<br>2. Click **Export RIS** -> verify `.ris` download. | `.bib` contains valid `@article{...}` / `@misc{...}` block; `.ris` contains `TY  - ` and `ER  - `. | `frontend/tests/e2e/specs/research-projects.spec.ts` |

### A5. Structured Paper Notes & Template Engine (`US-6`)

| TC ID | SRS Ref | Priority | Preconditions | Test Steps & Data | Expected Pass Criteria | Automated Spec |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-E2E-NOTE-01** | `FR-NOTE-01`, `FR-NOTE-02` | P0 | Seeded paper on `/papers/{id}/summary`. | 1. Open `NotesDrawer`.<br>2. Verify built-in presets exist in template dropdown (Default 7-Section, Literature Review Matrix, Critical Appraisal, Cornell Research Notes).<br>3. Create default note. | All 7 structured fields render with guidance prompts; presets are selectable. | `frontend/tests/e2e/specs/structured-notes.spec.ts` |
| **TC-E2E-NOTE-02** | `FR-NOTE-03` | P1 | Authenticated user. | 1. Create custom template in `/settings` (`Custom Appraisal` with 2 fields).<br>2. Create a note using it.<br>3. Edit or delete the custom template in `/settings`.<br>4. Re-open the note on the paper. | Existing note remains intact, readable, and editable via its stored `template_snapshot`. | `frontend/tests/e2e/specs/structured-notes.spec.ts` |
| **TC-E2E-NOTE-03** | `FR-NOTE-04` | P0 | Note open in `NotesDrawer`. | 1. Type Markdown + `$$E = mc^2$$` into a field.<br>2. Wait ~2s for auto-save.<br>3. Toggle Preview mode.<br>4. Reload page and reopen drawer. | Save indicator transitions `Saving...` -> `Saved`; Preview renders `.katex`; content persists after reload. | `frontend/tests/e2e/specs/structured-notes.spec.ts` |
| **TC-E2E-NOTE-04** | `FR-NOTE-04`, `NFR-REL-04` | P0 | Existing note on paper. | 1. Open same paper + `NotesDrawer` in **Tab 1** and **Tab 2**.<br>2. Edit field in Tab 1 -> wait for `Saved`.<br>3. Edit field in Tab 2 (stale `revision`) -> wait for auto-save response. | Tab 2 receives `409 Conflict` and displays **Conflict** status indicator instead of silently overwriting Tab 1's edit. | `frontend/tests/e2e/specs/structured-notes.spec.ts` |
| **TC-E2E-NOTE-05** | `FR-NOTE-05`, `FR-NOTE-06` | P1 | Paper with parsed sections & linked Project. | 1. Anchor note to Section 1 and scope to Project A.<br>2. Trigger note search (`GET /notes/search`).<br>3. Export note as `.md` and `.pdf`. | Anchored/scoped metadata persists; search returns note; `.md` and `.pdf` exports download cleanly. | `frontend/tests/e2e/specs/structured-notes.spec.ts` |

### A6. Accessibility & Responsive Viewports (`NFR-USA-01`, `NFR-USA-03`)

| TC ID | SRS Ref | Priority | Preconditions | Test Steps & Data | Expected Pass Criteria | Automated Spec |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-E2E-A11Y-01** | `NFR-USA-01` | P1 | Seeded user + paper + project. | 1. Run `AxeBuilder` (`wcag2a`, `wcag2aa`, `wcag21aa`) on `/login`, `/onboarding`, `/bank`, `/projects`, `/papers/{id}/summary`, and open `NotesDrawer`. | `0` Critical or Serious accessibility violations across all audited views. | `frontend/tests/e2e/specs/accessibility-responsive.spec.ts` |
| **TC-E2E-RESP-01** | `NFR-USA-03` | P1 | Seeded user + paper. | 1. Load `/bank`, `/projects`, `/papers/{id}/summary` at `1440x900`, `1024x768`, and `768x1024`. | `document.documentElement.scrollWidth <= window.innerWidth`; zero overlapping primary reader/navigation panes. | `frontend/tests/e2e/specs/accessibility-responsive.spec.ts` |

---

## Suite B: Backend API, Security & Real-DB Integration Tests (`pytest`)

| TC ID | SRS Ref | Priority | Description & Scope | Automated Spec |
| :--- | :--- | :--- | :--- | :--- |
| **TC-SEC-IDOR-01** | `FR-AUTH-06`, `NFR-SEC-03` | P0 | Parametrized BOLA/IDOR matrix testing User B access (`GET`/`PATCH`/`DELETE`/`POST`) against every User A resource across all 9 routers (`/profile`, `/bank`, `/papers`, `/jobs`, `/results`, `/projects`, `/tags`, `/note-templates`, `/notes`). Must return `403`/`404` with zero data leaks. | `backend/tests/test_security_matrix.py` |
| **TC-SEC-UP-01** | `FR-ING-01`, `NFR-SEC-04` | P0 | Upload hardening: non-`%PDF-` payload with `application/pdf` MIME (`400`), empty file (`400`), oversized payload exceeding `MAX_FILE_SIZE_MB` (`400`/`413`), and path-traversal filename (`../../evil.pdf`) safely sanitized. | `backend/tests/test_security_matrix.py` |
| **TC-SEC-INJ-01** | `NFR-SEC-05` | P1 | Prompt-injection & XSS resilience: malicious `<script>alert(1)</script>` and prompt-override strings in paper text/notes cannot bypass `4 <= section_count <= 5` or inject raw executable scripts into JSON/exports. | `backend/tests/test_security_matrix.py` |
| **TC-SEC-AUTH-02** | `FR-AUTH-03`, `FR-AUTH-05` | P0 | Email verification & password reset token single-use/expiry enforcement; password reset revokes all active refresh tokens; logout blacklists access JTI. | `backend/tests/test_security_matrix.py` |
| **TC-INT-PG-01** | `NFR-REL-03` | P1 | Live Docker PostgreSQL 16 + Redis 7 integration (`@pytest.mark.integration`): transactional commit/rollback on folder delete, Redis cache TTL & JTI blacklist persistence, clean user teardown. | `backend/tests/test_pgvector_and_benchmarks.py` |
| **TC-COV-01** | `NFR-MNT-03` | P0 | Enforces `>= 80%` automated coverage across `backend/app/services` and `backend/app/repositories`. | `backend/pyproject.toml` + `backend/tests/test_service_coverage.py` |

---

## Suite C: Performance, Load, Stress, Soak & Profiling Test Cases (`NFR-PERF-*`)

| TC ID | SRS Ref | Tool | Workload & Payload | Pass / Fail SLA Gate | Automated Artifact |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-PERF-01** | `NFR-PERF-01` | Locust (`NominalCrudUser`) | 50 VUs, 5 min steady state (ramp 5/s): Bank tree/papers (30%), Project list/filters (25%), Note auto-save PATCH with revision tracking (25%), Auth refresh (10%), Tags (10%). | **p95 <= 250 ms**, p99 <= 500 ms, error rate **< 0.5%** | `tests/performance/locustfile.py` (`--tags crud`) |
| **TC-PERF-02** | `NFR-PERF-02` | Locust (`UploadIntakeUser`) | 10 VUs uploading unique valid synthetic PDFs across `1 MB`, `10 MB`, `25 MB`, `49 MB`. | Intake + SHA-256 + enqueue **p95 <= 2.0 s**, `0` `5xx` errors | `tests/performance/locustfile.py` (`--tags upload`) |
| **TC-PERF-03** | `NFR-PERF-04` | Locust (`CachedResultUser`) | 50 VUs requesting warm `GET /results/{paper_id}` and cached `POST /results/{paper_id}/regenerate`. | **p95 <= 200 ms**, `0` LLM calls | `tests/performance/locustfile.py` (`--tags cached`) |
| **TC-PERF-04** | `NFR-PERF-05` | `pytest-benchmark` | Seed 200–1,000+ `PaperChunk` 1536-dim embeddings; benchmark `VectorRetriever` & cosine top-10 similarity scoring. | **p95 <= 150 ms** | `backend/tests/test_pgvector_and_benchmarks.py` |
| **TC-PERF-05** | `NFR-PERF-03` | `PipelineBenchmarkRunner` | Stage-by-stage timing across `PaperAnalysisPipeline` (Parsing, FigureFilter, Multimodal Synthesis, Validation, Parallel Indexing) in `mock` or `--live-llm` mode. | Text PDF **p90 <= 75 s**; OCR PDF **<= 120 s**; 100% `4 <= section_count <= 5` | `tests/performance/pipeline_benchmark.py` |
| **TC-PERF-06** | `NFR-PERF-06` | `PipelineBenchmarkRunner` (`--live-llm`) | Poll `psutil` RAM/CPU and `nvidia-smi` GPU VRAM during local Ollama multimodal synthesis. | Peak VRAM **<= 12 GB** (`8–12 GB` tier), `0` OOM | `tests/performance/pipeline_benchmark.py` |
| **TC-PERF-07** | Reliability | Locust (`StressProfile`) | Step load `20 -> 50 -> 100 -> 200` VUs to discover DB/Redis saturation point. | No unhandled process crash; recovery `< 250 ms` p95 within 60 s | `tests/performance/run_perf.ps1 -Profile stress` |
| **TC-PERF-08** | Stability | Locust (`SoakProfile`) | 30 VUs sustained for 30 min running mixed CRUD + uploads. | RSS memory growth `< 10%`, `0` leaked DB connections | `tests/performance/run_perf.ps1 -Profile soak` |
| **TC-PERF-09** | Frontend Perf | Lighthouse CI (`@lhci/cli`) | Audit `/landing`, `/login`, `/dashboard`, `/bank`. | Performance **>= 85**, **LCP <= 2.5 s**, **CLS <= 0.1**, **TBT <= 200 ms** | `tests/performance/lighthouserc.json` |
