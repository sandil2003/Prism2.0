# Prism 2.0 — Zero-Credit-Card Deployment Runbook ($0/month)

> **100% Free, Zero-Credit-Card Production Stack ($0/month)**
> **Frontend:** Vercel Hobby (Next.js 16.3.1 native)
> **Backend API & Worker:** Render Free Docker (512 MB RAM, `--workers 1`)
> **PDF Parser (Production):** LlamaParse API v2 Free Tier (`cost_effective`, 10,000 credits/mo, 0 MB local ML RAM) + local PyMuPDF figure extraction
> **PDF Parser (Local Dev):** Docling (`DOCLING_ENABLED=true`, unchanged!)
> **Database:** Neon Free Postgres (`pgvector`, 1 GB storage, 100 CU-hrs/mo)
> **Object Storage:** Backblaze B2 Private Bucket (10 GB free, direct browser SigV4 PUT)
> **Cache & Queue:** Upstash Redis (500K cmds/mo) + Upstash QStash (1,000 msgs/day)
> **Bot Protection & LLM:** Cloudflare Turnstile + Cloudflare AI Gateway + Google AI Studio Gemini Free Tier

---

## Local Development Guarantee (Zero Changes Required)

Your local workflow remains **100% identical** to before:
- `.env` keeps `DOCLING_ENABLED=true`, `PDF_PARSER_BACKEND=auto`, `STORAGE_BACKEND=local`, `JOB_DISPATCHER=inprocess`, and blank `TURNSTILE_SECRET_KEY`.
- Locally, `build_document_parser()` continues using `DoclingDocumentParser` untouched.
- If setting up a brand-new local venv in the future, install Docling with:
  ```bash
  pip install -r backend/requirements.txt -r backend/requirements-docling.txt -r backend/requirements-test.txt
  ```
- Run locally as usual:
  ```bash
  docker-compose up -d
  uvicorn backend.app.main:app --reload --port 8000
  cd frontend && npm run dev
  ```

---

## Step 1 — Provision Free Accounts (Zero Credit Card Required)

### 1.1 Neon Postgres (`pgvector`)
1. Sign up at https://neon.tech (no credit card) and create a project (`prism_db`).
2. Copy the **Pooled** (`-pooler`) connection string for `DATABASE_URL` and the **Direct** connection string for `SYNC_DATABASE_URL`:
   - `DATABASE_URL=postgresql+asyncpg://<user>:<pass>@<ep-pooler-host>/<db>?ssl=require`
   - `SYNC_DATABASE_URL=postgresql://<user>:<pass>@<ep-direct-host>/<db>?sslmode=require`
   *(Note: `backend/app/database/session.py` automatically disables asyncpg prepared statement caching (`statement_cache_size=0`) for PgBouncer compatibility and enables `pgvector` on startup.)*

### 1.2 Backblaze B2 Private Bucket (10 GB Free, Zero Card)
1. Sign up at https://www.backblaze.com/cloud-storage (no credit card).
2. Create a **Private** bucket (e.g., `prism-papers-prod`). **Do not** make it public — private buckets require no credit card.
3. Under **Bucket Settings -> CORS Rules**, set a custom CORS rule allowing browser `PUT` from your Vercel domain (and update once your Vercel URL is assigned):
   ```json
   [
     {
       "corsRuleName": "prismVercelDirectUpload",
       "allowedOrigins": ["https://<your-app>.vercel.app"],
       "allowedOperations": ["s3_put", "s3_get", "s3_head"],
       "allowedHeaders": ["content-type", "x-amz-*"],
       "exposeHeaders": ["ETag"],
       "maxAgeSeconds": 3600
     }
   ]
   ```
4. Under **Application Keys -> Add a New Application Key**, scope it to your bucket with Read & Write permissions and save:
   - `S3_ENDPOINT_URL=https://s3.<region>.backblazeb2.com` (check your bucket's Endpoint in B2 dashboard)
   - `S3_REGION=<region>` (e.g., `us-west-004`)
   - `S3_BUCKET_NAME=<bucket-name>`
   - `S3_ACCESS_KEY_ID=<keyID>`
   - `S3_SECRET_ACCESS_KEY=<applicationKey>`

### 1.3 LlamaParse Free Tier (10,000 Credits/Month, Zero Card)
1. Sign up at https://cloud.llamaindex.ai (no credit card) using GitHub or Google.
2. Open **API Keys -> Generate New Key** and copy it into `LLAMAPARSE_API_KEY`.
3. `render.yaml` pre-configures `PDF_PARSER_BACKEND=llamaparse`, `DOCLING_ENABLED=false`, and `LLAMAPARSE_TIER=cost_effective` (~3,333 pages/month free; switch to `fast` for up to 10,000 pages/month).

### 1.4 Upstash Redis + Upstash QStash (Zero Card)
1. Sign up at https://console.upstash.com (no credit card; **do not** add a payment method so accounts stay hard-capped at $0).
2. **Redis tab**: Create a Free Redis database (choose the region closest to your Render region, e.g., `us-east-1` or `us-west-1`) -> copy the TLS URL into:
   - `REDIS_URL=rediss://default:<password>@<host>:6379`
3. **QStash tab**: Copy your `QSTASH_TOKEN`.

### 1.5 Google Gemini API Free Tier + Cloudflare AI Gateway (Zero Card)
1. In **Google AI Studio** (https://aistudio.google.com, no credit card), create an API key and save it as `LLM_API_KEY`.
2. Sign up at https://dash.cloudflare.com (no credit card).
3. *(Recommended)* Open **AI -> AI Gateway -> Create Gateway** (e.g., `prism-gateway`), enable response caching & rate limiting, and copy the Google AI Studio endpoint into `AI_GATEWAY_BASE_URL` (leave empty if you want direct Gemini calls).

### 1.6 Cloudflare Turnstile (Bot Protection, Zero Card)
1. In **Cloudflare Dashboard -> Turnstile -> Add widget**:
   - **Widget Name**: `Prism Auth`
   - **Hostnames**: Add your Vercel domain (`<your-app>.vercel.app`) — and any custom domain you add later. *(Never include `localhost` in production's `TURNSTILE_ALLOWED_HOSTNAMES`.)*
   - **Widget Mode**: `Managed`
2. Save the two generated keys:
   - **Site Key** -> Vercel env var `NEXT_PUBLIC_TURNSTILE_SITE_KEY`
   - **Secret Key** -> Render env var `TURNSTILE_SECRET_KEY`
   - **Allowed Hostname** -> Render env var `TURNSTILE_ALLOWED_HOSTNAMES=<your-app>.vercel.app`

---

## Step 2 — Deploy Backend to Render Free (`render.yaml`)

1. Push this repository to GitHub.
2. Go to https://dashboard.render.com (sign up with GitHub, no credit card) -> **New -> Blueprint** -> connect your repo.
3. Render detects [render.yaml](../render.yaml) automatically (`backend/Dockerfile`, `INSTALL_DOCLING=false`, `PDF_PARSER_BACKEND=llamaparse`, `DOCLING_ENABLED=false`, auto-generated `SECRET_KEY`, `API_KEY_ENCRYPTION_KEY`, and `INTERNAL_WORKER_SECRET`).
4. Fill in the `sync: false` secrets:
   - `DATABASE_URL` & `SYNC_DATABASE_URL` (Neon)
   - `REDIS_URL` & `QSTASH_TOKEN` (Upstash)
   - `LLAMAPARSE_API_KEY` (LlamaCloud)
   - `LLM_API_KEY` (Google AI Studio) and optional `AI_GATEWAY_BASE_URL` (Cloudflare)
   - `S3_ENDPOINT_URL`, `S3_REGION`, `S3_BUCKET_NAME`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY` (Backblaze B2)
   - `TURNSTILE_SECRET_KEY` & `TURNSTILE_ALLOWED_HOSTNAMES` (Cloudflare Turnstile — update hostname right after Step 3 if you don't know the Vercel URL yet)
   - `PUBLIC_BACKEND_URL=https://<your-render-service>.onrender.com` (set once Render assigns your URL)
   - `ALLOWED_ORIGINS=["https://<your-app>.vercel.app"]`
5. Wait for the Docker build (~2–3 min, lean ~400 MB image without PyTorch/Docling) and verify:
   - `GET https://<your-render-service>.onrender.com/healthz` -> `200 OK`
   - `GET https://<your-render-service>.onrender.com/readyz` -> `200 OK` (`{"status":"ready","database":"ok","cache":"ok"}`)

---

## Step 3 — Deploy Frontend to Vercel Hobby (Zero Card, Non-Commercial)

1. Go to https://vercel.com (sign up with GitHub, **Hobby plan — no credit card**).
2. Click **Add New -> Project** -> import your GitHub repo.
3. **Critical Monorepo Setting**: Set **Root Directory** to `frontend`.
4. Add these **Environment Variables** in Vercel Project Settings (Production & Preview):
   - `NEXT_PUBLIC_API_URL=/api/v1`
   - `NEXT_PUBLIC_DIRECT_UPLOAD=true`
   - `BACKEND_INTERNAL_URL=https://<your-render-service>.onrender.com`
   - `NEXT_PUBLIC_TURNSTILE_SITE_KEY=<your-cloudflare-turnstile-site-key>`
5. Click **Deploy**.
   - `frontend/next.config.ts` automatically rewrites `/api/v1/:path*` to `${BACKEND_INTERNAL_URL}/api/v1/:path*`, keeping `HttpOnly` `prism_refresh_token` cookies **same-origin** so `frontend/proxy.ts` works seamlessly.
   - `NEXT_PUBLIC_DIRECT_UPLOAD=true` uploads PDFs straight from the browser to Backblaze B2 via SigV4 presigned URLs, completely bypassing Vercel's 4.5 MB request body limit.

---

## Step 4 — Finalize Cross-Origin URLs & Smoke Test

1. Once Vercel assigns `https://<your-app>.vercel.app`, update these 3 places with the exact domain:
   - **Render**: `ALLOWED_ORIGINS=["https://<your-app>.vercel.app"]` and `TURNSTILE_ALLOWED_HOSTNAMES=<your-app>.vercel.app` (and `PUBLIC_BACKEND_URL=https://<your-render-service>.onrender.com`), then trigger a redeploy.
   - **Backblaze B2**: Bucket CORS `allowedOrigins` -> `["https://<your-app>.vercel.app"]`.
   - **Cloudflare Turnstile**: Ensure `<your-app>.vercel.app` is listed under the widget's Hostnames.
2. **End-to-End Smoke Test**:
   - Visit `https://<your-app>.vercel.app/signup` -> confirm Turnstile widget loads -> sign up -> complete onboarding -> refresh `/dashboard` (verifies same-origin `HttpOnly` session).
   - Upload a multi-page academic PDF -> verify direct B2 upload succeeds -> QStash triggers `/api/v1/internal/jobs/execute` -> LlamaParse extracts Markdown + PyMuPDF extracts figures -> Gemini runs the 2-call pipeline -> Summary (4–8 sections), Figures, Math Intuition (SVG), Citations, and Future Work render cleanly.
   - Check Render **Metrics** tab during analysis to confirm memory stays comfortably below 512 MB.
