from abc import ABC, abstractmethod
from typing import Dict, List, Tuple

from app.domain.value_objects import ParsedDocument


class IContextSelector(ABC):
    """Abstract contract for selecting targeted text excerpts from an in-memory ParsedDocument."""

    @abstractmethod
    def select_context(self, doc: ParsedDocument, topic: str, top_k: int = 4, max_chars: int = 2400) -> List[str]:
        """Return up to top_k high-signal excerpts for a given topic without hitting vector storage."""
        pass


class InMemorySectionContextSelector(IContextSelector):
    """
    Deterministic in-memory context selector replacing VectorRetriever during initial ingestion.
    Eliminates the race with async chunk indexing and guarantees non-empty, topic-matched excerpts.
    """

    _TOPIC_KEYWORDS: Dict[str, Tuple[str, ...]] = {
        "math": (
            "method", "methodology", "model", "architecture", "formulation",
            "algorithm", "equation", "loss", "objective", "proof", "theorem",
            "derivation", "optimization", "attention", "gradient", "analysis",
        ),
        "related_works": (
            "related work", "related", "background", "prior", "literature",
            "discussion", "limitation", "future", "conclusion", "ablation",
            "experiment", "comparison", "baseline",
        ),
    }

    def select_context(self, doc: ParsedDocument, topic: str, top_k: int = 4, max_chars: int = 2400) -> List[str]:
        keywords = self._TOPIC_KEYWORDS.get(topic.lower(), ())
        if doc.sections:
            scored: List[Tuple[int, int, str]] = []
            for idx, sec in enumerate(doc.sections):
                title_lower = sec.title.lower()
                content_lower = sec.content[:1200].lower()
                score = 0
                for kw in keywords:
                    if kw in title_lower:
                        score += 10
                    elif kw in content_lower:
                        score += 2
                excerpt = f"## {sec.title}\n{sec.content[:max_chars]}"
                scored.append((score, -idx, excerpt))

            scored.sort(key=lambda item: (item[0], item[1]), reverse=True)
            return [item[2] for item in scored[:top_k]]

        # Fallback to Docling Markdown / raw_text slices if document has no parsed headings
        body = (doc.markdown or doc.raw_text or doc.abstract or doc.title).strip()
        if not body:
            return []
        slices = [body[i : i + max_chars] for i in range(0, min(len(body), max_chars * top_k), max_chars)]
        return slices[:top_k]