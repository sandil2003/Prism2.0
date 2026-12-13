from typing import Any, Awaitable, Callable, Dict, List, Optional, Set
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base.base_agent import BaseAgent
from app.agents.comprehension.comprehension_agent import ComprehensionAgent
from app.agents.mathematics.math_agent import MathVisualAgent
from app.agents.orchestrator.context_selector import IContextSelector, InMemorySectionContextSelector
from app.agents.planner.planner_agent import PlannerAgent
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
from app.schemas.schemas import (
    ComprehensionDocument,
    ExecutionPlan,
    UnifiedAnalysisOutput,
    ValidationResult,
)
from app.services.planning_tools import ToolRegistry, build_default_tool_registry


class OrchestratorAgent:
    """
    Pure 2-Call Planner Architecture Coordinator:
    - LLM Call #1: PlannerAgent (FAST tier) generates a profile-calibrated, paper-faithful
      ExecutionPlan (1..MAX_SUMMARY_SECTIONS sections + targeted deterministic tool queries).
    - Zero-LLM Workers: RelatedWorksGapsAgent & MathVisualAgent execute planning tools and
      prepare verified Evidence Packets without making any LLM calls.
    - LLM Call #2: ComprehensionAgent (PRIMARY tier, multimodal) synthesizes Summary,
      Math Intuition, and Related Works / Gaps in one unified grounded call.
    - Zero-LLM Post-Processing: MathVisualAgent renders GraphGeneratorTool SVGs and
      ValidationAgent deterministically auto-repairs & validates the output.
    """

    def __init__(
        self,
        db: Optional[AsyncSession] = None,
        context_selector: Optional[IContextSelector] = None,
        tool_registry: Optional[ToolRegistry] = None,
        planner_agent: Optional[PlannerAgent] = None,
        comprehension_agent: Optional[ComprehensionAgent] = None,
        math_agent: Optional[MathVisualAgent] = None,
        related_agent: Optional[RelatedWorksGapsAgent] = None,
        validator: Optional[ValidationAgent] = None,
        llm_config: Optional[ResolvedLLMConfig] = None,
    ) -> None:
        self._db = db
        self._llm_config = llm_config
        self._context_selector = context_selector or InMemorySectionContextSelector()
        self._tool_registry = tool_registry or build_default_tool_registry(
            context_selector=self._context_selector
        )
        self._planner_agent = planner_agent or PlannerAgent(
            db=None,
            llm_provider=LLMProviderFactory.create_for_config(llm_config, ModelTier.FAST),
            tool_registry=self._tool_registry,
        )
        self._comprehension_agent = comprehension_agent or ComprehensionAgent(
            db=None,
            llm_provider=LLMProviderFactory.create_for_config(llm_config, ModelTier.PRIMARY),
        )
        self._math_agent = math_agent or MathVisualAgent()
        self._related_agent = related_agent or RelatedWorksGapsAgent(
            tool_registry=self._tool_registry
        )
        self._validator = validator or ValidationAgent(db=None)

    async def _persist_telemetry(
        self,
        runs: List[AgentRunTelemetry],
        db: Optional[AsyncSession] = None,
    ) -> None:
        """Persist collected AgentRun telemetry sequentially to avoid concurrent AsyncSession usage."""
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
    def _derive_lightweight_overview(
        doc: ParsedDocument,
        comp_doc: ComprehensionDocument,
    ) -> Dict[str, Any]:
        """Populate backward-compatible section_overview fields at zero LLM cost."""
        return {
            "paper_title": comp_doc.paper_title or doc.title,
            "high_level_summary": comp_doc.executive_takeaway,
            "sections": [],
        }

    async def run_planned_analysis(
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
        Execute the Pure 2-Call Planned Analysis:
        Call #1 (PlannerAgent) -> Zero-LLM Evidence Workers -> Call #2 (Unified Synthesizer)
        -> Zero-LLM Graph Rendering & Deterministic Validation.
        """
        logger.info(f"Orchestrator 2-call planned analysis starting for paper {paper_id}")
        telemetry_runs: List[AgentRunTelemetry] = []
        available_fig_ids: Optional[Set[str]] = (
            {img.figure_id for img in images} if images is not None else None
        )

        # --- Step 1: LLM Call #1 (PlannerAgent, FAST tier) ---
        if update_progress_callback:
            await update_progress_callback(
                "PLANNING",
                "Designing paper-faithful analysis plan and tool queries...",
                40.0,
            )
        plan: ExecutionPlan = await self._planner_agent.plan(
            doc=doc,
            profile=profile,
            images=images,
            job_id=job_id,
            paper_id=paper_id,
            user_id=user_id,
            persist_run=False,
            telemetry_sink=telemetry_runs,
        )

        # --- Step 2: Zero-LLM Deterministic Specialist Workers ---
        if update_progress_callback:
            await update_progress_callback(
                "GATHERING_EVIDENCE",
                "Gathering verified literature, concept definitions & equations...",
                52.0,
            )
        math_evidence = self._math_agent.prepare_math_evidence(
            extracted_equations=doc.equations,
            planned_equation_keys=plan.key_equations_to_explain,
            math_depth_guidance=plan.math_depth_guidance,
        )
        literature_evidence = await self._related_agent.gather_literature_evidence(
            doc=doc,
            plan=plan,
        )

        # --- Step 3: LLM Call #2 (Final Unified Multimodal Synthesizer, PRIMARY tier) ---
        if update_progress_callback:
            await update_progress_callback(
                "MULTIMODAL_SYNTHESIS",
                "Synthesizing Summary, Math Intuition & Future Work from verified evidence...",
                65.0,
            )
        unified: UnifiedAnalysisOutput = await self._comprehension_agent.synthesize_unified(
            doc=doc,
            plan=plan,
            math_evidence=math_evidence,
            literature_evidence=literature_evidence,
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

        # --- Step 4: Deterministic Pre-Validation Auto-Repair & Validation (0 LLM calls) ---
        if update_progress_callback:
            await update_progress_callback(
                "VALIDATING",
                "Repairing metadata, rendering math visuals & validating output...",
                85.0,
            )

        comp_res = self._validator.repair_comprehension(
            unified.comprehension_document,
            parsed_doc=doc,
            available_figure_ids=available_fig_ids,
        ) or unified.comprehension_document

        validation_res: ValidationResult = self._validator.validate_comprehension(
            comprehension_doc=comp_res,
            parsed_doc=doc,
            available_figure_ids=available_fig_ids,
        )

        # Only spend a retry when non-repairable hard structural/LaTeX/grounding issues remain
        if not validation_res.passed or validation_res.confidence < 0.6:
            logger.warning(
                f"Deterministic validation flagged non-repairable issues ({validation_res.issues}); "
                "retrying final synthesis once with explicit corrective feedback..."
            )
            unified = await self._comprehension_agent.synthesize_unified(
                doc=doc,
                plan=plan,
                math_evidence=math_evidence,
                literature_evidence=literature_evidence,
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
            comp_res = self._validator.repair_comprehension(
                unified.comprehension_document,
                parsed_doc=doc,
                available_figure_ids=available_fig_ids,
            ) or unified.comprehension_document
            validation_res = self._validator.validate_comprehension(
                comprehension_doc=comp_res,
                parsed_doc=doc,
                available_figure_ids=available_fig_ids,
            )

        # --- Step 5: Zero-LLM Math Finalization & GraphGeneratorTool Rendering ---
        math_res = await self._math_agent.finalize_and_render(
            math_output=unified.math_visuals,
            has_extracted_equations=math_evidence.has_equations,
        )
        related_res = unified.related_research

        secondary_val = self._validator.validate_secondary_outputs(
            math_visuals=math_res,
            related_works=related_res,
        )
        combined_validation = ValidationResult(
            passed=validation_res.passed and secondary_val.passed,
            confidence=round(min(validation_res.confidence, secondary_val.confidence), 2),
            issues=validation_res.issues + secondary_val.issues,
            suggested_corrections=list(
                dict.fromkeys(validation_res.suggested_corrections + secondary_val.suggested_corrections)
            ),
        )

        await self._persist_telemetry(telemetry_runs, db=db)

        active_profile = profile or BackgroundProfileVO()
        model_name = getattr(self._comprehension_agent.llm, "model_name", settings.LLM_MODEL)

        return {
            "comprehension_document": comp_res.model_dump(),
            "section_count": len(comp_res.sections),
            "profile_hash": active_profile.profile_hash(),
            "profile_snapshot": active_profile.to_snapshot(),
            "thinking_mode": thinking_mode,
            "model_used": model_name,
            "section_overview": self._derive_lightweight_overview(doc, comp_res),
            "math_visuals": math_res.model_dump(),
            "related_research": related_res.model_dump(),
            "validation_status": combined_validation.model_dump(),
            "execution_plan": plan.model_dump(),
            "telemetry": telemetry_runs,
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
        Profile-calibrated Summary regeneration flow (used by AnalysisResultsService when
        reusing baseline math_visuals & related_research): runs PlannerAgent + zero-LLM
        web concept lookup + ComprehensionAgent + deterministic repair/validation.
        """
        telemetry_runs: List[AgentRunTelemetry] = []
        available_fig_ids: Optional[Set[str]] = (
            {img.figure_id for img in images} if images is not None else None
        )

        if update_progress_callback:
            await update_progress_callback(
                "PLANNING",
                "Adapting Summary plan to your reading profile...",
                35.0,
            )
        plan = await self._planner_agent.plan(
            doc=doc,
            profile=profile,
            images=images,
            job_id=job_id,
            paper_id=paper_id,
            user_id=user_id,
            persist_run=False,
            telemetry_sink=telemetry_runs,
        )
        literature_evidence = await self._related_agent.gather_literature_evidence(
            doc=doc,
            plan=plan,
        )

        if update_progress_callback:
            await update_progress_callback(
                "MULTIMODAL_SYNTHESIS",
                "Synthesizing Summary calibrated to your reading profile...",
                65.0,
            )
        comp_res = await self._comprehension_agent.synthesize(
            doc=doc,
            profile=profile,
            images=images,
            thinking_mode=thinking_mode,
            job_id=job_id,
            paper_id=paper_id,
            user_id=user_id,
            plan=plan,
            literature_evidence=literature_evidence,
            retry_count=0,
            persist_run=False,
            telemetry_sink=telemetry_runs,
        )

        if update_progress_callback:
            await update_progress_callback(
                "VALIDATING",
                "Validating Summary structure, figures & LaTeX...",
                88.0,
            )
        comp_res = self._validator.repair_comprehension(
            comp_res,
            parsed_doc=doc,
            available_figure_ids=available_fig_ids,
        ) or comp_res

        validation_res = self._validator.validate_comprehension(
            comprehension_doc=comp_res,
            parsed_doc=doc,
            available_figure_ids=available_fig_ids,
        )
        if not validation_res.passed or validation_res.confidence < 0.6:
            comp_res = await self._comprehension_agent.synthesize(
                doc=doc,
                profile=profile,
                images=images,
                thinking_mode=thinking_mode,
                job_id=job_id,
                paper_id=paper_id,
                user_id=user_id,
                plan=plan,
                literature_evidence=literature_evidence,
                validation_issues=validation_res.issues,
                suggested_corrections=validation_res.suggested_corrections,
                retry_count=1,
                persist_run=False,
                telemetry_sink=telemetry_runs,
            )
            comp_res = self._validator.repair_comprehension(
                comp_res,
                parsed_doc=doc,
                available_figure_ids=available_fig_ids,
            ) or comp_res
            validation_res = self._validator.validate_comprehension(
                comprehension_doc=comp_res,
                parsed_doc=doc,
                available_figure_ids=available_fig_ids,
            )

        await self._persist_telemetry(telemetry_runs, db=db)

        active_profile = profile or BackgroundProfileVO()
        model_name = getattr(self._comprehension_agent.llm, "model_name", settings.LLM_MODEL)

        return {
            "comprehension_document": comp_res.model_dump(),
            "section_count": len(comp_res.sections),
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

    async def orchestrate_analysis(
        self,
        paper_id: str,
        doc: ParsedDocument,
        job_id: Optional[str] = None,
        update_progress_callback: Optional[Callable[[str, str, float], Awaitable[None]]] = None,
        profile: Optional[BackgroundProfileVO] = None,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = settings.LLM_THINKING_MODE,
        user_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Primary entrypoint running the complete 2-call planned analysis."""
        return await self.run_planned_analysis(
            paper_id=paper_id,
            doc=doc,
            job_id=job_id,
            update_progress_callback=update_progress_callback,
            profile=profile,
            images=images,
            thinking_mode=thinking_mode,
            user_id=user_id,
        )
