import asyncio
from typing import Any, Awaitable, Callable, Dict, List, Optional, Set
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base.base_agent import BaseAgent
from app.agents.comprehension.comprehension_agent import ComprehensionAgent
from app.agents.mathematics.math_agent import MathVisualAgent
from app.agents.orchestrator.context_selector import IContextSelector, InMemorySectionContextSelector
from app.agents.related_works.related_works_agent import RelatedWorksGapsAgent
from app.agents.validator.validation_agent import ValidationAgent
from app.core.config import settings
from app.core.logging import logger
from app.domain.value_objects import (
    AgentRunTelemetry,
    BackgroundProfileVO,
    ImagePayload,
    ModelTier,
    ParsedDocument,
    ResolvedLLMConfig,
)
from app.providers.llm.factory import LLMProviderFactory
from app.schemas.schemas import ComprehensionDocument, ValidationResult


class OrchestratorAgent:
    """
    Two-phase AI orchestrator:
    - Phase 1 (Critical Path): Flagship 4-5 Section ComprehensionAgent (PRIMARY tier) +
      deterministic Python ValidationAgent (zero LLM calls) + feedback-driven 1x retry.
    - Phase 2 (Async Enrichment): MathVisualAgent & RelatedWorksGapsAgent (FAST tier) fed by
      in-memory section selection (zero VectorRetriever race, zero concurrent AsyncSession sharing).
    Redundant SectionOverviewAgent has been removed from the pipeline.
    """

    def __init__(
        self,
        db: Optional[AsyncSession] = None,
        context_selector: Optional[IContextSelector] = None,
        comprehension_agent: Optional[ComprehensionAgent] = None,
        math_agent: Optional[MathVisualAgent] = None,
        related_agent: Optional[RelatedWorksGapsAgent] = None,
        validator: Optional[ValidationAgent] = None,
        llm_config: Optional[ResolvedLLMConfig] = None,
    ) -> None:
        self._db = db
        self._llm_config = llm_config
        self._context_selector = context_selector or InMemorySectionContextSelector()
        self._comprehension_agent = comprehension_agent or ComprehensionAgent(
            db=None,
            llm_provider=LLMProviderFactory.create_for_config(llm_config, ModelTier.PRIMARY),
        )
        self._math_agent = math_agent or MathVisualAgent(
            db=None,
            llm_provider=LLMProviderFactory.create_for_config(llm_config, ModelTier.FAST),
        )
        self._related_agent = related_agent or RelatedWorksGapsAgent(
            db=None,
            llm_provider=LLMProviderFactory.create_for_config(llm_config, ModelTier.FAST),
        )
        self._validator = validator or ValidationAgent(db=None)

    async def _persist_telemetry(self, runs: List[AgentRunTelemetry], db: Optional[AsyncSession] = None) -> None:
        """Persist collected agent telemetry sequentially to avoid concurrent AsyncSession usage."""
        session = db or self._db
        if session is None or not runs:
            return
        try:
            for run in runs:
                session.add(BaseAgent.telemetry_to_orm(run))
            await session.flush()
        except Exception as exc:
            logger.warning(f"Failed to persist AgentRun telemetry batch: {exc}")

    @staticmethod
    def _derive_lightweight_overview(doc: ParsedDocument, comp_doc: ComprehensionDocument) -> Dict[str, Any]:
        """Populate backward-compatible section_overview fields at zero LLM cost."""
        return {
            "paper_title": comp_doc.paper_title or doc.title,
            "high_level_summary": comp_doc.executive_takeaway,
            "sections": [],
        }

    async def run_phase1_comprehension(
        self,
        paper_id: str,
        doc: ParsedDocument,
        job_id: Optional[str] = None,
        update_progress_callback: Optional[Callable[[str, str, float], Awaitable[None]]] = None,
        profile: Optional[BackgroundProfileVO] = None,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = settings.LLM_THINKING_MODE,
        db: Optional[AsyncSession] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Phase 1 (Critical Path): Synthesize and deterministically validate the flagship
        4-5 section ComprehensionDocument so users can read immediately.
        """
        logger.info(f"Orchestrator Phase 1 starting for paper {paper_id} (thinking={thinking_mode})")

        if update_progress_callback:
            await update_progress_callback(
                "MULTIMODAL_SYNTHESIS",
                "Synthesizing 4-5 section Comprehension Document with Multimodal LLM...",
                55.0,
            )

        telemetry_runs: List[AgentRunTelemetry] = []
        available_fig_ids: Optional[Set[str]] = (
            {img.figure_id for img in images} if images is not None else None
        )

        comp_res = await self._comprehension_agent.synthesize(
            doc=doc,
            profile=profile,
            images=images,
            thinking_mode=thinking_mode,
            job_id=job_id,
            paper_id=paper_id,
            user_id=user_id,
            retry_count=0,
            persist_run=False,
            telemetry_sink=telemetry_runs,
        )

        if update_progress_callback:
            await update_progress_callback(
                "VALIDATING",
                "Validating 4-5 section structure, figures & LaTeX...",
                85.0,
            )

        # Deterministic Python validation (zero LLM calls)
        validation_res: ValidationResult = self._validator.validate_comprehension(
            comprehension_doc=comp_res,
            parsed_doc=doc,
            available_figure_ids=available_fig_ids,
        )

        # Feedback-driven single retry when deterministic validation flags issues
        if not validation_res.passed or validation_res.confidence < 0.6:
            logger.warning(
                f"Deterministic validation flagged issues ({validation_res.issues}); "
                "retrying ComprehensionAgent once with explicit corrective feedback..."
            )
            comp_res = await self._comprehension_agent.synthesize(
                doc=doc,
                profile=profile,
                images=images,
                thinking_mode=thinking_mode,
                job_id=job_id,
                paper_id=paper_id,
                user_id=user_id,
                validation_issues=validation_res.issues,
                suggested_corrections=validation_res.suggested_corrections,
                retry_count=1,
                persist_run=False,
                telemetry_sink=telemetry_runs,
            )
            validation_res = self._validator.validate_comprehension(
                comprehension_doc=comp_res,
                parsed_doc=doc,
                available_figure_ids=available_fig_ids,
            )

        await self._persist_telemetry(telemetry_runs, db=db)

        active_profile = profile or BackgroundProfileVO()
        model_name = getattr(self._comprehension_agent.llm, "model_name", settings.LLM_MODEL)

        return {
            "comprehension_document": comp_res.model_dump() if isinstance(comp_res, ComprehensionDocument) else {},
            "section_count": len(comp_res.sections) if comp_res else 0,
            "profile_hash": active_profile.profile_hash(),
            "profile_snapshot": active_profile.to_snapshot(),
            "thinking_mode": thinking_mode,
            "model_used": model_name,
            "section_overview": self._derive_lightweight_overview(doc, comp_res),
            "math_visuals": {},
            "related_research": {},
            "validation_status": validation_res.model_dump(),
            "telemetry": telemetry_runs,
        }

    async def run_phase2_enrichment(
        self,
        paper_id: str,
        doc: ParsedDocument,
        job_id: Optional[str] = None,
        db: Optional[AsyncSession] = None,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Phase 2 (Async Enrichment): Run MathVisualAgent and RelatedWorksGapsAgent on the FAST tier
        using in-memory section context (zero VectorRetriever race, zero concurrent session sharing).
        """
        logger.info(f"Orchestrator Phase 2 enrichment starting for paper {paper_id}")

        math_texts = self._context_selector.select_context(doc, topic="math", top_k=4)
        related_texts = self._context_selector.select_context(doc, topic="related_works", top_k=4)
        telemetry_runs: List[AgentRunTelemetry] = []

        math_res, related_res = await asyncio.gather(
            self._math_agent.analyze(
                doc,
                math_texts,
                doc.equations,
                job_id=job_id,
                paper_id=paper_id,
                user_id=user_id,
                thinking_mode="off",
                persist_run=False,
                telemetry_sink=telemetry_runs,
            ),
            self._related_agent.analyze(
                doc,
                related_texts,
                doc.citations,
                job_id=job_id,
                paper_id=paper_id,
                user_id=user_id,
                thinking_mode="off",
                persist_run=False,
                telemetry_sink=telemetry_runs,
            ),
        )

        secondary_val = self._validator.validate_secondary_outputs(
            math_visuals=math_res,
            related_works=related_res,
        )

        await self._persist_telemetry(telemetry_runs, db=db)

        return {
            "math_visuals": math_res.model_dump(),
            "related_research": related_res.model_dump(),
            "secondary_validation": secondary_val.model_dump(),
            "telemetry": telemetry_runs,
        }

    async def orchestrate_analysis(
        self,
        paper_id: str,
        doc: ParsedDocument,
        job_id: Optional[str] = None,
        update_progress_callback: Optional[Callable[[str, str, float], Awaitable[None]]] = None,
        profile: Optional[BackgroundProfileVO] = None,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = settings.LLM_THINKING_MODE,
        run_enrichment: bool = False,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Run Phase 1 comprehension (and optionally Phase 2 enrichment synchronously if requested)."""
        phase1 = await self.run_phase1_comprehension(
            paper_id=paper_id,
            doc=doc,
            job_id=job_id,
            update_progress_callback=update_progress_callback,
            profile=profile,
            images=images,
            thinking_mode=thinking_mode,
            user_id=user_id,
        )
        if run_enrichment:
            phase2 = await self.run_phase2_enrichment(
                paper_id=paper_id,
                doc=doc,
                job_id=job_id,
                user_id=user_id,
            )
            phase1["math_visuals"] = phase2["math_visuals"]
            phase1["related_research"] = phase2["related_research"]
        return phase1