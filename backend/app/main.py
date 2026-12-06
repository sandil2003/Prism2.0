from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

import app.database.models  # noqa: F401 - register all ORM models before create_all
from app.api.routes import auth, bank, jobs, notes, papers, profile, projects, results, tags
from app.core.config import settings
from app.core.logging import logger, setup_logging
from app.database.seed_data import seed_initial_data, seed_note_templates
from app.database.session import AsyncSessionLocal, Base, engine
from app.providers.llm.factory import LLMProviderFactory


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logger.info("Initializing Prism Backend Services & Database Tables...")

    async with engine.begin() as conn:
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
        ]
        for sql in migrations:
            try:
                await conn.execute(text(sql))
            except Exception as mig_err:
                logger.debug(f"Skipping dialect migration ({sql[:40]}...): {mig_err}")

    async with AsyncSessionLocal() as session:
        await seed_initial_data(session)
        await seed_note_templates(session)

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
