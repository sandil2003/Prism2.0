# Software Test Plan (`PRISM-TP-2.0`)
## Prism 2.0 — Test Automation & Performance Testing Plan

| Attribute | Details |
| :--- | :--- |
| **Document ID** | `PRISM-TP-2.0` |
| **Version** | `1.0.0` |
| **Standard Alignment** | IEEE 829 / ISO/IEC/IEEE 29119-3 |
| **Target System** | Prism 2.0 (`Next.js 16 / React 19`, `FastAPI`, `PostgreSQL 16 + pgvector`, `Redis 7`) |
| **Requirements Baseline** | [SRS.md](./SRS.md) (`PRISM-SRS-2.0`) |

---

## 1. Objectives & Scope

This Test Plan governs the **automated functional testing** (replacing manual UI/API verification across User Stories `US-1` through `US-6`), **security & tenant-isolation verification**, **accessibility & responsive layout auditing**, and **performance/load/benchmark testing** for **Prism 2.0**.

### 1.1 In-Scope
- **Flagship 4–5 Section Comprehension Engine (`US-1`)**: PDF upload validation, SHA-256 deduplication (`409 Conflict`), arXiv/DOI import fallback, Docling layout parsing & figure filtering (`<= 1024px`, capped figures), strict `4 <= section_count <= 5` enforcement, background-profile calibration, Thinking Mode (`OFF/LOW/MEDIUM/HIGH`), inline KaTeX/figures, `.md`/`.pdf` exports, and SSE/polling job progress.
- **Personal Paper Bank (`US-2`, `US-5`)**: Strict manual `Topic -> Year` two-level hierarchy, **Zero System Involvement** invariant (no auto-created folders), manual re-filing, and 3-mode safe deletion (`Cancel`, `Move to Unfiled`, `Delete Permanently`).
- **Authentication & Onboarding (`US-3`)**: Argon2id hashing + PBKDF2 legacy upgrade, JWT + rotating `HttpOnly` refresh tokens, token-reuse family revocation, logout Redis JTI blacklisting, 5-attempt lockout (`429`), 4-step onboarding wizard, and `(paper_id, profile_hash)` caching.
- **Zotero-Style Research Projects (`US-4`)**: Project CRUD & archiving, many-to-many reference linking without PDF duplication, nested sub-collections, tags/reading status/priority filtering, and `.bib`/`.ris` export.
- **Structured Paper Notes (`US-6`)**: Default 7-section template, built-in presets, custom template builder with `template_snapshot` versioning, Markdown + KaTeX preview, 1.5s debounced auto-save, multi-tab optimistic concurrency conflict (`409`), section anchoring, project scoping, search, and export.
- **Non-Functional & Performance SLAs (`NFR-*`)**: API CRUD p95 (`<= 250 ms`), 50 MB upload intake (`<= 2.0 s`), cached profile retrieval (`<= 200 ms`), `pgvector`/vector similarity (`<= 150 ms`), end-to-end Docling + LLM pipeline (`p90 <= 75 s` / OCR `<= 120 s`), local Ollama VRAM guardrails, WCAG 2.1 AA, and `>= 80%` backend coverage on `app/services` and `app/repositories`.

### 1.2 Out-of-Scope
- Production cloud deployment topology, CDN/WAF vendor rules, and external OAuth 2.0 IdP live credentials (tested via mock/contract boundaries).
- Multi-user real-time collaborative editing (deferred in SRS Section 1.2.2).

---

## 2. Test Pyramid & OOP Architecture

All automated test suites strictly follow the repository's **OOP & SOLID** guidelines ([oop-design-enforcer](../.agent/skills/oop-design-enforcer/SKILL.md)):
- **Python**: `abc.ABC` contracts, `@dataclass(frozen=True)` immutable value objects, constructor dependency injection, no top-level procedural logic or mutable global state.
- **TypeScript**: `interface` / `abstract class` Page Object Models (`BasePage`), injected `PrismApiSeeder` and `TestDataFactory`, strict `private`/`protected`/`readonly` encapsulation.

```mermaid
flowchart TB
    subgraph Pyramid["Prism 2.0 Automated Test Pyramid"]
        L1["Layer 1: Unit & Component\npytest unit + Vitest / React Testing Library"]
        L2["Layer 2: API, Security & DB Integration\npytest + FastAPI + Postgres/pgvector + Redis"]
        L3["Layer 3: Automated Manual E2E & A11y\nPlaywright TypeScript OOP POM + @axe-core/playwright"]
        L4["Layer 4: Load, Stress, Soak & Profiling\nLocust OOP Users + pytest-benchmark + PipelineBenchmarkRunner + Lighthouse CI"]
    end

    subgraph Patterns["Shared OOP Abstractions"]
        POM["BasePage -> LoginPage, SignupPage, OnboardingPage,\nBankPage, ProjectsPage, ReaderPage, NotesDrawer"]
        Seed["PrismApiSeeder + TestDataFactory\n(Isolated qa_<uuid> Accounts & Synthetic PDFs)"]
        Perf["BasePrismUser -> NominalCrudUser, CachedResultUser,\nUploadIntakeUser + SlaGateEvaluator"]
    end

    L3 --> POM
    L3 --> Seed
    L2 --> Seed
    L4 --> Perf
    Perf --> Seed
```

---

## 3. Frameworks & Tooling Matrix

| Layer | Selected Tool | Purpose & Rationale |
| :--- | :--- | :--- |
| **E2E Browser Automation** | **Playwright (`@playwright/test`)** (TypeScript) | Automates all manual UI journeys across Next.js 16 / React 19; supports **multi-tab concurrency** (`TC-E2E-NOTE-04`), real multipart uploads, file downloads (`.pdf`, `.md`, `.bib`, `.ris`), SSE streams, and trace debugging. |
| **Accessibility** | **`@axe-core/playwright`** | Automated WCAG 2.1 Level A/AA scanning on every core workspace route and drawer (`NFR-USA-01`). |
| **Frontend Component Tests** | **Vitest + React Testing Library + jsdom** | Fast ESM/TS component testing for KaTeX rendering (`MathMarkdown`), `UploadPaperModal`, `SafeDeleteFolderModal`, and `NotesDrawer` auto-save/conflict states. |
| **Backend Unit, API & Security** | **pytest + pytest-asyncio + pytest-cov + httpx** | Extends existing 30 tests; enforces `>= 80%` coverage (`NFR-MNT-03`), 9-router IDOR/BOLA security matrix, upload hardening, and live Postgres/Redis integration. |
| **HTTP Load & Stress Testing** | **Locust (`FastHttpUser`)** | Python-native in `.venv`; models stateful OOP load users, handles multipart PDF uploads, tracks optimistic note revisions, and enforces automated CI SLA exit gates. |
| **Backend Benchmarks & AI Profiling** | **pytest-benchmark + `PipelineBenchmarkRunner`** | Micro-benchmarks `VectorRetriever`, `SmartChunker`, `FigureFilter`, and profiles end-to-end pipeline stage latencies & GPU VRAM (`NFR-PERF-03`, `05`, `06`). |
| **Frontend Web Vitals** | **Lighthouse CI (`@lhci/cli`)** | Audits LCP, CLS, TBT, and Performance score on Landing, Dashboard, Bank, and Comprehension Reader pages. |

---

## 4. Test Environments & Data Isolation Strategy

| Environment | Infrastructure | LLM / Embedding Mode | Data Isolation & Cleanup |
| :--- | :--- | :--- | :--- |
| **Tier 1: Fast Unit & Security** | In-memory SQLite (`aiosqlite`) + `InMemoryCacheService` | `MockLLMProvider` | Ephemeral in-memory DB per test fixture; zero disk pollution. |
| **Tier 2: Real-DB Integration** | Docker PostgreSQL 16 (`localhost:5433/prism_db`) + Redis 7 (`localhost:6379`) | `MockLLMProvider` | Creates unique `int_<uuid>@prism-test.local` users; deletes user & cascaded records in `finally`. **Never** drops/truncates shared tables. |
| **Tier 3: E2E & Load** | FastAPI (`:8000`) + Next.js (`:3000`) + Docker Postgres & Redis | `LLM_PROVIDER=mock`, `EMBEDDING_PROVIDER=mock`, `DOCLING_ENABLED=false` (default CI) | Every Playwright spec & Locust VU creates unique `qa_<uuid>@prism-test.local` / `load_<uuid>@prism-test.local` accounts and deletes them on teardown. |
| **Tier 4: Live AI Benchmark** | Local/Staging GPU/Cloud host | `--live-llm` (Gemini / Ollama `qwen3.5:9b`, `gemma4:e4b`) | Uses dedicated benchmark PDFs; captures `psutil` RAM and `nvidia-smi` VRAM telemetry. |

---

## 5. Entry Criteria, Exit Criteria & Quality Gates

### 5.1 Entry Criteria
- Backend dependencies installed in `.venv` (`backend/requirements.txt` + `backend/requirements-test.txt`).
- Frontend dependencies installed in `frontend/` (`npm install` + Chromium browser installed via `npx playwright install chromium`).
- For Tier 2–3 runs: `docker-compose up -d` containers (`prism_postgres`, `prism_redis`) report `healthy`.

### 5.2 Exit Criteria (Release Gate)
1. **Backend Unit & Security**: 100% pass rate; `pytest-cov` reports **>= 80%** coverage across `backend/app/services` and `backend/app/repositories` (`NFR-MNT-03`).
2. **Security Matrix**: 0 cross-tenant IDOR/BOLA leaks (`403`/`404` on all 9 routers), 100% malformed/oversized upload rejections (`NFR-SEC-03`, `04`).
3. **Frontend Component & Build**: 100% Vitest pass rate and clean `npm run build`.
4. **Automated Manual E2E**: 100% pass rate on all P0 and P1 test cases across `US-1`..`US-6`, including strict `4 <= section_count <= 5` and zero `US-5` auto-created folders.
5. **Accessibility & Responsive**: 0 Critical/Serious WCAG 2.1 AA violations (`axe-core`); 0 horizontal overflow across `1440x900`, `1024x768`, and `768x1024`.
6. **Performance SLAs (`NFR-PERF-*`)**:
   - Standard CRUD endpoints: **p95 <= 250 ms**, error rate `< 0.5%`.
   - PDF Upload intake (up to 50 MB): **p95 <= 2.0 s**.
   - Cached `(paper_id, profile_hash)` retrieval: **p95 <= 200 ms**.
   - Vector chunk similarity retrieval: **p95 <= 150 ms**.

---

## 6. Defect Severity & Triage Matrix

| Severity | Definition | Example | Release Action |
| :--- | :--- | :--- | :--- |
| **S1 — Critical (Blocker)** | Security breach (IDOR/auth bypass), data loss, crash, or violation of flagship `4–5` section or `US-5` zero-involvement invariants. | User B reads User A's paper; system auto-creates Bank folders; comprehension doc has 2 or 8 sections. | **Block release immediately.** |
| **S2 — High (Major)** | Core P0 user journey fails without workaround; SLA p95 exceeded by > 25%; silent note overwrite on conflict. | Note auto-save fails silently; `.bib` export invalid; CRUD p95 > 350 ms. | **Must fix before release.** |
| **S3 — Medium (Minor)** | Non-blocking P1/P2 UI glitch, minor accessibility warning, or optional enrichment degradation notice missing. | Tablet padding misalignment; missing tooltip on tag color picker. | Schedule for current/next sprint. |
| **S4 — Low (Cosmetic)** | Copy typo, minor animation timing, non-blocking deprecation warning. | Minor spacing variance. | Backlog. |

---

## 7. Execution Runbook (Windows PowerShell)

```powershell
# 1. Backend Unit, Security & >= 80% Coverage Gate
Set-Location 'c:\Users\sandi\Documents\AI\Prism 2.0\backend'
..\.venv\Scripts\pytest.exe -m "not integration and not benchmark" --cov=app.services --cov=app.repositories --cov-report=term-missing --cov-fail-under=80

# 2. Backend Real Postgres/Redis Integration & Micro-Benchmarks
..\.venv\Scripts\pytest.exe -m "integration or benchmark" -v

# 3. Frontend Component Unit Tests & Production Build Check
Set-Location 'c:\Users\sandi\Documents\AI\Prism 2.0\frontend'
npm run test:unit
npm run build

# 4. Playwright E2E & Accessibility Suite (start QA backend + Next.js first)
Set-Location 'c:\Users\sandi\Documents\AI\Prism 2.0'
.\.venv\Scripts\python.exe tests\performance\qa_backend_server.py   # Terminal 1 (mock LLM + deterministic Docling stub)
Set-Location 'c:\Users\sandi\Documents\AI\Prism 2.0\frontend'
npm run start -- -p 3000                                             # Terminal 2
npm run test:e2e                                                     # Terminal 3

# 5. Locust Performance Smoke / Nominal / Upload / Stress Suites
Set-Location 'c:\Users\sandi\Documents\AI\Prism 2.0'
.\tests\performance\run_perf.ps1 -Profile smoke

# 6. AI Pipeline Stage & Memory Profiler (mock CI mode or --live-llm)
.\.venv\Scripts\python.exe tests\performance\pipeline_benchmark.py --mode mock --iterations 3
```
