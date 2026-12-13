import asyncio
from typing import Any, Dict, List, Optional, Sequence

from app.core.config import settings
from app.providers.research.research_provider import IResearchProvider, ResearchProvider
from app.services.planning_tools.base_tool import IPlanningTool, ToolResult


class AcademicLiteratureSearchTool(IPlanningTool):
    """Queries OpenAlex and Semantic Scholar concurrently to ground related works and follow-up papers."""

    def __init__(
        self,
        research_provider: Optional[IResearchProvider] = None,
        max_queries: Optional[int] = None,
        per_query_limit: int = 3,
        enabled: Optional[bool] = None,
    ) -> None:
        self._provider = research_provider or ResearchProvider()
        self._max_queries = max_queries or settings.PLANNER_MAX_SEARCH_QUERIES
        self._per_query_limit = per_query_limit
        self._enabled = settings.PLANNER_EXTERNAL_SEARCH_ENABLED if enabled is None else enabled

    @property
    def name(self) -> str:
        return "academic_literature_search"

    @property
    def description(self) -> str:
        return (
            "Searches OpenAlex and Semantic Scholar for related papers, competing baselines, "
            "and follow-up studies using targeted academic queries."
        )

    @staticmethod
    def _deduplicate(papers: List[Dict[str, Any]], max_items: int = 8) -> List[Dict[str, Any]]:
        seen: set[str] = set()
        unique: List[Dict[str, Any]] = []
        for item in papers:
            title = (item.get("title") or "").strip()
            if not title:
                continue
            key = (item.get("doi") or title).strip().lower()
            if key in seen:
                continue
            seen.add(key)
            unique.append(item)
            if len(unique) >= max_items:
                break
        return unique

    async def execute(self, queries: Sequence[str] = (), **kwargs: Any) -> ToolResult:
        if not self._enabled:
            return ToolResult(
                tool_name=self.name,
                success=True,
                summary="External academic search disabled via configuration.",
                items=(),
            )

        clean_queries = [q.strip() for q in queries if q and q.strip()][: self._max_queries]
        if not clean_queries:
            return ToolResult(
                tool_name=self.name,
                success=True,
                summary="No academic search queries requested.",
                items=(),
            )

        tasks = []
        for query in clean_queries:
            tasks.append(self._provider.search_openalex(query, limit=self._per_query_limit))
            tasks.append(self._provider.search_semantic_scholar(query, limit=self._per_query_limit))

        raw_batches = await asyncio.gather(*tasks, return_exceptions=True)
        merged: List[Dict[str, Any]] = []
        for batch in raw_batches:
            if isinstance(batch, list):
                merged.extend(batch)

        deduped = self._deduplicate(merged)
        return ToolResult(
            tool_name=self.name,
            success=True,
            summary=f"Retrieved {len(deduped)} external academic references across {len(clean_queries)} query(ies).",
            items=tuple(deduped),
        )
