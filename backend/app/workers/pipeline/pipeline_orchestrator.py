import asyncio
import json
from datetime import datetime
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.core.cache import ICacheService, get_cache_service
from app.core.logging import logger
from app.database.models.models import AnalysisJob, Paper
from app.workers.pipeline.pipeline_context import PipelineContext
from app.workers.pipeline.pipeline_stage import (
    ChunkingStage,
    DoclingParsingStage,
    EmbeddingStage,
    FigureFilterStage,
    IPipelineStage,
    MultiAgentAnalysisStage,
    PersistenceStage,
    VisualizationRenderingStage,
)


class PaperAnalysisPipeline:
    """
    Orchestrates the flagship Docling -> FigureFilter -> Multimodal 4-5 Section synthesis
    pipeline on the critical path, and spawns decoupled pgvector indexing in parallel.
    """

    def __init__(
        self,
        stages: Optional[List[IPipelineStage]] = None,
        cache: Optional[ICacheService] = None,
    ) -> None:
        self._custom_stages = stages is not None
        self._stages = stages or [
            DoclingParsingStage(),
            FigureFilterStage(),
            MultiAgentAnalysisStage(),
            VisualizationRenderingStage(),
            PersistenceStage(),
        ]
        self._cache = cache or get_cache_service()

    async def _run_parallel_indexing(self, paper_id: str, parsed_doc) -> None:
        """Index chunks & embeddings in a decoupled session so flagship synthesis is never blocked."""
        try:
            from app.database.session import AsyncSessionLocal

            async with AsyncSessionLocal() as bg_session:
                bg_ctx = PipelineContext(
                    session=bg_session,
                    paper_id=paper_id,
                    job_id="indexing",
                    parsed_doc=parsed_doc,
                )
                await ChunkingStage().process(bg_ctx)
                await EmbeddingStage().process(bg_ctx)
        except Exception as exc:
            logger.warning(f"Background pgvector indexing failed for Paper {paper_id}: {exc}")

    async def execute(self, job_id: str, db: AsyncSession) -> None:
        job_res = await db.execute(select(AnalysisJob).where(AnalysisJob.id == job_id))
        job = job_res.scalar_one_or_none()
        if not job:
            logger.error(f"AnalysisJob {job_id} not found.")
            return

        paper_res = await db.execute(select(Paper).where(Paper.id == job.paper_id))
        paper = paper_res.scalar_one_or_none()
        if not paper:
            job.status = "FAILED"
            job.error_message = f"Paper {job.paper_id} not found."
            job.completed_at = datetime.utcnow()
            await db.commit()
            return

        async def update_status(status: str, step: str, progress: float) -> None:
            job.status = status
            job.current_step = step
            job.progress_percentage = progress
            await db.commit()
            await self._cache.publish(
                f"job:{job.id}",
                json.dumps({"job_id": job.id, "status": status, "current_step": step, "progress_percentage": progress}),
            )

        context = PipelineContext(
            session=db,
            paper_id=paper.id,
            job_id=job.id,
            paper=paper,
            job=job,
            update_progress=update_status,
        )

        indexing_spawned = False
        try:
            for stage in self._stages:
                logger.info(f"Executing stage {stage.__class__.__name__} for Job {job.id}")
                await stage.process(context)
                # Spawn background vector indexing right after Docling parsing completes
                if not self._custom_stages and not indexing_spawned and context.parsed_doc is not None:
                    indexing_spawned = True
                    asyncio.create_task(self._run_parallel_indexing(paper.id, context.parsed_doc))

            await self._cache.publish(
                f"job:{job.id}",
                json.dumps({"job_id": job.id, "status": job.status, "current_step": job.current_step, "progress_percentage": job.progress_percentage}),
            )
            logger.info(f"Pipeline finished successfully for Job {job.id}")
        except Exception as exc:
            logger.error(f"Pipeline failed for Job {job.id}: {exc}", exc_info=True)
            job.status = "FAILED"
            job.error_message = str(exc)
            job.completed_at = datetime.utcnow()
            await db.commit()
            await self._cache.publish(
                f"job:{job.id}",
                json.dumps({"job_id": job.id, "status": "FAILED", "current_step": "Failed", "error_message": str(exc)}),
            )
