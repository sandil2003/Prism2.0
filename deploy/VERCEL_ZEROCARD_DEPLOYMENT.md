# Prism 2.0 — Live Zero-Credit-Card Deployment Guide (Vercel + Neon + Upstash)

> **100% Free, Zero-Credit-Card Production Stack ($0/month)**
> Deployed from Git branch **`Deploy`** with zero changes required for local development (local dev continues using **Docling** + local Postgres/storage).

---

## 1. Architecture Overview

| Layer | Provider & Plan | Live Resource / Region | Free Quota | Credit Card? |
| :--- | :--- | :--- | :--- | :---: |
| **Frontend** | **Vercel Hobby** (Next.js `16.3.1`) | `https://prism2-0-frontend.vercel.app` (Root: `frontend`) | 100 GB egress, 1M invocations/mo | **No** |
| **Backend API & Worker** | **Vercel Hobby** (Python `3.12` FastAPI) | `https://prism2-0-backend.vercel.app` (Root: `backend`) | **2 GB RAM**, **300s** Fluid Compute | **No** |
| **Database** | **Neon Free** (Lakebase Postgres + `pgvector`) | `prism_db` (`crimson-boat-60025992`, `ap-southeast-1`) | 1 GB storage, 100 CU-hrs/mo | **No** |
| **Object Storage** | **Neon Free Object Storage** (S3-compatible) | Private bucket `prism-papers` (`ap-southeast-1`) | **5 GB** included with Neon project | **No** |
| **Cache & Quotas** | **Upstash Redis Free** | `prismredis` (`ap-southeast-1`, TLS) | 500K commands/mo, 250 MB | **No** |
| **Durable Job Queue** | **Upstash QStash Free** | `https://qstash-us-east-1.upstash.io` | 1,000 messages/day, 15-min timeout | **No** |
| **PDF Parsing (Prod)** | **LlamaParse Free** (API v2) + PyMuPDF figures | `cost_effective` tier (0 MB local ML RAM) | 10,000 credits/mo (~3,333 pages/mo) | **No** |
| **PDF Parsing (Local)** | **Docling** (kept untouched) | Local `.venv` (`DOCLING_ENABLED=true`) | Unlimited local | **No** |
| **LLM Inference** | **Google AI Studio (Gemini Free)** + BYOK | `gemini-2.5-flash` + `gemini-2.5-flash-lite` | Free RPM/RPD + user BYOK keys | **No** |
| **Bot Protection** | **Cloudflare Turnstile** (Managed) | Protects `/signup` & `/login` | Unlimited free | **No** |

---

## 2. Key Codebase Files Supporting This Deployment

- **Backend Vercel Entrypoint & Config**:
  - `backend/pyproject.toml` — Lean production dependencies for Vercel's `uv` Python builder (< 500 MB bundle limit; omits `docling`, `uvicorn`, `alembic`, and `langchain*` while keeping `backend/requirements.txt` & `backend/requirements-docling.txt` intact for local dev).
  - `backend/.python-version` — Pins Python `3.12`.
  - `backend/vercel.json` — Configures `maxDuration: 300` for `app/main.py`.
  - `backend/api/index.py` — Serverless ASGI wrapper setting `/tmp/storage` and `MPLBACKEND=Agg`.
- **Cloud Services Integration**:
  - `backend/app/database/session.py` — Auto-normalizes raw Neon `postgresql://...?sslmode=require&channel_binding=require` URLs to `postgresql+asyncpg://...?ssl=require` with `statement_cache_size=0` for Neon PgBouncer (`-pooler`).
  - `backend/app/services/storage/file_storage_service.py` & `s3_storage_service.py` — Pure SigV4 path-style S3 client resolving Neon's `AWS_ENDPOINT_URL_S3`, `AWS_REGION`, `AWS_ACCESS_KEY_ID`, and `AWS_SECRET_ACCESS_KEY`.
  - `backend/app/services/document_parser/llamaparse_parser.py` — Pure `httpx` LlamaParse v2 parser + lightweight `PyMuPDFFigureExtractor` (~30 MB RAM), keeping `DoclingDocumentParser` untouched as local default.
  - `backend/app/core/cache.py` — Upstash Redis TLS client with 30s circuit-breaker reconnect recovery.
  - `backend/app/api/routes/jobs.py` — 15s SSE keepalive heartbeats + `X-Accel-Buffering: no`.
  - `frontend/components/auth/TurnstileWidget.tsx` + `backend/app/core/security.py` — Explicit-render Cloudflare Turnstile with single-use token reset, action verification (`signup`/`login`), and hostname allowlist.
- **Neon IaC**:
  - `neon.ts` — Declares private `prism-papers` bucket (`neon deploy` provisions it and pulls `AWS_*` credentials).

---

## 3. Environment Variables Reference

### Backend (`prism2-0-backend` on Vercel — Root Directory: `backend`)

| Variable | Value / Source | Notes |
| :--- | :--- | :--- |
| `ENVIRONMENT` | `production` | Enables fail-fast security checks & `Secure` cookies |
| `STORAGE_DIR` | `/tmp/storage` | Vercel filesystem is read-only outside `/tmp` |
| `MPLBACKEND` | `Agg` | Headless Matplotlib rendering |
| `PDF_PARSER_BACKEND` | `llamaparse` | Uses LlamaParse API v2 in prod |
| `DOCLING_ENABLED` | `false` | Keeps bundle < 500 MB |
| `LLAMAPARSE_TIER` | `cost_effective` | ~3,333 free pages/mo (`fast` = 10,000 pages/mo) |
| `LLAMAPARSE_VERSION` | `latest` | Latest LlamaParse v2 engine |
| `LLAMAPARSE_API_KEY` | From https://cloud.llamaindex.ai | Sensitive |
| `STORAGE_BACKEND` | `s3` | Uses Neon S3 Object Storage |
| `S3_BUCKET_NAME` | `prism-papers` | Provisioned via `neon.ts` |
| `AWS_REGION` | `ap-southeast-1` | Co-located with Neon DB |
| `AWS_ENDPOINT_URL_S3` | From `neon deploy` / `.env` | Branch S3 endpoint |
| `AWS_ACCESS_KEY_ID` | From `neon deploy` / `.env` | Sensitive |
| `AWS_SECRET_ACCESS_KEY` | From `neon deploy` / `.env` | Sensitive |
| `DATABASE_URL` | Neon pooled (`-pooler`) URL | Auto-normalized for `asyncpg` |
| `SYNC_DATABASE_URL` | Neon direct (`DATABASE_URL_UNPOOLED`) URL | Sensitive |
| `REDIS_URL` | Upstash `rediss://...` URL | `prismredis` (`ap-southeast-1`) |
| `JOB_DISPATCHER` | `qstash` | Durable async worker callbacks |
| `QSTASH_URL` | `https://qstash-us-east-1.upstash.io` | Upstash QStash regional endpoint |
| `QSTASH_TOKEN` | From Upstash Console → QStash | Sensitive |
| `LLM_PROVIDER` | `gemini` | Google AI Studio |
| `LLM_MODEL` | `gemini-2.5-flash` | Primary synthesis model |
| `LLM_FAST_MODEL` | `gemini-2.5-flash-lite` | Fast planner model |
| `LLM_THINKING_MODE` | `medium` | Configurable (`off`/`low`/`medium`/`high`) |
| `LLM_API_KEY` | From https://aistudio.google.com | Sensitive |
| `EMBEDDING_PROVIDER` | `mock` | Zero local ML RAM |
| `MAX_FILE_SIZE_MB` | `25` | Safe free-tier cap |
| `DAILY_ANALYSIS_LIMIT_PER_USER` | `10` | Protects Gemini free quota (BYOK exempt) |
| `SECRET_KEY` | Random ≥ 32 chars | JWT signing secret |
| `API_KEY_ENCRYPTION_KEY` | Random ≥ 32 chars | Fernet key for BYOK user keys |
| `INTERNAL_WORKER_SECRET` | Random ≥ 32 chars | Authenticates QStash `/internal/jobs/execute` |
| `PUBLIC_BACKEND_URL` | `https://prism2-0-backend.vercel.app` | No trailing slash |
| `ALLOWED_ORIGINS` | `["https://prism2-0-frontend.vercel.app"]` | JSON array string |
| `TURNSTILE_SECRET_KEY` | From Cloudflare Turnstile widget | Sensitive |
| `TURNSTILE_ALLOWED_HOSTNAMES` | `prism2-0-frontend.vercel.app` | Exact hostname, no `https://` |

> **Important Backend Setting:** In `prism2-0-backend` → **Settings → Deployment Protection**, keep **Vercel Authentication** turned **Off** for Production so Upstash QStash and the frontend rewrite proxy can reach `/api/v1/*`.

### Frontend (`prism2-0-frontend` on Vercel — Root Directory: `frontend`)

| Variable | Type | Value |
| :--- | :--- | :--- |
| `NEXT_PUBLIC_API_URL` | Config | `/api/v1` |
| `NEXT_PUBLIC_DIRECT_UPLOAD` | Config | `true` |
| `BACKEND_INTERNAL_URL` | Secret/Plain | `https://prism2-0-backend.vercel.app` |
| `NEXT_PUBLIC_TURNSTILE_SITE_KEY` | **Config** *(not Sensitive)* | Cloudflare Turnstile Site Key |

---

## 4. Redeployment & Branch Workflow

- Both Vercel projects track the **`Deploy`** branch (**Settings → Environments → Production → Branch Tracking = `Deploy`**).
- Pushing to `origin Deploy` automatically redeploys both `prism2-0-backend` and `prism2-0-frontend`.
- Whenever you change a `NEXT_PUBLIC_*` variable on `prism2-0-frontend`, always trigger a **Redeploy** so the new value is baked into the client bundle.
- Always use the permanent production URLs (`https://prism2-0-frontend.vercel.app` and `https://prism2-0-backend.vercel.app`) rather than hashed per-deployment snapshot URLs.

---

## 5. Local Development (Unchanged)

Local development continues to work identically without touching production settings:
```powershell
docker-compose up -d
.\.venv\Scripts\uvicorn.exe backend.app.main:app --reload --port 8000
cd frontend; npm run dev
```
- Local `.env` keeps `DOCLING_ENABLED=true`, `PDF_PARSER_BACKEND=auto`, `JOB_DISPATCHER=inprocess`, and blank `TURNSTILE_SECRET_KEY`.
- `.env` and `.env.production` are both gitignored.
