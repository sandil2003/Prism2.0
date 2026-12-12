# Prism 2.0 — Plan 2-ZeroCard Deployment Runbook

> **100% Zero-Credit-Card, Commercially Viable Stack (\$0/month)**
> Cloudflare Workers (`vinext`) + Render Free Docker (`PyMuPDF` mode) + Backblaze B2 Private Bucket (S3 API) + Neon Postgres (`pgvector`) + Upstash Redis & QStash + Cloudflare Turnstile & AI Gateway + Google Gemini API Free Tier.

---

## 1. Provision Free Accounts (Zero Credit Card Required)

1. **Neon Postgres (`pgvector`)**
   - Create a free project (1 GB storage, 100 CU-hrs/mo).
   - Enable `pgvector` in Neon SQL Editor:
     ```sql
     CREATE EXTENSION IF NOT EXISTS vector;
     ```
   - Copy the pooled/direct connection strings:
     - `DATABASE_URL=postgresql+asyncpg://<user>:<pass>@<host>/<db>?ssl=require`
     - `SYNC_DATABASE_URL=postgresql://<user>:<pass>@<host>/<db>?sslmode=require`

2. **Backblaze B2 Private Bucket (10 GB Free, Zero Card)**
   - Create a **Private** bucket (do **not** make it public — private buckets require no credit card).
   - Configure bucket CORS to allow browser `PUT` from your frontend origin (`https://<your-frontend-domain>`):
     - Allowed operations: `s3_put`, `s3_get`, `s3_head`
     - Allowed headers: `content-type`, `x-amz-*`
   - Create an App Key scoped to that bucket and record:
     - `STORAGE_BACKEND=s3`
     - `S3_ENDPOINT_URL=https://s3.<region>.backblazeb2.com`
     - `S3_REGION=<region>` (e.g. `us-west-004`)
     - `S3_BUCKET_NAME=<bucket-name>`
     - `S3_ACCESS_KEY_ID=<keyID>`
     - `S3_SECRET_ACCESS_KEY=<applicationKey>`

3. **Upstash Redis + Upstash QStash (Zero Card)**
   - Create a Free Redis database → copy TLS URL (`rediss://default:<token>@<host>:6379`) into `REDIS_URL`.
   - Open QStash tab → copy `QSTASH_TOKEN` and set `JOB_DISPATCHER=qstash`.

4. **Google Gemini API Free Tier + Cloudflare AI Gateway (Zero Card)**
   - Generate a Gemini API key in Google AI Studio (`LLM_PROVIDER=gemini`, `LLM_MODEL=gemini-2.5-flash`).
   - In Cloudflare Dashboard → **AI Gateway** → create a gateway (`prism-gateway`), enable response caching & rate limiting, and set `AI_GATEWAY_BASE_URL` to the Google AI Studio gateway endpoint.
   - *(Optional)* In Cloudflare Dashboard → **Turnstile** → create a Managed widget for your domain and set `TURNSTILE_SECRET_KEY`.

---

## 2. Deploy Backend to Render Free (`render.yaml`)

1. Push repository to GitHub → Render Dashboard → **New → Blueprint** → select repo (`render.yaml` auto-configures `backend/Dockerfile`, `DOCLING_ENABLED=false`, `/healthz`).
2. Fill the `sync: false` secrets above plus:
   - `PUBLIC_BACKEND_URL=https://<your-render-service>.onrender.com`
   - `ALLOWED_ORIGINS=["https://<your-frontend-domain>"]`
3. Verify `GET https://<your-render-service>.onrender.com/healthz` and `/readyz` return `200 OK`.

---

## 3. Deploy Frontend to Cloudflare Workers (`vinext`)

1. Run Cloudflare's `vinext` compatibility check inside `frontend/`:
   ```bash
   cd frontend
   npx vinext check
   ```
2. Set `BACKEND_INTERNAL_URL=https://<your-render-service>.onrender.com` and proxy `/api/v1/*` through your Cloudflare Worker / `next.config.ts` rewrite so `HttpOnly` `prism_refresh_token` cookies share the same origin with `frontend/proxy.ts`.
3. Deploy via `npx wrangler deploy` (uses `frontend/wrangler.jsonc`).
