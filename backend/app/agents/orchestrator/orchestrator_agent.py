import asyncio
from typing import Any, Awaitable, Callable, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.comprehension.comprehension_agent import ComprehensionAgent
from app.agents.mathematics.math_agent import MathVisualAgent
from app.agents.overview.overview_agent import SectionOverviewAgent
from app.agents.related_works.related_works_agent import RelatedWorksGapsAgent
from app.agents.validator.validation_agent import ValidationAgent
from app.core.config import settings
from app.core.logging import logger
from app.domain.value_objects import BackgroundProfileVO, ImagePayload, ParsedDocument
from app.schemas.schemas import ComprehensionDocument, ValidationResult
from app.services.retrieval.vector_retriever import VectorRetriever


class OrchestratorAgent:
    """
    Coordinates multimodal 4-5 section comprehension synthesis alongside math and
    related-work agents, then validates structural and factual quality.
    """

    def __init__(
        self,
        db: AsyncSession,
        retriever: Optional[VectorRetriever] = None,
        comprehension_agent: Optional[ComprehensionAgent] = None,
        overview_agent: Optional[SectionOverviewAgent] = None,
        math_agent: Optional[MathVisualAgent] = None,
        related_agent: Optional[RelatedWorksGapsAgent] = None,
        validator: Optional[ValidationAgent] = None,
    ) -> None:
        self._db = db
        self._retriever = retriever or VectorRetriever(db)
        self._comprehension_agent = comprehension_agent or ComprehensionAgent(db)
        self._overview_agent = overview_agent or SectionOverviewAgent(db)
        self._math_agent = math_agent or MathVisualAgent(db)
        self._related_agent = related_agent or RelatedWorksGapsAgent(db)
        self._validator = validator or ValidationAgent(db)

    async def orchestrate_analysis(
        self,
        paper_id: str,
        doc: ParsedDocument,
        job_id: Optional[str] = None,
        update_progress_callback: Optional[Callable[[str, str, float], Awaitable[None]]] = None,
        profile: Optional[BackgroundProfileVO] = None,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = settings.LLM_THINKING_MODE,
    ) -> Dict[str, Any]:
        logger.info(f"Orchestrator starting analysis for paper {paper_id} (thinking={thinking_mode})")

        if update_progress_callback:
            await update_progress_callback(
                "MULTIMODAL_SYNTHESIS",
                "Synthesizing 4-5 section Comprehension Document with Multimodal LLM...",
                50.0,
            )

        # Pull targeted context if chunks already exist; Docling Markdown covers full text otherwise
        overview_texts: List[str] = []
        math_texts: List[str] = []
        related_texts: List[str] = []
        try:
            overview_chunks, math_chunks, related_chunks = await asyncio.gather(
                self._retriever.retrieve_relevant_chunks(paper_id, query="introduction method summary", top_k=4),
                self._retriever.retrieve_relevant_chunks(paper_id, query="equation formula mathematical model", top_k=4),
                self._retriever.retrieve_relevant_chunks(paper_id, query="related work limitations future work", top_k=4),
            )
            overview_texts = [c.content for c in overview_chunks]
            math_texts = [c.content for c in math_chunks]
            related_texts = [c.content for c in related_chunks]
        except Exception:
            # Parallel chunk indexing may still be running; fall back cleanly to raw sections
            fallback_texts = [s.content[:1200] for s in doc.sections[:4]]
            overview_texts = fallback_texts
            math_texts = fallback_texts
            related_texts = fallback_texts

        # Run flagship 4-5 section synthesizer + complementary agents concurrently
        comp_task = self._comprehension_agent.synthesize(
            doc=doc,
            profile=profile,
            images=images,
            thinking_mode=thinking_mode,
            job_id=job_id,
            paper_id=paper_id,
        )
        overview_task = self._overview_agent.analyze(doc, overview_texts, job_id=job_id, paper_id=paper_id)
        math_task = self._math_agent.analyze(doc, math_texts, doc.equations, job_id=job_id, paper_id=paper_id)
        related_task = self._related_agent.analyze(doc, related_texts, doc.citations, job_id=job_id, paper_id=paper_id)

        comp_res, overview_res, math_res, related_res = await asyncio.gather(
            comp_task, overview_task, math_task, related_task
        )

        if update_progress_callback:
            await update_progress_callback("VALIDATING", "Validating 4-5 section structure & grounding...", 85.0)

        validation_res: ValidationResult = await self._validator.validate(
            doc.title,
            overview_res,
            math_res,
            related_res,
            comprehension_doc=comp_res,
            job_id=job_id,
            paper_id=paper_id,
        )

        # Retry synthesis once if section count or confidence failed validation
        if not validation_res.passed or validation_res.confidence < 0.6:
            logger.warning(f"Validation flagged issues ({validation_res.issues}); retrying ComprehensionAgent once...")
            comp_res = await self._comprehension_agent.synthesize(
                doc=doc,
                profile=profile,
                images=images,
                thinking_mode=thinking_mode,
                job_id=job_id,
                paper_id=paper_id,
            )
            validation_res = self._validator.validate_comprehension_structure(comp_res)

        active_profile = profile or BackgroundProfileVO()
        model_name = getattr(self._comprehension_agent.llm, "model_name", settings.LLM_MODEL)

        return {
            "comprehension_document": comp_res.model_dump() if isinstance(comp_res, ComprehensionDocument) else {},
            "section_count": len(comp_res.sections) if comp_res else 0,
            "profile_hash": active_profile.profile_hash(),
            "profile_snapshot": active_profile.to_snapshot(),
            "thinking_mode": thinking_mode,
            "model_used": model_name,
            "section_overview": overview_res.model_dump(),
            "math_visuals": math_res.model_dump(),
            "related_research": related_res.model_dump(),
            "validation_status": validation_res.model_dump(),
        }
