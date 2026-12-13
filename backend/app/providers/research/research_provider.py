from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings
from app.core.logging import logger


class IResearchProvider(ABC):
    """Contract for external academic literature search providers (zero LLM calls)."""

    @abstractmethod
    async def search_semantic_scholar(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        pass

    @abstractmethod
    async def search_openalex(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        pass


class ResearchProvider(IResearchProvider):
    """Academic literature provider querying Semantic Scholar and OpenAlex with in-memory caching."""

    _SEMANTIC_SCHOLAR_URL = "https://api.semanticscholar.org/graph/v1/paper/search"
    _OPENALEX_URL = "https://api.openalex.org/works"

    def __init__(
        self,
        api_key: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
    ) -> None:
        self._api_key = api_key if api_key is not None else settings.SEMANTIC_SCHOLAR_API_KEY
        self._timeout = timeout_seconds or settings.PLANNER_TOOL_TIMEOUT_SECONDS
        self._s2_cache: Dict[str, List[Dict[str, Any]]] = {}
        self._openalex_cache: Dict[str, List[Dict[str, Any]]] = {}

    @staticmethod
    def _decode_openalex_abstract(inverted_index: Optional[Dict[str, List[int]]]) -> str:
        """Reconstruct a concise abstract string from OpenAlex's inverted index format."""
        if not inverted_index or not isinstance(inverted_index, dict):
            return ""
        positions: List[tuple[int, str]] = []
        for word, indices in inverted_index.items():
            for idx in indices or []:
                positions.append((idx, word))
        if not positions:
            return ""
        positions.sort(key=lambda item: item[0])
        return " ".join(word for _, word in positions)[:500]

    async def search_semantic_scholar(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search papers on Semantic Scholar Graph API. Returns [] cleanly on failure."""
        clean_query = (query or "").strip()
        if not clean_query:
            return []

        cache_key = f"{clean_query.lower()}::{limit}"
        if cache_key in self._s2_cache:
            return list(self._s2_cache[cache_key])

        headers: Dict[str, str] = {}
        if self._api_key:
            headers["x-api-key"] = self._api_key

        params = {
            "query": clean_query,
            "limit": limit,
            "fields": "title,authors,year,abstract,venue,citationCount,url,externalIds",
        }

        results: List[Dict[str, Any]] = []
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.get(self._SEMANTIC_SCHOLAR_URL, params=params, headers=headers)
                if response.status_code == 200:
                    for item in response.json().get("data", []):
                        title = (item.get("title") or "").strip()
                        if not title:
                            continue
                        authors = [
                            a.get("name", "").strip()
                            for a in (item.get("authors") or [])
                            if a.get("name")
                        ]
                        results.append(
                            {
                                "title": title,
                                "authors": authors[:5],
                                "year": item.get("year"),
                                "abstract": (item.get("abstract") or "")[:500],
                                "venue": item.get("venue") or "",
                                "citation_count": int(item.get("citationCount") or 0),
                                "url": item.get("url") or "",
                                "doi": (item.get("externalIds") or {}).get("DOI", ""),
                                "source": "semantic_scholar",
                            }
                        )
        except Exception as exc:
            logger.warning(f"Semantic Scholar search failed for '{clean_query[:60]}': {exc}")

        self._s2_cache[cache_key] = results
        return list(results)

    async def search_openalex(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Search papers on OpenAlex Works API (keyless, generous rate limits). Returns [] on failure."""
        clean_query = (query or "").strip()
        if not clean_query:
            return []

        cache_key = f"{clean_query.lower()}::{limit}"
        if cache_key in self._openalex_cache:
            return list(self._openalex_cache[cache_key])

        params = {
            "search": clean_query,
            "per-page": limit,
            "select": "title,authorships,publication_year,cited_by_count,doi,primary_location,abstract_inverted_index",
        }

        results: List[Dict[str, Any]] = []
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.get(self._OPENALEX_URL, params=params)
                if response.status_code == 200:
                    for item in response.json().get("results", []):
                        title = (item.get("title") or "").strip()
                        if not title:
                            continue
                        authors = [
                            (a.get("author") or {}).get("display_name", "").strip()
                            for a in (item.get("authorships") or [])
                            if (a.get("author") or {}).get("display_name")
                        ]
                        primary_loc = item.get("primary_location") or {}
                        venue = ((primary_loc.get("source") or {}).get("display_name") or "").strip()
                        raw_doi = (item.get("doi") or "").replace("https://doi.org/", "").strip()
                        results.append(
                            {
                                "title": title,
                                "authors": authors[:5],
                                "year": item.get("publication_year"),
                                "abstract": self._decode_openalex_abstract(item.get("abstract_inverted_index")),
                                "venue": venue,
                                "citation_count": int(item.get("cited_by_count") or 0),
                                "url": primary_loc.get("landing_page_url") or item.get("doi") or "",
                                "doi": raw_doi,
                                "source": "openalex",
                            }
                        )
        except Exception as exc:
            logger.warning(f"OpenAlex search failed for '{clean_query[:60]}': {exc}")

        self._openalex_cache[cache_key] = results
        return list(results)
