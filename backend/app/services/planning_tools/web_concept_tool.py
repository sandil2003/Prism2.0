import asyncio
from typing import Any, Dict, List, Optional, Sequence
from urllib.parse import quote

import httpx

from app.core.config import settings
from app.core.logging import logger
from app.services.planning_tools.base_tool import IPlanningTool, ToolResult


class WebConceptSearchTool(IPlanningTool):
    """Fetches concise, verified background definitions for profile-calibrated prerequisite concepts."""

    _WIKIPEDIA_SUMMARY_URL = "https://en.wikipedia.org/api/rest_v1/page/summary/{term}"
    _DDG_API_URL = "https://api.duckduckgo.com/"

    def __init__(
        self,
        enabled: Optional[bool] = None,
        timeout_seconds: Optional[float] = None,
        max_queries: Optional[int] = None,
    ) -> None:
        self._enabled = settings.PLANNER_WEB_SEARCH_ENABLED if enabled is None else enabled
        self._timeout = timeout_seconds or settings.PLANNER_TOOL_TIMEOUT_SECONDS
        self._max_queries = max_queries or settings.PLANNER_MAX_SEARCH_QUERIES

    @property
    def name(self) -> str:
        return "web_concept_search"

    @property
    def description(self) -> str:
        return (
            "Looks up verified plain-language definitions and background context for technical terms "
            "or prerequisite concepts tailored to the reader's academic level."
        )

    async def _lookup_concept(self, client: httpx.AsyncClient, term: str) -> Optional[Dict[str, Any]]:
        """Query Wikipedia REST Summary first, falling back to DuckDuckGo Instant Answer."""
        slug = quote(term.replace(" ", "_"), safe="")
        try:
            resp = await client.get(
                self._WIKIPEDIA_SUMMARY_URL.format(term=slug),
                headers={"User-Agent": "PrismResearchStudio/2.0"},
            )
            if resp.status_code == 200:
                payload = resp.json()
                extract = (payload.get("extract") or "").strip()
                if extract and payload.get("type") != "disambiguation":
                    return {
                        "concept": term,
                        "title": payload.get("title") or term,
                        "summary": extract[:450],
                        "url": ((payload.get("content_urls") or {}).get("desktop") or {}).get("page", ""),
                        "source": "wikipedia",
                    }
        except Exception as exc:
            logger.debug(f"Wikipedia lookup failed for '{term}': {exc}")

        try:
            resp = await client.get(
                self._DDG_API_URL,
                params={"q": term, "format": "json", "no_html": "1", "skip_disambig": "1"},
            )
            if resp.status_code == 200:
                payload = resp.json()
                abstract = (payload.get("AbstractText") or "").strip()
                if abstract:
                    return {
                        "concept": term,
                        "title": payload.get("Heading") or term,
                        "summary": abstract[:450],
                        "url": payload.get("AbstractURL") or "",
                        "source": "duckduckgo",
                    }
        except Exception as exc:
            logger.debug(f"DuckDuckGo lookup failed for '{term}': {exc}")

        return None

    async def execute(self, queries: Sequence[str] = (), **kwargs: Any) -> ToolResult:
        if not self._enabled:
            return ToolResult(
                tool_name=self.name,
                success=True,
                summary="Web concept search disabled via configuration.",
                items=(),
            )

        clean_queries = [q.strip() for q in queries if q and q.strip()][: self._max_queries]
        if not clean_queries:
            return ToolResult(
                tool_name=self.name,
                success=True,
                summary="No web concept queries requested.",
                items=(),
            )

        results: List[Dict[str, Any]] = []
        try:
            async with httpx.AsyncClient(timeout=self._timeout, follow_redirects=True) as client:
                responses = await asyncio.gather(
                    *(self._lookup_concept(client, term) for term in clean_queries),
                    return_exceptions=True,
                )
                for item in responses:
                    if isinstance(item, dict):
                        results.append(item)
        except Exception as exc:
            logger.warning(f"WebConceptSearchTool failed: {exc}")
            return ToolResult(
                tool_name=self.name,
                success=False,
                summary="Web concept lookup encountered an error.",
                items=(),
                error=str(exc),
            )

        return ToolResult(
            tool_name=self.name,
            success=True,
            summary=f"Retrieved {len(results)} background concept definition(s).",
            items=tuple(results),
        )
