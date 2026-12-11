"""Internal durable worker endpoint invoked by Upstash QStash (or cron/queue runners)."""

from __future__ import annotations

import hmac
from typing import Literal, Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_cache, get_db_session, get_file_storage_service
from app.core.cache import ICacheService
from app.core.config import settings
from app.database.session import build_session_maker_from_session
from app.repositories.user_repository import SqlAlchemyUserRepository
from app.services.profile_service import ProfileService
from app.services.results_service import AnalysisResultsService
from app.services.storage.file_storage_service import IFileStorageService
from app.workers.pipeline_worker import PipelineWorker

router = APIRouter(prefix="/internal/jobs", tags=["Internal Workers"])


class InternalJobPayload(BaseModel):
    type: Literal["analysis", "regeneration"] = "analysis"
    job_id: str
    paper_id: Optional[str] = None
    user_id: Optional[str] = None


@router.post("/execute")
async def execute_internal_job(
    payload: InternalJobPayload,
    x_worker_secret: Optional[str] = Header(default=None, alias="X-Worker-Secret"),
    db: AsyncSession = Depends(get_db_session),
    cache: ICacheService = Depends(get_cache),
    storage: IFileStorageService = Depends(get_file_storage_service),
):
    """
    Execute an analysis or comprehension regeneration job synchronously inside
    the active HTTP worker request so serverless/container hosts do not freeze CPU mid-flight.
    """
    expected = settings.INTERNAL_WORKER_SECRET
    if not expected or not x_worker_secret or not hmac.compare_digest(x_worker_secret, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing worker secret.",
        )

    if payload.type == "analysis":
        await PipelineWorker.process_analysis_job(payload.job_id, db, await_background=True)
        return {"status": "completed", "type": "analysis", "job_id": payload.job_id}

    if not payload.paper_id or not payload.user_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="paper_id and user_id are required for regeneration jobs.",
        )

    profile_vo = await ProfileService(SqlAlchemyUserRepository(db)).get_profile_vo(payload.user_id)
    session_maker = build_session_maker_from_session(db)
    await AnalysisResultsService.execute_regeneration_job(
        job_id=payload.job_id,
        paper_id=payload.paper_id,
        profile=profile_vo,
        session_maker=session_maker,
        cache=cache,
        storage_service=storage,
    )
    return {"status": "completed", "type": "regeneration", "job_id": payload.job_id}
