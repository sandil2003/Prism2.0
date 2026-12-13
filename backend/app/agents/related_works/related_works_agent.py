import asyncio
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from app.domain.value_objects import ParsedDocument
from app.providers.research.research_provider import IResearchProvider
from app.schemas.schemas import ExecutionPlan
from app.services.planning_tools import ToolRegistry, ToolResult, build_default_tool_registry


@dataclass(frozen=True)
class LiteratureEvidencePacket:
    """Immutable deterministic literature, web concept, and limitation dossier (zero LLM calls)."""

    external_papers: Tuple[Dict[str, Any], ...] = field(default_factory=tuple)
    web_concepts: Tuple[Dict[str, Any], ...] = field(default_factory=tuple)
    enriched_citations: Tuple[Dict[str, Any], ...] = field(default_factory=tuple)
    focus_sections: Tuple[Dict[str, Any], ...] = field(default_factory=tuple)
    limitation_quotes: Tuple[str, ...] = field(default_factory=tuple)

    def format_for_synthesizer(self) -> str:
        """Format gathered non-LLM evidence cleanly for LLM Call #2."""
        blocks: List[str] = []

        if self.web_concepts:
            concept_lines = [
                f"- **{c.get('title') or c.get('concept')}**: {c.get('summary', '')}"
                for c in self.web_concepts
            ]
            blocks.append(
                "### Verified Prerequisite Concept Definitions (for Reader Profile Calibration)\n"
                + "\n".join(concept_lines)
            )

        if self.external_papers:
            paper_lines = []
            for p in self.external_papers:
                year = f" ({p['year']})" if p.get("year") else ""
                cites = f", {p['citation_count']} cites" if p.get("citation_count") else ""
                venue = f", {p['venue']}" if p.get("venue") else ""
                abstract = f" — {p['abstract'][:240]}" if p.get("abstract") else ""
                paper_lines.append(f"- {p.get('title')}{year}{venue}{cites}{abstract}")
            blocks.append(
                "### Verified External Literature (OpenAlex & Semantic Scholar)\n"
                + "\n".join(paper_lines)
            )

        if self.enriched_citations:
            cit_lines = []
            for c in self.enriched_citations:
                key = f"{c['citation_key']} " if c.get("citation_key") else ""
                year = f" ({c['year']})" if c.get("year") else ""
                abstract = f" — {c['abstract'][:200]}" if c.get("abstract") else ""
                cit_lines.append(f"- {key}{c.get('title')}{year}{abstract}")
            blocks.append(
                "### Enriched Key Citations From This Paper\n"
                + "\n".join(cit_lines)
            )

        if self.limitation_quotes:
            quote_lines = [f"- {q}" for q in self.limitation_quotes]
            blocks.append(
                "### Verbatim Author-Stated Limitations & Future-Work Excerpts\n"
                + "\n".join(quote_lines)
            )

        if not blocks:
            return "No external literature or prerequisite definitions were fetched; ground analysis directly in the paper content."
        return "\n\n".join(blocks)


class RelatedWorksGapsAgent:
    """
    Zero-LLM deterministic Literature, Web-Concept & Limitation Worker:
    Executes the PlannerAgent's targeted tool queries concurrently (OpenAlex/Semantic Scholar,
    Wikipedia/DuckDuckGo prerequisite definitions, citation enrichment, and limitation sentence mining)
    to produce a verified LiteratureEvidencePacket for Call #2.
    """

    def __init__(
        self,
        tool_registry: Optional[ToolRegistry] = None,
        research_provider: Optional[IResearchProvider] = None,
    ) -> None:
        self._registry = tool_registry or build_default_tool_registry(
            research_provider=research_provider
        )

    @property
    def tool_registry(self) -> ToolRegistry:
        return self._registry

    async def _run_tool(self, tool_name: str, **kwargs: Any) -> ToolResult:
        tool = self._registry.get(tool_name)
        if tool is None:
            return ToolResult(
                tool_name=tool_name,
                success=False,
                summary=f"Tool '{tool_name}' is not registered.",
                error="not_registered",
            )
        return await tool.execute(**kwargs)

    async def gather_literature_evidence(
        self,
        doc: ParsedDocument,
        plan: Optional[ExecutionPlan] = None,
    ) -> LiteratureEvidencePacket:
        """Run all deterministic literature, concept, citation, and limitation tools in parallel (0 LLM calls)."""
        academic_queries = list(plan.academic_search_queries) if plan and plan.academic_search_queries else [doc.title]
        web_queries = list(plan.web_concept_queries) if plan else []
        focus_titles = list(plan.focus_section_titles) if plan else []

        academic_res, web_res, section_res, citation_res = await asyncio.gather(
            self._run_tool("academic_literature_search", queries=academic_queries),
            self._run_tool("web_concept_search", queries=web_queries),
            self._run_tool(
                "section_evidence_retriever",
                doc=doc,
                focus_section_titles=focus_titles,
            ),
            self._run_tool(
                "citation_metadata_enricher",
                extracted_citations=doc.citations,
            ),
        )

        focus_sections = tuple(
            item for item in section_res.items if item.get("kind") == "focus_section"
        )
        limitation_quotes = tuple(
            str(item.get("excerpt", ""))
            for item in section_res.items
            if item.get("kind") == "limitation_quote" and item.get("excerpt")
        )

        return LiteratureEvidencePacket(
            external_papers=academic_res.items,
            web_concepts=web_res.items,
            enriched_citations=citation_res.items,
            focus_sections=focus_sections,
            limitation_quotes=limitation_quotes,
        )
