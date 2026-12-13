<a id="top"></a>

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-banner-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/assets/hero-banner-light.svg" />
  <img alt="Prism 2.0 — AI Research Intelligence Platform" src="docs/assets/hero-banner-light.svg" width="100%" />
</picture>

<br />

[![CI & Regression Gate](https://img.shields.io/github/actions/workflow/status/sandil2003/Prism2.0/ci-deploy.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=CI%20Gate)](https://github.com/sandil2003/Prism2.0/actions/workflows/ci-deploy.yml)
[![Tests](https://img.shields.io/badge/Regression%20Tests-96%20Passing-1EB36E?style=flat-square&logo=pytest&logoColor=white)](#testing-and-ci)
[![Schema](https://img.shields.io/badge/Database-25%20Tables%20%C2%B7%20EERV3-248FAD?style=flat-square&logo=postgresql&logoColor=white)](backend/docs/eer/EERV3.md)
[![License](https://img.shields.io/badge/License-MIT-D89617?style=flat-square)](#license)

[![Next.js](https://img.shields.io/badge/Next.js-16.3-000000?style=flat-square&logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19.2-20232A?style=flat-square&logo=react&logoColor=61DAFB)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Async%20Python%203.11+-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL%2016-pgvector-4169E1?style=flat-square&logo=postgresql&logoColor=white)](https://github.com/pgvector/pgvector)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind%20CSS-4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)

<br />

**Turn dense academic PDFs into profile-calibrated comprehension, mathematical intuition, and curated research workspaces.**

[Product Demo](#product-demo) · [Core Capabilities](#core-capabilities) · [AI Architecture](#pure-2-call-ai-pipeline-architecture) · [Tech Stack](#tech-stack) · [Quick Start](#quick-start) · [API & Schema](#architecture-and-schema-reference) · [Testing & CI](#testing-and-ci)

</div>

<p align="center">
  <img src="docs/assets/prism-divider.svg" alt="" width="100%" />
</p>

## Product Demo

Prism 2.0 ingests research papers via **PDF upload**, **arXiv ID**, or **DOI**, extracts structured layout, equations, and key figures, and synthesizes one cohesive, paper-faithful Comprehension Document calibrated to your academic level, math comfort, and preferred explanation style.

<div align="center">

<!--
  Tip for GitHub native HTML5 video player:
  Drag & drop `frontend/public/videos/prism-showcase.mp4` into the GitHub web README editor
  to get a hosted `https://github.com/user-attachments/assets/...` URL if you also want scrubbable playback.
-->

<a href="https://github.com/sandil2003/Prism2.0/raw/main/frontend/public/videos/prism-showcase.mp4" title="Watch Full HD Showcase Video (1280x720 MP4)">
  <img src="docs/assets/prism-showcase.gif" alt="Prism 2.0 Interactive Product Showcase" width="88%" />
</a>

<br /><br />

[![Watch Full HD Video](https://img.shields.io/badge/%E2%96%B6%20Watch%20Full%20HD%20Demo%20Video-1280%C3%97720%20MP4-BF1E4B?style=for-the-badge)](https://github.com/sandil2003/Prism2.0/raw/main/frontend/public/videos/prism-showcase.mp4)
&nbsp;
[![Explore EER Schema](https://img.shields.io/badge/View%20Database%20EERV3-25%20Tables-248FAD?style=for-the-badge)](backend/docs/eer/EERV3.md)

</div>

### Workspace Walkthrough

<table>
  <tr>
    <td width="33.3%" align="center" valign="top">
      <img src="docs/assets/preview-parsing.png" alt="01 — Layout-Aware Document Parsing" width="100%" />
      <br />
      <strong>01 · Layout-Aware Parsing</strong>
      <br />
      <sub>Single-pass extraction of Markdown, tables, native LaTeX formulas, and downscaled WebP figures.</sub>
    </td>
    <td width="33.3%" align="center" valign="top">
      <img src="docs/assets/preview-comprehension.png" alt="02 — Adaptive Comprehension Document" width="100%" />
      <br />
      <strong>02 · Adaptive Summary Reader</strong>
      <br />
      <sub>Paper-faithful 4–8 section synthesis calibrated to your profile hash with inline figures and KaTeX.</sub>
    </td>
    <td width="33.3%" align="center" valign="top">
      <img src="docs/assets/preview-library.png" alt="03 — Manual Paper Bank and Research Projects" width="100%" />
      <br />
      <strong>03 · Paper Bank &amp; Projects</strong>
      <br />
      <sub>100% manual <code>Topic → Year</code> folders, Zotero-style reference projects, structured notes, and BibTeX/RIS export.</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/assets/prism-divider.svg" alt="" width="100%" />
</p>

## Core Capabilities

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🔴 Adaptive Paper-Faithful Summary</h3>
      <ul>
        <li><strong>Profile-Calibrated Depth</strong>: Adapts tone, jargon, and rigor to your academic level, domain familiarity, math comfort, and style (<code>profile_hash</code>).</li>
        <li><strong>Bounded Fidelity (4–8 Sections)</strong>: Mirrors the paper's true structure while staying concise, verified deterministically by <code>ValidationAgent</code>.</li>
        <li><strong>Multimodal Grounding</strong>: Attaches top filtered figures (<code>&le; 1024px</code> WebP) directly to the synthesizer and enforces valid figure references.</li>
        <li><strong>Instant Cache &amp; Exports</strong>: Cached per <code>(paper_id, profile_hash)</code> with one-click Markdown and PDF export.</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h3>🟡 Mathematical Intuition &amp; Visual Plots</h3>
      <ul>
        <li><strong>Native Formula Extraction</strong>: Extracts and normalizes up to 10 key equations per paper directly from parsed structure with clean KaTeX rendering.</li>
        <li><strong>Executable Visual Tooling</strong>: <code>GraphGeneratorTool</code> renders real NumPy, SymPy, and Matplotlib SVGs (functions, probability distributions, data flows, and conceptual diagrams).</li>
        <li><strong>Deep Symbol Breakdown</strong>: Explains variables, intuition, parameter sensitivity, and how each formula drives the paper's method.</li>
        <li><strong>Related Works &amp; Gaps</strong>: Grounded via deterministic OpenAlex, Semantic Scholar, and Wikipedia/Web concept enrichment.</li>
      </ul>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🟢 Paper Bank, Projects &amp; Notes</h3>
      <ul>
        <li><strong>Zero-AI Paper Bank</strong>: Strictly user-managed <code>Topic → Year</code> folder hierarchy with safe delete (papers return to Unfiled, never lost).</li>
        <li><strong>Single Source of Truth</strong>: Zotero-style Research Projects link papers via references (<code>ProjectPaper</code>)—never duplicating PDFs, embeddings, or results.</li>
        <li><strong>Collections, Tags &amp; Exports</strong>: Nested sub-collections, color-coded tags, reading statuses, and one-click <strong>BibTeX / RIS</strong> bibliography exports.</li>
        <li><strong>Structured Paper Notes</strong>: Built-in and custom Markdown + KaTeX note templates with versioned schema snapshots and full-text search.</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h3>🔵 BYOK Keys, Security &amp; Telemetry</h3>
      <ul>
        <li><strong>Multi-Provider BYOK</strong>: Bring your own <strong>Gemini</strong>, <strong>OpenAI</strong>, or <strong>Anthropic</strong> keys (Fernet-encrypted at rest) or run local <strong>Ollama</strong> / <strong>Mock</strong> mode.</li>
        <li><strong>Real-Time Job Streaming</strong>: Live Server-Sent Events (<code>SSE</code>) progress pills with automatic orphan-job recovery and dual-plane QStash dispatch support.</li>
        <li><strong>Persistent Usage &amp; RPM Panel</strong>: User-scoped token consumption and rolling RPM analytics that persist even after deleting papers.</li>
        <li><strong>Hardened Multi-Tenancy</strong>: Argon2id passwords, rotating refresh-token families, OAuth 2.0, <code>%PDF-</code> magic-byte checks, and per-user SHA-256 deduplication.</li>
      </ul>
    </td>
  </tr>
</table>

> [!NOTE]
> **Roadmap Preview**: The interactive multi-ring **Citation Constellation Map** (`CitationMapView`) is implemented and regression-tested behind a feature flag (`COMING SOON`) for the upcoming **v2.1** release.

<p align="center">
  <img src="docs/assets/prism-divider.svg" alt="" width="100%" />
</p>

## Pure 2-Call AI Pipeline Architecture

Instead of chaining 5–6 expensive, high-latency LLM calls per paper, Prism 2.0 uses a **Pure 2-Call Planner + Deterministic Tools Architecture** orchestrated by `OrchestratorAgent`:

1. **LLM Call #1 — `PlannerAgent` (`FAST` Tier)**: Inspects a compact paper manifest + reader `BackgroundProfileVO` and outputs a paper-faithful `ExecutionPlan` (4–8 sections + targeted search queries).
2. **Parallel Zero-LLM Evidence Workers (`0` LLM Calls)**: `RelatedWorksGapsAgent` and `MathVisualAgent` deterministically execute `AcademicLiteratureSearchTool` (OpenAlex + Semantic Scholar), `WebConceptSearchTool`, `CitationMetadataEnricherTool`, and `SectionEvidenceTool` to assemble a verified Evidence Dossier.
3. **LLM Call #2 — `ComprehensionAgent` (`PRIMARY` Multimodal Tier)**: Consumes the `ExecutionPlan`, Evidence Dossier, paper Markdown, and filtered figures in a **single prefix-cache-ordered call** to produce the unified Summary, Math Intuition, and Future Work output.
4. **Zero-LLM Finalization (`0` LLM Calls)**: `GraphGeneratorTool` renders SymPy/Matplotlib SVGs, and `ValidationAgent` deterministically auto-repairs & checks 5 rules (section bounds, figure IDs, page bounds, LaTeX balance, lexical grounding).

```mermaid
flowchart LR
    IN["PDF Upload / arXiv / DOI"] --> PARSE["DoclingParsingStage<br/>Markdown · Formulas · Citations"]
    PARSE --> FIG["FigureFilterStage<br/>WebP <= 1024px · Top 10"]
    PARSE -. "Parallel Async" .-> RAG["ChunkingStage -> EmbeddingStage<br/>pgvector PaperChunk Index"]

    FIG --> PLAN["LLM Call #1 · PlannerAgent<br/>FAST Tier -> ExecutionPlan"]

    PLAN --> TOOLS["Zero-LLM Specialist Workers<br/>OpenAlex · Semantic Scholar · Web<br/>Section Evidence · Equation Cap"]
    TOOLS --> SYNTH["LLM Call #2 · ComprehensionAgent<br/>PRIMARY Multimodal · Unified Output"]

    SYNTH --> FINAL["Zero-LLM Finalization<br/>GraphGeneratorTool SVGs<br/>5-Rule ValidationAgent"]
    FINAL --> DB[("PostgreSQL 16<br/>25 Tables + pgvector")]
    FINAL --> SSE["Redis Pub/Sub -> SSE Stream"]
```

> [!IMPORTANT]
> **Non-Negotiable Engineering Invariants**
> - **Paper-Faithful Contract**: Output is strictly bounded to `4 <= section_count <= 8`, deterministically validated and auto-repaired with zero extra validator LLM calls.
> - **Zero System Interference in Paper Bank**: `bank_folders` (`Topic → Year`) is 100% user-managed; no agent or worker may auto-create, rename, or move folders.
> - **Single Source of Truth**: Linking papers to `ResearchProject` creates lightweight `ProjectPaper` references without duplicating PDFs, chunks, or analysis results.
> - **Clean OOP & Layered DI**: Strict `Route → I*Service → I*Repository → ORM Model` boundaries with constructor dependency injection and immutable `@dataclass(frozen=True)` value objects.

<p align="center">
  <img src="docs/assets/prism-divider.svg" alt="" width="100%" />
</p>

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Frontend** | Next.js `16.3.1` (App Router + `proxy.ts`), React `19.2.8`, TypeScript `5`, Tailwind CSS `4`, SWR, KaTeX, Lucide React |
| **Backend** | FastAPI (Async Python `3.11+`), Pydantic v2, Async SQLAlchemy 2 + `asyncpg`, Uvicorn, PyJWT, `argon2-cffi`, Fernet (`cryptography`) |
| **AI & Document Engine** | `google-genai`, LangChain (`openai`, `anthropic`), Ollama, Docling (layout + TableFormer + formulas), PyMuPDF, Pillow, SymPy, Matplotlib |
| **Data & Infrastructure** | PostgreSQL 16 + `pgvector`, Redis 7 (with `InMemoryCacheService` fallback), Local Disk or S3-compatible storage (Backblaze B2 / R2), Upstash QStash |
| **Quality & Testing** | Pytest + `pytest-asyncio` + `aiosqlite`, Vitest + React Testing Library, Playwright + `@axe-core/playwright`, GitHub Actions CI |

<p align="center">
  <img src="docs/assets/prism-divider.svg" alt="" width="100%" />
</p>

## Quick Start

### Prerequisites
- **Docker** & **Docker Compose** (for PostgreSQL 16 + `pgvector` and Redis 7)
- **Python 3.11 or 3.12** (recommended for Docling)
- **Node.js 20+** (22 LTS recommended) & `npm`

### 1. Clone & Configure Environment

```bash
git clone https://github.com/sandil2003/Prism2.0.git
cd Prism2.0
cp .env.example .env
```

> [!TIP]
> **Zero-API-Key Local Mode**: Leave `LLM_PROVIDER=mock` and `EMBEDDING_PROVIDER=mock` in `.env` to test the entire end-to-end ingestion, UI, Paper Bank, Projects, and Notes experience offline with zero API cost. Set `LLM_PROVIDER=gemini` (or `openai` / `anthropic` / `ollama`) and add your `LLM_API_KEY` for live AI analysis—or add keys per user inside **Settings → API Keys (BYOK)**.

### 2. Start PostgreSQL (`pgvector`) & Redis

```bash
docker-compose up -d
```
<sub>Starts PostgreSQL on <code>localhost:5433</code> and Redis on <code>localhost:6379</code>.</sub>

### 3. Run the FastAPI Backend

```bash
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install -r backend/requirements.txt
uvicorn backend.app.main:app --reload --port 8000
```
<sub>API available at <code>http://localhost:8000</code> · Interactive Swagger docs at <code>http://localhost:8000/docs</code> · Health probes at <code>/healthz</code> &amp; <code>/readyz</code>.</sub>

### 4. Run the Next.js Frontend

```bash
cd frontend
npm install
npm run dev
```
<sub>Web application available at <code>http://localhost:3000</code>.</sub>

<details>
<summary><strong>Environment Variables Reference (.env)</strong></summary>

<br />

| Category | Key Variables | Default / Options |
| :--- | :--- | :--- |
| **Database & Cache** | `DATABASE_URL`, `SYNC_DATABASE_URL`, `REDIS_URL` | Postgres `:5433` (`pgvector`), Redis `:6379` |
| **Primary LLM Tier** | `LLM_PROVIDER`, `LLM_MODEL`, `LLM_API_KEY`, `LLM_THINKING_MODE` | `mock \| gemini \| openai \| anthropic \| ollama` · thinking `off \| low \| medium \| high` |
| **Fast LLM Tier** | `LLM_FAST_PROVIDER`, `LLM_FAST_MODEL`, `LLM_FAST_API_KEY` | Optional fast tier for `PlannerAgent` |
| **AI Gateway & Guards** | `AI_GATEWAY_BASE_URL`, `MAX_PROMPT_CHARS`, `DAILY_ANALYSIS_LIMIT_PER_USER` | `32000` chars · `25` analyses/day/user |
| **Document Parsing** | `DOCLING_ENABLED`, `DOCLING_DO_OCR`, `DOCLING_DO_FORMULA_ENRICHMENT`, `MAX_LLM_FIGURES` | `true`, conditional OCR, max `10` figures (`WEBP`) |
| **Storage Backend** | `STORAGE_BACKEND`, `STORAGE_DIR`, `S3_ENDPOINT_URL`, `S3_BUCKET_NAME` | `local \| s3` (Backblaze B2 / Cloudflare R2) |
| **Security & Auth** | `SECRET_KEY`, `API_KEY_ENCRYPTION_KEY`, `ALLOWED_ORIGINS`, `TURNSTILE_SECRET_KEY` | HS256 JWT + Fernet BYOK cipher |
| **Job Dispatch** | `JOB_DISPATCHER`, `QSTASH_TOKEN`, `PUBLIC_BACKEND_URL`, `INTERNAL_WORKER_SECRET` | `inprocess \| qstash` |

</details>

<p align="center">
  <img src="docs/assets/prism-divider.svg" alt="" width="100%" />
</p>

## Architecture and Schema Reference

| Document | Description |
| :--- | :--- |
| [**Database EER Diagram (`EERV3`)**](backend/docs/eer/EERV3.md) | Complete color-coded Extended ER diagram covering all **25 tables**, **232 columns**, **40 FK relationships**, indexes, and cascade rules |
| [**AI Agent Architecture**](docs/AI_AGENT_ARCHITECTURE.md) | Detailed multi-agent orchestration, tool registry, and LLM provider pool documentation |
| [**Software Requirements (`SRS`)**](docs/SRS.md) | Formal `PRISM-SRS-2.0` specification covering functional & non-functional requirements |
| [**Test Plan & Cases**](docs/TEST_PLAN.md) | QA strategy, security checks, and regression test coverage matrix ([`TEST_CASES.md`](docs/TEST_CASES.md)) |
| [**Zero-Card Deployment Runbook**](deploy/PLAN2_ZEROCARD_RUNBOOK.md) | Step-by-step cloud deployment guide (Cloudflare Workers, Render Docker, Neon, Backblaze B2, Upstash) |

<details>
<summary><strong>REST &amp; SSE API Surface (<code>/api/v1</code>)</strong></summary>

<br />

| Domain | Prefix | Key Endpoints |
| :--- | :--- | :--- |
| **Authentication** | `/api/v1/auth` | `POST /signup`, `/login`, `/refresh`, `/logout`, `/verify-email`, `/forgot-password`, `/reset-password`, `GET /oauth/{provider}`, `GET /me` |
| **User Profile** | `/api/v1/profile` | `POST /onboarding`, `GET /background`, `PUT /background` |
| **BYOK API Keys** | `/api/v1/settings/api-keys` | `GET /`, `PUT /{provider}`, `POST /{provider}/activate`, `POST /{provider}/validate`, `DELETE /{provider}` |
| **Paper Bank** | `/api/v1/bank` | `GET/POST /folders`, `PATCH/DELETE /folders/{id}`, `GET /folders/{id}/papers`, `GET /unfiled` |
| **Papers** | `/api/v1/papers` | `POST /upload`, `/upload-url`, `/confirm-upload`, `/import`, `GET/DELETE /{id}`, `PATCH /{id}/move`, `/{id}/metadata`, `GET /{id}/sections`, `/{id}/citations` |
| **Jobs & SSE** | `/api/v1/jobs` | `GET /active`, `GET /{job_id}`, `GET /{job_id}/events` (SSE stream) |
| **Analysis Results** | `/api/v1/results` | `GET /{paper_id}`, `POST /{paper_id}/regenerate`, `GET /{paper_id}/export`, `GET /{paper_id}/figures/{figure_id}/image` |
| **Projects & Tags** | `/api/v1/projects`, `/tags` | Full CRUD for projects, nested collections, paper links, tags, and `GET /projects/{id}/export?format=bibtex\|ris` |
| **Structured Notes** | `/api/v1/note-templates`, `/notes` | Template CRUD, paper note CRUD, `GET /notes/search`, `GET /notes/{id}/export` |
| **Token & RPM Usage** | `/api/v1/usage` | `GET /summary` (rolling `15m`, `1h`, `24h`, `7d`, `all` windows + RPM buckets) |

</details>

<details>
<summary><strong>Repository Structure</strong></summary>

<br />

```text
Prism 2.0/
├── .github/workflows/ci-deploy.yml   # Automated backend + frontend regression & build gate
├── backend/
│   ├── Dockerfile                    # Hardened multi-stage Python 3.12 runtime image
│   ├── docs/eer/                     # Immutable versioned EER snapshots (EERV1..EERV3)
│   └── app/
│       ├── api/routes/               # 12 FastAPI route modules + central DI container
│       ├── agents/                   # Planner, Comprehension, Math, RelatedWorks, Validator
│       ├── core/                     # Config, Argon2id/JWT security, Fernet cipher, Redis cache
│       ├── database/models/          # 25 SQLAlchemy 2 async ORM models across 5 modules
│       ├── domain/value_objects.py   # Immutable frozen dataclasses & provider catalogs
│       ├── providers/                # Gemini, OpenAI, Anthropic, Ollama, Mock & Research APIs
│       ├── repositories/             # I*Repository interfaces & SQLAlchemy implementations
│       ├── services/                 # Business services, Docling parser, planning tools, SymPy graphs
│       └── workers/                  # Async 2-call pipeline orchestrator & QStash dispatcher
├── frontend/
│   ├── proxy.ts                      # Next.js 16 edge auth gate
│   ├── app/                          # App Router landing, auth, onboarding & main workspaces
│   ├── components/                   # Reader, Math Intuition, Paper Bank, Projects, Notes, Usage
│   ├── lib/api/                      # Single-flight JWT refresh HTTP client, SWR hooks & types
│   └── public/videos/                # Rendered HyperFrames product showcase video & poster
├── test/
│   ├── backend/                      # 52 async pytest regression & security tests
│   └── frontend/                     # 44 Vitest + RTL component & responsive regression tests
├── docs/                             # Assets, SRS, AI Agent Architecture, Test Plan & Cases
├── deploy/                           # Zero-Card cloud deployment runbook
├── docker-compose.yml                # Local PostgreSQL (pgvector) + Redis stack
└── render.yaml                       # Render Blueprint configuration
```

</details>

<p align="center">
  <img src="docs/assets/prism-divider.svg" alt="" width="100%" />
</p>

## Testing and CI

Every pull request and push to `main` is verified by the unified regression suite in [`.github/workflows/ci-deploy.yml`](.github/workflows/ci-deploy.yml) (**96 tests** across backend & frontend):

```bash
# Backend regression suite (52 tests — isolated in-memory SQLite + mock providers)
pytest -v

# Security-focused backend tests (auth lockout, tenant isolation, upload hardening, worker secret)
pytest -m security -v

# Frontend regression suite (44 tests), lint & production build
cd frontend
npm run test:regression
npm run lint
npm run build
```

<details>
<summary><strong>Cloud Deployment Overview (Split-Plane Architecture)</strong></summary>

<br />

Prism 2.0 is designed for clean split-plane cloud deployment:
- **Frontend**: Cloudflare Workers (`vinext`) or Vercel (`frontend/`)
- **Backend API & Worker**: Containerized FastAPI (`backend/Dockerfile`, `render.yaml`) with `/healthz` and `/readyz` probes
- **Database & Vector Store**: Neon Serverless PostgreSQL with `pgvector`
- **Cache & Durable Queue**: Upstash Redis + Upstash QStash (`JOB_DISPATCHER=qstash`)
- **Object Storage**: S3-compatible private bucket (Backblaze B2 / Cloudflare R2 via SigV4 presigned URLs)

See [`deploy/PLAN2_ZEROCARD_RUNBOOK.md`](deploy/PLAN2_ZEROCARD_RUNBOOK.md) for the complete provisioning guide.

</details>

<p align="center">
  <img src="docs/assets/prism-divider.svg" alt="" width="100%" />
</p>

## License

This project is licensed under the **MIT License**.

<div align="center">
  <br />
  <a href="#top">
    <img src="https://img.shields.io/badge/%E2%86%91%20Back%20to%20Top-161B26?style=flat-square" alt="Back to Top" />
  </a>
</div>
