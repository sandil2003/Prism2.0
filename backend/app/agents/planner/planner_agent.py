from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base.base_agent import BaseAgent
from app.agents.prompts import PlannerPromptBuilder
from app.core.config import settings
from app.domain.value_objects import (
    AgentRunTelemetry,
    BackgroundProfileVO,
    ImagePayload,
    ModelTier,
    ParsedDocument,
)
from app.providers.llm.base import BaseLLMProvider
from app.schemas.schemas import ExecutionPlan
from app.services.planning_tools import ToolRegistry, build_default_tool_registry


class PlannerAgent(BaseAgent):
    """
    LLM Call #1 (FAST model tier):
    Inspects the reader's BackgroundProfileVO, a compact paper manifest (outline, equations,
    figure captions, top citations), and the registered planning tools to generate a cohesive,
    paper-faithful ExecutionPlan (4 to 8 sections).
    """

    def __init__(
        self,
        db: Optional[AsyncSession] = None,
        llm_provider: Optional[BaseLLMProvider] = None,
        tool_registry: Optional[ToolRegistry] = None,
        prompt_builder: Optional[PlannerPromptBuilder] = None,
    ) -> None:
        super().__init__(
            name="PlannerAgent",
            db=db,
            llm_provider=llm_provider,
            tier=ModelTier.FAST,
        )
        self._tool_registry = tool_registry or build_default_tool_registry()
        self._prompt_builder = prompt_builder or PlannerPromptBuilder()

    async def plan(
        self,
        doc: ParsedDocument,
        profile: Optional[BackgroundProfileVO] = None,
        images: Optional[List[ImagePayload]] = None,
        job_id: Optional[str] = None,
        paper_id: Optional[str] = None,
        user_id: Optional[str] = None,
        persist_run: bool = False,
        telemetry_sink: Optional[List[AgentRunTelemetry]] = None,
    ) -> ExecutionPlan:
        """Generate a profile-calibrated ExecutionPlan and targeted deterministic tool queries."""
        active_profile = profile or BackgroundProfileVO()
        max_sections = settings.MAX_SUMMARY_SECTIONS
        max_queries = settings.PLANNER_MAX_SEARCH_QUERIES

        system_prompt = self._prompt_builder.build_system_prompt(
            tool_catalog=self._tool_registry.describe_for_planner(),
            profile=active_profile,
            min_sections=settings.MIN_SUMMARY_SECTIONS,
            max_sections=max_sections,
            max_queries=max_queries,
        )
        prompt = self._prompt_builder.build_user_prompt(doc=doc, images=images)

        plan = await self.run_structured(
            prompt=prompt,
            response_model=ExecutionPlan,
            system_prompt=system_prompt,
            temperature=0.1,
            job_id=job_id,
            paper_id=paper_id,
            user_id=user_id,
            thinking_mode="off",
            persist_run=persist_run,
            telemetry_sink=telemetry_sink,
        )

        trimmed_sections = [
            sec.model_copy(update={"order": idx})
            for idx, sec in enumerate(plan.planned_sections[:max_sections], start=1)
        ]
        return plan.model_copy(
            update={
                "planned_sections": trimmed_sections,
                "academic_search_queries": list(plan.academic_search_queries[:max_queries]),
                "web_concept_queries": list(plan.web_concept_queries[:max_queries]),
                "focus_section_titles": list(plan.focus_section_titles[:6]),
                "key_equations_to_explain": list(
                    plan.key_equations_to_explain[: settings.MAX_EXTRACTED_EQUATIONS]
                ),
            }
        )
