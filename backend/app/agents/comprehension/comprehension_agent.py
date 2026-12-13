from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base.base_agent import BaseAgent
from app.agents.mathematics.math_agent import MathEvidencePacket
from app.agents.prompts import SynthesisPromptBuilder
from app.agents.related_works.related_works_agent import LiteratureEvidencePacket
from app.core.config import settings
from app.domain.value_objects import (
    AgentRunTelemetry,
    BackgroundProfileVO,
    ImagePayload,
    ModelTier,
    ParsedDocument,
)
from app.providers.llm.base import BaseLLMProvider
from app.schemas.schemas import ComprehensionDocument, ExecutionPlan, UnifiedAnalysisOutput


class ComprehensionAgent(BaseAgent):
    """
    LLM Call #2 (PRIMARY model tier, multimodal):
    Consumes PlannerAgent's ExecutionPlan, verified zero-LLM specialist evidence
    (MathEvidencePacket + LiteratureEvidencePacket), filtered key figures, and paper Markdown
    to produce the complete UnifiedAnalysisOutput (paper-faithful 4-8 section Summary,
    Math Intuition equation analyses, and Related Works / Gaps / Future Directions) in one call.
    """

    def __init__(
        self,
        db: Optional[AsyncSession] = None,
        llm_provider: Optional[BaseLLMProvider] = None,
        prompt_builder: Optional[SynthesisPromptBuilder] = None,
    ) -> None:
        super().__init__(
            name="ComprehensionAgent",
            db=db,
            llm_provider=llm_provider,
            tier=ModelTier.PRIMARY,
        )
        self._prompt_builder = prompt_builder or SynthesisPromptBuilder()

    async def synthesize_unified(
        self,
        doc: ParsedDocument,
        plan: ExecutionPlan,
        math_evidence: MathEvidencePacket,
        literature_evidence: LiteratureEvidencePacket,
        profile: Optional[BackgroundProfileVO] = None,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = settings.LLM_THINKING_MODE,
        job_id: Optional[str] = None,
        paper_id: Optional[str] = None,
        user_id: Optional[str] = None,
        validation_issues: Optional[List[str]] = None,
        suggested_corrections: Optional[List[str]] = None,
        retry_count: int = 0,
        persist_run: bool = False,
        telemetry_sink: Optional[List[AgentRunTelemetry]] = None,
    ) -> UnifiedAnalysisOutput:
        """
        Execute LLM Call #2: synthesize ComprehensionDocument + MathVisualOutput +
        RelatedWorksGapsOutput together from the ExecutionPlan and verified Evidence Dossier.
        """
        active_profile = profile or BackgroundProfileVO()
        system_prompt = self._prompt_builder.build_unified_system_prompt(profile=active_profile)
        prompt = self._prompt_builder.build_unified_user_prompt(
            doc=doc,
            plan=plan,
            math_evidence=math_evidence,
            literature_evidence=literature_evidence,
            images=images,
            validation_issues=validation_issues,
            suggested_corrections=suggested_corrections,
        )

        return await self.run_structured(
            prompt=prompt,
            response_model=UnifiedAnalysisOutput,
            system_prompt=system_prompt,
            job_id=job_id,
            paper_id=paper_id,
            user_id=user_id,
            images=images,
            thinking_mode=thinking_mode,
            retry_count=retry_count,
            persist_run=persist_run,
            telemetry_sink=telemetry_sink,
        )

    async def synthesize(
        self,
        doc: ParsedDocument,
        profile: Optional[BackgroundProfileVO] = None,
        images: Optional[List[ImagePayload]] = None,
        thinking_mode: str = settings.LLM_THINKING_MODE,
        job_id: Optional[str] = None,
        paper_id: Optional[str] = None,
        user_id: Optional[str] = None,
        plan: Optional[ExecutionPlan] = None,
        literature_evidence: Optional[LiteratureEvidencePacket] = None,
        validation_issues: Optional[List[str]] = None,
        suggested_corrections: Optional[List[str]] = None,
        retry_count: int = 0,
        persist_run: bool = True,
        telemetry_sink: Optional[List[AgentRunTelemetry]] = None,
    ) -> ComprehensionDocument:
        """Synthesize a standalone Summary ComprehensionDocument (used for profile regeneration & unit tests)."""
        active_profile = profile or BackgroundProfileVO()
        system_prompt = self._prompt_builder.build_summary_only_system_prompt(profile=active_profile)
        prompt = self._prompt_builder.build_summary_only_user_prompt(
            doc=doc,
            plan=plan,
            literature_evidence=literature_evidence,
            images=images,
            validation_issues=validation_issues,
            suggested_corrections=suggested_corrections,
        )

        return await self.run_structured(
            prompt=prompt,
            response_model=ComprehensionDocument,
            system_prompt=system_prompt,
            job_id=job_id,
            paper_id=paper_id,
            user_id=user_id,
            images=images,
            thinking_mode=thinking_mode,
            retry_count=retry_count,
            persist_run=persist_run,
            telemetry_sink=telemetry_sink,
        )
