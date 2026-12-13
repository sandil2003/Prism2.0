from contextlib import asynccontextmanager
from pathlib import Path
import sys

_BACKEND_DIR = str(Path(__file__).resolve().parents[1])
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

import app.database.models  # noqa: F401 - register all ORM models before create_all
from app.api.dependencies import get_cache, get_db_session
from app.api.routes import (
    api_keys,
    auth,
    bank,
    internal_jobs,
    jobs,
    notes,
    papers,
    profile,
    projects,
    results,
    tags,
    usage,
)
from app.core.cache import ICacheService
from app.core.config import settings
from app.core.logging import logger, setup_logging
from app.database.seed_data import seed_initial_data, seed_note_templates
from app.database.session import AsyncSessionLocal, Base, engine
from app.providers.llm.factory import LLMProviderFactory
from app.repositories.job_repository import SqlAlchemyJobRepository


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    settings.validate_production_security()
    logger.info("Initializing Prism Backend Services & Database Tables...")

    async with engine.begin() as conn:
        try:
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        except Exception as ext_err:
            logger.debug(f"Skipping pgvector extension init: {ext_err}")
        await conn.run_sync(Base.metadata.create_all)
        # Safe additive migrations for existing PostgreSQL tables
        migrations = [
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS hashed_password VARCHAR;",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS affiliation VARCHAR;",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS primary_field VARCHAR;",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS newsletter_subscribed BOOLEAN DEFAULT TRUE;",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS email_verified BOOLEAN DEFAULT FALSE;",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS failed_login_attempts INTEGER DEFAULT 0;",
            "ALTER TABLE users ADD COLUMN IF NOT EXISTS locked_until TIMESTAMP;",
            "ALTER TABLE papers ADD COLUMN IF NOT EXISTS venue VARCHAR;",
            "ALTER TABLE papers ADD COLUMN IF NOT EXISTS folder_id VARCHAR;",
            "ALTER TABLE papers ADD COLUMN IF NOT EXISTS content_sha256 VARCHAR;",
            "ALTER TABLE papers ADD COLUMN IF NOT EXISTS source_type VARCHAR DEFAULT 'UPLOAD';",
            "ALTER TABLE papers ADD COLUMN IF NOT EXISTS source_url VARCHAR;",
            "ALTER TABLE papers ADD COLUMN IF NOT EXISTS ocr_applied BOOLEAN DEFAULT FALSE;",
            "ALTER TABLE figures ADD COLUMN IF NOT EXISTS image_path VARCHAR;",
            "ALTER TABLE figures ADD COLUMN IF NOT EXISTS width_px INTEGER DEFAULT 0;",
            "ALTER TABLE figures ADD COLUMN IF NOT EXISTS height_px INTEGER DEFAULT 0;",
            "ALTER TABLE figures ADD COLUMN IF NOT EXISTS sent_to_llm BOOLEAN DEFAULT FALSE;",
            "ALTER TABLE citations ADD COLUMN IF NOT EXISTS url VARCHAR;",
            "ALTER TABLE citations ADD COLUMN IF NOT EXISTS citation_context TEXT;",
            "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS profile_hash VARCHAR;",
            "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS profile_snapshot JSON;",
            "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS section_count INTEGER DEFAULT 5;",
            "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS thinking_mode VARCHAR DEFAULT 'off';",
            "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS model_used VARCHAR;",
            "ALTER TABLE analysis_results ADD COLUMN IF NOT EXISTS comprehension_document JSON;",
            "ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS thinking_mode VARCHAR DEFAULT 'off';",
            "ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS user_id VARCHAR;",
            "CREATE INDEX IF NOT EXISTS ix_agent_runs_user_id ON agent_runs (user_id);",
            "CREATE INDEX IF NOT EXISTS ix_agent_runs_paper_id ON agent_runs (paper_id);",
            "UPDATE agent_runs SET user_id = papers.user_id FROM papers WHERE agent_runs.paper_id = papers.id AND agent_runs.user_id IS NULL;",
            "ALTER TABLE agent_runs DROP CONSTRAINT IF EXISTS agent_runs_paper_id_fkey;",
            "ALTER TABLE agent_runs ADD CONSTRAINT agent_runs_paper_id_fkey FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE SET NULL;",
            "ALTER TABLE agent_runs DROP CONSTRAINT IF EXISTS agent_runs_job_id_fkey;",
            "ALTER TABLE agent_runs ADD CONSTRAINT agent_runs_job_id_fkey FOREIGN KEY (job_id) REFERENCES analysis_jobs(id) ON DELETE SET NULL;",
            "ALTER TABLE user_api_keys ADD COLUMN IF NOT EXISTS model_name VARCHAR;",
            "ALTER TABLE user_api_keys ADD COLUMN IF NOT EXISTS fast_model_name VARCHAR;",
            "ALTER TABLE user_api_keys ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT FALSE;",
            "ALTER TABLE user_api_keys ADD COLUMN IF NOT EXISTS validation_status VARCHAR DEFAULT 'unverified';",
            "ALTER TABLE user_api_keys ADD COLUMN IF NOT EXISTS last_validated_at TIMESTAMP;",
            "ALTER TABLE user_api_keys ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP;",
        ]
        for sql in migrations:
            try:
                await conn.execute(text(sql))
            except Exception as mig_err:
                logger.debug(f"Skipping dialect migration ({sql[:40]}...): {mig_err}")

    async with AsyncSessionLocal() as session:
        await seed_initial_data(session)
        await seed_note_templates(session)

    # In-process background tasks never survive a restart/reload, so any job still
    # non-terminal at boot is orphaned. Fail it so the UI stops showing a stale pill.
    if settings.JOB_DISPATCHER.strip().lower() == "inprocess":
        async with AsyncSessionLocal() as session:
            orphaned = await SqlAlchemyJobRepository(session).fail_unfinished_jobs(
                "Analysis was interrupted by a server restart. Please re-run the analysis."
            )
            await session.commit()
            if orphaned:
                logger.warning(f"Marked {orphaned} orphaned analysis job(s) as FAILED on startup.")

    yield
    await LLMProviderFactory.aclose_all()
    logger.info("Shutting down Prism Backend...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(profile.router, prefix=settings.API_V1_STR)
app.include_router(bank.router, prefix=settings.API_V1_STR)
app.include_router(papers.router, prefix=settings.API_V1_STR)
app.include_router(jobs.router, prefix=settings.API_V1_STR)
app.include_router(results.router, prefix=settings.API_V1_STR)
app.include_router(projects.router, prefix=settings.API_V1_STR)
app.include_router(tags.router, prefix=settings.API_V1_STR)
app.include_router(notes.router, prefix=settings.API_V1_STR)
app.include_router(usage.router, prefix=settings.API_V1_STR)
app.include_router(api_keys.router, prefix=settings.API_V1_STR)
app.include_router(internal_jobs.router, prefix=settings.API_V1_STR)


@app.get("/healthz")
async def healthz():
    """Lightweight liveness probe for Render, Cloud Run, and Docker health checks."""
    return {
        "status": "ok",
        "version": settings.VERSION,
        "environment": settings.ENVIRONMENT,
    }


@app.get("/readyz")
async def readyz(
    db: AsyncSession = Depends(get_db_session),
    cache: ICacheService = Depends(get_cache),
):
    """Readiness probe verifying database connectivity and cache availability."""
    try:
        await db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database not ready: {exc}",
        )

    cache_status = "ok"
    try:
        await cache.get("health:ping")
    except Exception:
        cache_status = "degraded"

    return {
        "status": "ready",
        "database": "ok",
        "cache": cache_status,
    }


@app.get("/")
async def root():
    return {
        "app": settings.PROJECT_NAME,
        "version": settings.VERSION,
        "status": "online",
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
