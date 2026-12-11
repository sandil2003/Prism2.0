from sqlalchemy.ext.asyncio import AsyncSession
from app.workers.pipeline.pipeline_orchestrator import PaperAnalysisPipeline

__all__ = ["PipelineWorker", "PaperAnalysisPipeline"]


class PipelineWorker:
    """
    Backward-compatible facade delegating analysis jobs to PaperAnalysisPipeline.
    Preserves existing worker API while encapsulating decoupled pipeline stages.
    """

    _pipeline = PaperAnalysisPipeline()

    @classmethod
    async def process_analysis_job(
        cls,
        job_id: str,
        db: AsyncSession,
        await_background: bool = False,
    ) -> None:
        """Executes the multi-stage academic paper analysis pipeline."""
        await cls._pipeline.execute(job_id, db, await_background=await_background)
