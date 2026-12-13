from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from app.core.config import settings
from app.core.logging import logger
from app.schemas.schemas import MathVisualOutput
from app.services.visualization.graph_tool import GraphGeneratorTool, IGraphGeneratorTool


@dataclass(frozen=True)
class MathEvidencePacket:
    """Immutable deterministic equation packet prepared pre-synthesis (zero LLM calls)."""

    equations: Tuple[Dict[str, Any], ...]
    equation_count: int
    has_equations: bool
    math_depth_guidance: str = ""

    def format_for_synthesizer(self) -> str:
        """Render the verified equation list for LLM Call #2 without heuristic surrounding-text slicing."""
        if not self.has_equations:
            return (
                "No standalone equations were extracted by Docling. "
                "Return an empty `math_visuals.equations` list—do not invent fake equations."
            )

        lines = []
        for idx, eq in enumerate(self.equations, start=1):
            label = eq.get("equation_number") or f"Eq. {idx}"
            latex = eq.get("latex", "")
            page = eq.get("page_number")
            page_hint = f" (p. {page})" if page else ""
            lines.append(f"- {label}{page_hint}: `{latex}`")

        guidance = (
            f"\nDepth Guidance: {self.math_depth_guidance}"
            if self.math_depth_guidance
            else ""
        )
        return "\n".join(lines) + guidance


class MathVisualAgent:
    """
    Zero-LLM deterministic Math & Visualization Worker:
    - Pre-synthesis: validates, deduplicates, and caps Docling equations (max 10) without
      heuristic surrounding-text definition slicing (Call #2 reads full paper Markdown directly).
    - Post-synthesis: enforces the max-10 equation ceiling and executes GraphGeneratorTool
      on every VisualizationSpec emitted by Call #2 to render real SVGs and PNGs.
    """

    def __init__(
        self,
        graph_tool: Optional[IGraphGeneratorTool] = None,
        max_equations: Optional[int] = None,
    ) -> None:
        self._graph_tool = graph_tool or GraphGeneratorTool()
        self._max_equations = max(1, max_equations or settings.MAX_EXTRACTED_EQUATIONS)

    @property
    def tools(self) -> List[IGraphGeneratorTool]:
        """Expose tools registered with this worker."""
        return [self._graph_tool]

    def prepare_math_evidence(
        self,
        extracted_equations: Sequence[Dict[str, Any]],
        planned_equation_keys: Optional[Sequence[str]] = None,
        math_depth_guidance: str = "",
    ) -> MathEvidencePacket:
        """
        Deterministically clean, deduplicate, and cap Docling-extracted equations (0 LLM calls).
        Intentionally does NOT locate or slice surrounding prose definitions to avoid false matches.
        """
        cleaned: List[Dict[str, Any]] = []
        seen_latex: set[str] = set()

        for eq in extracted_equations or ():
            latex = " ".join(str(eq.get("latex") or "").split()).strip()
            if not latex:
                continue
            dedup_key = latex.replace(" ", "")
            if dedup_key in seen_latex:
                continue
            seen_latex.add(dedup_key)
            cleaned.append(
                {
                    "equation_number": eq.get("equation_number") or f"Eq. {len(cleaned) + 1}",
                    "latex": latex,
                    "page_number": eq.get("page_number"),
                }
            )
            if len(cleaned) >= self._max_equations:
                break

        # If Planner prioritized specific equation labels, keep all cleaned equations in deterministic order
        if planned_equation_keys and cleaned:
            priority = {k.strip().lower() for k in planned_equation_keys if k and k.strip()}
            cleaned.sort(
                key=lambda item: (
                    0 if str(item.get("equation_number") or "").strip().lower() in priority else 1
                )
            )

        return MathEvidencePacket(
            equations=tuple(cleaned),
            equation_count=len(cleaned),
            has_equations=len(cleaned) > 0,
            math_depth_guidance=math_depth_guidance.strip(),
        )

    async def finalize_and_render(
        self,
        math_output: MathVisualOutput,
        has_extracted_equations: bool = True,
    ) -> MathVisualOutput:
        """
        Enforce equation bounds and execute GraphGeneratorTool on Call #2's visualization specs
        (0 LLM calls).
        """
        if not has_extracted_equations:
            math_output.equations = []
        else:
            math_output.equations = list(math_output.equations[: self._max_equations])

        for spec in math_output.visualizations:
            try:
                tool_res = await self._graph_tool.execute(spec)
                spec.svg_content = tool_res.svg_content
                spec.image_url = tool_res.image_path
            except Exception as vis_err:
                logger.warning(f"GraphGeneratorTool failed for '{spec.title}': {vis_err}")

        return math_output
