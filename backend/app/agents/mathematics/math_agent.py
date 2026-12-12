from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.base.base_agent import BaseAgent
from app.core.config import settings
from app.core.logging import logger
from app.domain.value_objects import AgentRunTelemetry, ModelTier, ParsedDocument
from app.providers.llm.base import BaseLLMProvider
from app.schemas.schemas import MathVisualOutput
from app.services.visualization.graph_tool import GraphGeneratorTool, IGraphGeneratorTool


class MathVisualAgent(BaseAgent):
    """
    Math & Visual Agent (FAST model tier): analyzes up to MAX_EXTRACTED_EQUATIONS equations
    and invokes its injected GraphGeneratorTool to render visual intuition diagrams.
    """

    def __init__(
        self,
        db: Optional[AsyncSession] = None,
        llm_provider: Optional[BaseLLMProvider] = None,
        graph_tool: Optional[IGraphGeneratorTool] = None,
    ) -> None:
        super().__init__(
            name="MathVisualAgent",
            db=db,
            llm_provider=llm_provider,
            tier=ModelTier.FAST,
        )
        self._graph_tool: IGraphGeneratorTool = graph_tool or GraphGeneratorTool()

    @property
    def graph_tool(self) -> IGraphGeneratorTool:
        return self._graph_tool

    @property
    def tools(self) -> Tuple[IGraphGeneratorTool, ...]:
        return (self._graph_tool,)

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
        max_eq = max(1, int(settings.MAX_EXTRACTED_EQUATIONS))
        capped_equations = list(extracted_equations[:max_eq])

        tool_catalog = "\n".join(f"- {t.name}: {t.description}" for t in self.tools)
        system_prompt = (
            "You are Prism's Mathematical & Visual Understanding Agent.\n"
            f"Available Tools:\n{tool_catalog}\n\n"
            f"Analyze EVERY extracted equation (up to a maximum of {max_eq} equations).\n"
            "For every equation provided: output clean LaTeX, explain all variables, what it calculates, "
            "why it is used, mathematical intuition, parameter effects, and methodology connection.\n"
            "If NO equations were extracted by the document parser, return an empty equations list—do not invent fake equations.\n"
            "Emit visualization specifications (type: function, probability_distribution, data_flow, conceptual) "
            "when visual intuition helps explain the equations; your `graph_generator` tool will execute each specification."
        )

        eq_text = (
            "\n".join(f"{eq.get('equation_number')}: {eq.get('latex')}" for eq in capped_equations)
            if capped_equations
            else "No equations were extracted from this document by Docling."
        )
        context = "\n---\n".join(relevant_chunks[:4])

        prompt = (
            f"Paper Title: {doc.title}\n"
            f"Extracted Equations (max {max_eq}):\n{eq_text}\n\n"
            f"Methodology Context Excerpts:\n{context}\n\n"
            "Generate the MathVisualOutput structured JSON."
        )

        output = await self.run_structured(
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

        # Enforce strict max-10 equation ceiling and render specs via GraphGeneratorTool
        output.equations = list(output.equations[:max_eq])
        for spec in output.visualizations:
            try:
                tool_res = await self._graph_tool.execute(spec)
                spec.svg_content = tool_res.svg_content
                spec.image_url = tool_res.image_path
            except Exception as vis_err:
                logger.warning(f"GraphGeneratorTool failed for '{spec.title}': {vis_err}")

        return output


        # Enforce strict max-10 equation ceiling and render specs via GraphGeneratorTool
        output.equations = list(output.equations[:max_eq])
        for spec in output.visualizations:
            try:
                tool_res = await self._graph_tool.execute(spec)
                spec.svg_content = tool_res.svg_content
                spec.image_url = tool_res.image_path
            except Exception as vis_err:
                logger.warning(f"GraphGeneratorTool failed for '{spec.title}': {vis_err}")

        return output