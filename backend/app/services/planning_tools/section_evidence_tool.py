import re
from typing import Any, Dict, List, Optional, Sequence

from app.agents.orchestrator.context_selector import IContextSelector, InMemorySectionContextSelector
from app.domain.value_objects import ParsedDocument
from app.services.planning_tools.base_tool import IPlanningTool, ToolResult


class SectionEvidenceTool(IPlanningTool):
    """Deterministically retrieves focus sections and mines explicit limitation/future-work excerpts."""

    _LIMITATION_HEADINGS = ("limitation", "discussion", "future work", "conclusion", "threat", "broader impact")
    _LIMITATION_CUE_RE = re.compile(
        r"\b(limitation|future work|we leave|remain[s]? open|shortcoming|drawback|"
        r"assumption|bottleneck|caveat|fails? to|does not address|not yet)\b",
        re.IGNORECASE,
    )
    _SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")

    def __init__(self, context_selector: Optional[IContextSelector] = None) -> None:
        self._selector = context_selector or InMemorySectionContextSelector()

    @property
    def name(self) -> str:
        return "section_evidence_retriever"

    @property
    def description(self) -> str:
        return (
            "Extracts high-signal paper sections requested by the plan plus author-stated "
            "limitations, discussion, and future-work sentences directly from the parsed paper."
        )

    @classmethod
    def _mine_limitation_sentences(cls, doc: ParsedDocument, max_sentences: int = 8) -> List[str]:
        candidates: List[str] = []
        for sec in doc.sections:
            heading_lower = (sec.title or "").lower()
            is_limitation_section = any(h in heading_lower for h in cls._LIMITATION_HEADINGS)
            if not is_limitation_section:
                continue
            for sentence in cls._SENTENCE_SPLIT_RE.split((sec.content or "").strip()):
                cleaned = sentence.strip()
                if len(cleaned) < 25:
                    continue
                if cls._LIMITATION_CUE_RE.search(cleaned):
                    candidates.append(f"[{sec.title}] {cleaned[:360]}")
                    if len(candidates) >= max_sentences:
                        return candidates

        # Secondary scan across remaining sections if no dedicated limitation sentences were found
        if not candidates:
            for sec in doc.sections:
                for sentence in cls._SENTENCE_SPLIT_RE.split((sec.content or "").strip()):
                    cleaned = sentence.strip()
                    if len(cleaned) >= 25 and cls._LIMITATION_CUE_RE.search(cleaned):
                        candidates.append(f"[{sec.title}] {cleaned[:360]}")
                        if len(candidates) >= max_sentences:
                            return candidates
        return candidates

    async def execute(
        self,
        doc: Optional[ParsedDocument] = None,
        focus_section_titles: Sequence[str] = (),
        **kwargs: Any,
    ) -> ToolResult:
        if doc is None:
            return ToolResult(
                tool_name=self.name,
                success=False,
                summary="ParsedDocument missing for section evidence retrieval.",
                error="doc is required",
            )

        focus_lower = [t.strip().lower() for t in focus_section_titles if t and t.strip()]
        selected_items: List[Dict[str, Any]] = []
        seen_titles: set[str] = set()

        for sec in doc.sections:
            title_lower = (sec.title or "").lower()
            if focus_lower and any(hint in title_lower or title_lower in hint for hint in focus_lower):
                if sec.title not in seen_titles:
                    seen_titles.add(sec.title)
                    selected_items.append(
                        {
                            "kind": "focus_section",
                            "title": sec.title,
                            "pages": [sec.start_page, sec.end_page],
                            "excerpt": (sec.content or "")[:2000],
                        }
                    )

        # Always include top related-work / discussion context via InMemorySectionContextSelector
        for excerpt in self._selector.select_context(doc, topic="related_works", top_k=3):
            selected_items.append({"kind": "related_work_excerpt", "excerpt": excerpt[:1600]})

        for sentence in self._mine_limitation_sentences(doc):
            selected_items.append({"kind": "limitation_quote", "excerpt": sentence})

        return ToolResult(
            tool_name=self.name,
            success=True,
            summary=f"Extracted {len(selected_items)} grounded section and limitation evidence item(s).",
            items=tuple(selected_items),
        )
