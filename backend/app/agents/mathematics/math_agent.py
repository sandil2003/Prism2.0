from typing import Any, Dict, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base.base_agent import BaseAgent
from app.domain.value_objects import AgentRunTelemetry, ModelTier, ParsedDocument
from app.providers.llm.base import BaseLLMProvider
from app.schemas.schemas import MathVisualOutput


class MathVisualAgent(BaseAgent):
    """Math & Visual Agent (FAST model tier): analyzes equations, variables, and visualization specs."""

    def __init__(
        self,
        db: Optional[AsyncSession] = None,
        llm_provider: Optional[BaseLLMProvider] = None,
    ) -> None:
        super().__init__(
            name="MathVisualAgent",
            db=db,
            llm_provider=llm_provider,
            tier=ModelTier.FAST,
        )

    async def analyze(
        self,
        doc: ParsedDocument,
        relevant_chunks: List[str],
        extracted_equations: List[Dict[str, Any]],
        job_id: Optional[str] = None,
        paper_id: Optional[str] = None,
        user_id: Optional[str] = None,
        thinking_mode: str = "off",
        persist_run: bool = True,
        telemetry_sink: Optional[List[AgentRunTelemetry]] = None,
    ) -> MathVisualOutput:
        system_prompt = (
            "You are Prism's Mathematical & Visual Understanding Agent.\n"
            "Analyze the equations, variables, formulas, and quantitative relationships in the paper.\n"
            "For every key equation: convert to LaTeX, explain variables, what it calculates, why it is used, "
            "mathematical intuition, parameter effects, and methodology connection.\n"
            "Generate useful visualization specifications (type: function, probability_distribution, data_flow, conceptual) "
            "for key equations when visual intuition is helpful."
        )

        eq_text = "\n".join(
            f"{eq.get('equation_number')}: {eq.get('latex')}" for eq in extracted_equations
        ) or "No explicit equations pre-extracted; inspect methodology excerpts below."
        context = "\n---\n".join(relevant_chunks[:4])

        prompt = (
            f"Paper Title: {doc.title}\n"
            f"Extracted Equations:\n{eq_text}\n\n"
            f"Methodology Context Excerpts:\n{context}\n\n"
            "Generate the MathVisualOutput structured JSON."
        )

        return await self.run_structured(
            prompt=prompt,
            response_model=MathVisualOutput,
            system_prompt=system_prompt,
            job_id=job_id,
            paper_id=paper_id,
            user_id=user_id,
            thinking_mode=thinking_mode,
            persist_run=persist_run,
            telemetry_sink=telemetry_sink,
        )