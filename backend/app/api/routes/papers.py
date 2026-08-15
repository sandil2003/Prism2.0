import os
import asyncio
from typing import List
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.api.dependencies import get_db_session
from app.database.models.models import Paper, AnalysisJob
from app.schemas.schemas import PaperResponse, AnalysisJobResponse
from app.core.security import generate_secure_file_path, validate_pdf_file
from app.workers.pipeline_worker import PipelineWorker
from app.core.logging import logger

router = APIRouter(prefix="/papers", tags=["Papers"])


@router.post("/upload", response_model=AnalysisJobResponse, status_code=status.HTTP_201_CREATED)
async def upload_paper(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db_session)
):
    """Upload PDF paper, create paper entry and analysis job, start async background processing."""
    file_bytes = await file.read()

    if not validate_pdf_file(file.content_type or "", file_bytes):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format or size exceeds 50MB limit. PDF files only."
        )

    file_id, file_path = generate_secure_file_path(file.filename or "paper.pdf")
    
    # Save file to disk
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    with open(file_path, "wb") as f:
        f.write(file_bytes)

    # Create Paper DB record
    paper = Paper(
        title=file.filename.replace(".pdf", "").replace("_", " ").title(),
        authors=[],
        abstract="",
        file_path=file_path,
        file_size_bytes=len(file_bytes),
        page_count=1
    )
    db.add(paper)
    await db.flush()

    # Create AnalysisJob DB record
    job = AnalysisJob(
        paper_id=paper.id,
        status="UPLOADING",
        current_step="Uploaded PDF file",
        progress_percentage=5.0
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    # Trigger background worker task
    logger.info(f"Triggering background processing for job {job.id}")
    asyncio.create_task(PipelineWorker.process_analysis_job(job.id, AsyncSession(db.bind)))

    return AnalysisJobResponse(
        id=job.id,
        paper_id=paper.id,
        status=job.status,
        current_step=job.current_step,
        progress_percentage=job.progress_percentage,
        started_at=job.started_at
    )


@router.get("/", response_model=List[PaperResponse])
async def list_papers(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Paper).order_by(Paper.created_at.desc())
    res = await db.execute(stmt)
    papers = res.scalars().all()
    return [
        PaperResponse(
            id=p.id,
            title=p.title,
            authors=p.authors or [],
            abstract=p.abstract,
            file_size_bytes=p.file_size_bytes,
            page_count=p.page_count,
            created_at=p.created_at
        )
        for p in papers
    ]


@router.get("/{paper_id}", response_model=PaperResponse)
async def get_paper(paper_id: str, db: AsyncSession = Depends(get_db_session)):
    stmt = select(Paper).where(Paper.id == paper_id)
    res = await db.execute(stmt)
    paper = res.scalar_one_or_none()
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return PaperResponse(
        id=paper.id,
        title=paper.title,
        authors=paper.authors or [],
        abstract=paper.abstract,
        file_size_bytes=paper.file_size_bytes,
        page_count=paper.page_count,
        created_at=paper.created_at
    )
