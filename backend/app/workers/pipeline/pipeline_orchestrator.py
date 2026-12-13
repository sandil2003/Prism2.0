import asyncio
import json
from datetime import datetime
from typing import Any, List, Optional, Set
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.future import select

from app.core.cache import ICacheService, get_cache_service
from app.core.encryption import SecretSanitizer, build_secret_cipher
from app.core.logging import logger
from app.database.models.models import AnalysisJob, Paper
from app.domain.value_objects import ParsedDocument
from app.repositories.api_key_repository import SqlAlchemyUserApiKeyRepository
from app.services.api_key_service import UserApiKeyService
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
    Pure 2-Call Paper Analysis Pipeline:
    - DoclingParsingStage -> FigureFilterStage -> MultiAgentAnalysisStage (Call #1 Planner +
      zero-LLM specialist workers + Call #2 Unified Synthesizer + zero-LLM validation/visuals)
      -> VisualizationRenderingStage -> PersistenceStage (marks job COMPLETED with all tabs ready).
    - Decoupled ChunkingStage + EmbeddingStage runs asynchronously in an isolated session (0 LLM calls).
    """

    def __init__(
        self,
        stages: Optional[List[IPipelineStage]] = None,
        cache: Optional[ICacheService] = None,
        enable_phase2_enrichment: bool = False,
    ) -> None:
        self._custom_stages = stages is not None
        self._enable_phase2 = enable_phase2_enrichment
        self._stages = stages or [
            DoclingParsingStage(),
            FigureFilterStage(),
            MultiAgentAnalysisStage(),
            VisualizationRenderingStage(),
            PersistenceStage(),
        ]
        self._cache = cache or get_cache_service()
        self._background_tasks: Set[asyncio.Task[Any]] = set()

    @staticmethod
    def _build_session_maker(db: AsyncSession) -> async_sessionmaker[AsyncSession]:
        """Create an async sessionmaker bound to the same AsyncEngine as the active session."""
        from app.database.session import build_session_maker_from_session

        return build_session_maker_from_session(db)

    def _track_task(self, coro: Any) -> asyncio.Task[Any]:
        task = asyncio.create_task(coro)
        self._background_tasks.add(task)
        task.add_done_callback(self._background_tasks.discard)
        return task

    async def wait_for_background_tasks(self) -> None:
        """Await any in-flight background chunk indexing tasks (useful for tests/shutdown)."""
        if self._background_tasks:
            await asyncio.gather(*list(self._background_tasks), return_exceptions=True)

    async def _run_parallel_indexing(
        self,
        paper_id: str,
        parsed_doc: ParsedDocument,
        session_maker: async_sessionmaker[AsyncSession],
    ) -> None:
        """Index chunks & embeddings in an isolated session so analysis delivery is never blocked."""
        try:
            async with session_maker() as bg_session:
                bg_ctx = PipelineContext(
                    session=bg_session,
                    paper_id=paper_id,
                    job_id="indexing",
                    parsed_doc=parsed_doc,
                )
                await ChunkingStage().process(bg_ctx)
                await EmbeddingStage().process(bg_ctx)
        except Exception as exc:
            logger.warning(f"Background chunk indexing failed for Paper {paper_id}: {exc}")

    async def execute(self, job_id: str, db: AsyncSession, await_background: bool = False) -> None:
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
                json.dumps({
                    "job_id": job.id,
                    "status": status,
                    "current_step": step,
                    "progress_percentage": progress,
                }),
            )

        resolved_llm_config = await UserApiKeyService(
            SqlAlchemyUserApiKeyRepository(db),
            build_secret_cipher(),
        ).resolve_active_llm_config(paper.user_id)

        context = PipelineContext(
            session=db,
            paper_id=paper.id,
            job_id=job.id,
            paper=paper,
            job=job,
            llm_config=resolved_llm_config,
            update_progress=update_status,
        )

        session_maker = self._build_session_maker(db)
        indexing_spawned = False
        try:
            for stage in self._stages:
                logger.info(f"Executing stage {stage.__class__.__name__} for Job {job.id}")
                await stage.process(context)
                if not self._custom_stages and not indexing_spawned and context.parsed_doc is not None:
                    indexing_spawned = True
                    self._track_task(
                        self._run_parallel_indexing(paper.id, context.parsed_doc, session_maker)
                    )

            await self._cache.publish(
                f"job:{job.id}",
                json.dumps({
                    "job_id": job.id,
                    "status": job.status,
                    "current_step": job.current_step,
                    "progress_percentage": job.progress_percentage,
                }),
            )
            logger.info(f"2-call analysis pipeline finished successfully for Job {job.id}")

            if await_background:
                await self.wait_for_background_tasks()
        except Exception as exc:
            secrets_to_scrub = (context.llm_config.api_key,) if context.llm_config else ()
            safe_error = (
                SecretSanitizer.sanitize_error(exc, secrets_to_scrub)
                if context.llm_config
                else str(exc)
            )
            logger.error(f"Pipeline failed for Job {job.id}: {safe_error}")
            job.status = "FAILED"
            job.error_message = safe_error
            job.completed_at = datetime.utcnow()
            await db.commit()
            await self._cache.publish(
                f"job:{job.id}",
                json.dumps({
                    "job_id": job.id,
                    "status": "FAILED",
                    "current_step": "Failed",
                    "error_message": safe_error,
                }),
            )
