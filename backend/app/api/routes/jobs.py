from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from app.api.dependencies import get_db_session
from app.database.models.models import AnalysisJob
from app.schemas.schemas import AnalysisJobResponse

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.get("/{job_id}", response_model=AnalysisJobResponse)
async def get_job_status(job_id: str, db: AsyncSession = Depends(get_db_session)):
    stmt = select(AnalysisJob).where(AnalysisJob.id == job_id)
    res = await db.execute(stmt)
    job = res.scalar_one_or_none()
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
        completed_at=job.completed_at
    )
