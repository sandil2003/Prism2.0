from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.database.models.models import AnalysisJob, Paper
from app.domain.value_objects import (
    BackgroundProfileVO,
    Chunk,
    ImagePayload,
    ParsedDocument,
    ResolvedLLMConfig,
)


@dataclass
class PipelineContext:
    """Shared state context passed through paper analysis pipeline stages."""

    session: AsyncSession
    paper_id: str
    job_id: str
    paper: Optional[Paper] = None
    job: Optional[AnalysisJob] = None
    parsed_doc: Optional[ParsedDocument] = None
    filtered_figures: List[ImagePayload] = field(default_factory=list)
    user_profile: Optional[BackgroundProfileVO] = None
    llm_config: Optional[ResolvedLLMConfig] = None
    thinking_mode: str = settings.LLM_THINKING_MODE
    chunks: List[Chunk] = field(default_factory=list)
    analysis_results: Dict[str, Any] = field(default_factory=dict)
    analysis_result_id: Optional[str] = None
    update_progress: Optional[Callable[[str, str, float], Awaitable[None]]] = None

    async def report_progress(self, status: str, step: str, progress: float) -> None:
        """Invoke the registered progress reporter if present."""
        if self.update_progress:
            await self.update_progress(status, step, progress)