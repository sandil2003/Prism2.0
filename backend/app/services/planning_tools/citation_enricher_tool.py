import asyncio
from typing import Any, Dict, List, Optional, Sequence

from app.core.config import settings
from app.providers.research.research_provider import IResearchProvider, ResearchProvider
from app.services.planning_tools.base_tool import IPlanningTool, ToolResult


class CitationMetadataEnricherTool(IPlanningTool):
    """Enriches top extracted paper citations with verified abstracts and citation counts via OpenAlex."""

    def __init__(
        self,
        research_provider: Optional[IResearchProvider] = None,
        max_citations: int = 5,
        enabled: Optional[bool] = None,
    ) -> None:
        self._provider = research_provider or ResearchProvider()
        self._max_citations = max_citations
        self._enabled = settings.PLANNER_EXTERNAL_SEARCH_ENABLED if enabled is None else enabled

    @property
    def name(self) -> str:
        return "citation_metadata_enricher"

    @property
    def description(self) -> str:
        return (
            "Enriches the paper's key extracted references with real citation counts, publication years, "
            "and abstracts from OpenAlex."
        )

    async def _enrich_single(self, citation: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        title = (citation.get("title") or "").strip()
        if len(title) < 8:
            return None
        matches = await self._provider.search_openalex(title, limit=1)
        if not matches:
            return None
        match = matches[0]
        return {
            "citation_key": citation.get("citation_key") or "",
            "title": match.get("title") or title,
            "authors": match.get("authors") or citation.get("authors") or [],
            "year": match.get("year") or citation.get("year"),
            "venue": match.get("venue") or citation.get("venue") or "",
            "citation_count": match.get("citation_count", 0),
            "abstract": match.get("abstract") or "",
        }

    async def execute(
        self,
        extracted_citations: Sequence[Dict[str, Any]] = (),
        **kwargs: Any,
    ) -> ToolResult:
        if not self._enabled:
            return ToolResult(
                tool_name=self.name,
                success=True,
                summary="External citation enrichment disabled via configuration.",
                items=(),
            )

        candidates = [
            c for c in extracted_citations if (c.get("title") or "").strip()
        ][: self._max_citations]

        if not candidates:
            return ToolResult(
                tool_name=self.name,
                success=True,
                summary="No extracted citations available to enrich.",
                items=(),
            )

        raw = await asyncio.gather(
            *(self._enrich_single(c) for c in candidates),
            return_exceptions=True,
        )
        enriched: List[Dict[str, Any]] = [item for item in raw if isinstance(item, dict)]

        return ToolResult(
            tool_name=self.name,
            success=True,
            summary=f"Enriched {len(enriched)} key paper citation(s) with external metadata.",
            items=tuple(enriched),
        )
