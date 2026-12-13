import asyncio
import json
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.api.dependencies import get_cache, get_current_user, get_job_repository
from app.core.cache import ICacheService
from app.core.config import settings
from app.database.models.models import User
from app.repositories.job_repository import IJobRepository
from app.schemas.schemas import AnalysisJobResponse

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("/active", response_model=Optional[AnalysisJobResponse])
async def get_active_job(
    current_user: User = Depends(get_current_user),
    job_repo: IJobRepository = Depends(get_job_repository),
):
    """Return the authenticated user's latest in-progress analysis job, or null if idle.

    Jobs stuck in a non-terminal state past JOB_STALE_AFTER_MINUTES are orphaned
    (e.g. the worker died) and are marked FAILED so the UI stops showing them.
    """
    stale_cutoff = datetime.utcnow() - timedelta(minutes=settings.JOB_STALE_AFTER_MINUTES)
    await job_repo.fail_unfinished_jobs(
        "Analysis timed out or was interrupted. Please re-run the analysis.",
        started_before=stale_cutoff,
        user_id=current_user.id,
    )
    job = await job_repo.get_active_for_user(current_user.id)
    if not job:
        return None
    return AnalysisJobResponse(
        id=job.id,
        paper_id=job.paper_id,
        status=job.status,
        current_step=job.current_step,
        progress_percentage=job.progress_percentage,
        error_message=job.error_message,
        started_at=job.started_at,
        completed_at=job.completed_at,
    )


@router.get("/{job_id}", response_model=AnalysisJobResponse)
async def get_job_status(
    job_id: str,
    current_user: User = Depends(get_current_user),
    job_repo: IJobRepository = Depends(get_job_repository),
):
    job = await job_repo.get_user_job(job_id, current_user.id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found")

    return AnalysisJobResponse(
        id=job.id,
        paper_id=job.paper_id,
        status=job.status,
        current_step=job.current_step,
        progress_percentage=job.progress_percentage,
        error_message=job.error_message,
        started_at=job.started_at,
        completed_at=job.completed_at,
    )


@router.get("/{job_id}/events")
async def stream_job_events(
    job_id: str,
    current_user: User = Depends(get_current_user),
    job_repo: IJobRepository = Depends(get_job_repository),
    cache: ICacheService = Depends(get_cache),
):
    """Server-Sent Events (SSE) stream for live pipeline stage progress updates."""
    job = await job_repo.get_user_job(job_id, current_user.id)
    if not job:
        raise HTTPException(status_code=404, detail="Analysis job not found")

    async def _event_stream():
        initial = json.dumps({
            "job_id": job.id,
            "status": job.status,
            "current_step": job.current_step,
            "progress_percentage": job.progress_percentage,
            "error_message": job.error_message,
        })
        yield f"data: {initial}\n\n"
        if job.status in ("COMPLETED", "FAILED"):
            return

        stream = cache.subscribe(f"job:{job_id}")
        stream_iter = stream.__aiter__()
        try:
            while True:
                try:
                    msg = await asyncio.wait_for(stream_iter.__anext__(), timeout=15.0)
                except asyncio.TimeoutError:
                    # Emit SSE comment heartbeat so Vercel/Cloudflare/Render proxies keep the stream open.
                    yield ": keepalive\n\n"
                    continue
                except StopAsyncIteration:
                    break
                yield f"data: {msg}\n\n"
                try:
                    parsed = json.loads(msg)
                    if parsed.get("status") in ("COMPLETED", "FAILED"):
                        break
                except Exception:
                    continue
        finally:
            aclose = getattr(stream, "aclose", None)
            if callable(aclose):
                await aclose()

    return StreamingResponse(
        _event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
