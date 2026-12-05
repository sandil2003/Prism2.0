from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional

from app.domain.value_objects import Chunk, ParsedDocument, ParsedSection

# Re-export Chunk for backward compatibility
__all__ = ["IDocumentChunker", "SectionAwareSmartChunker", "SmartChunker", "Chunk"]


class IDocumentChunker(ABC):
    """Abstract interface for document chunking strategies."""

    @abstractmethod
    def chunk_document(self, doc: ParsedDocument, target_chunk_words: int = 400) -> List[Chunk]:
        """Split a structured document into a list of semantic chunks."""
        pass


class SectionAwareSmartChunker(IDocumentChunker):
    """
    Structure-aware document chunker adhering to IDocumentChunker.
    Preserves document section boundaries, hierarchical depth, and equations.
    """

    def __init__(self, default_target_words: int = 400):
        self._default_target_words = default_target_words

    def chunk_document(self, doc: ParsedDocument, target_chunk_words: Optional[int] = None) -> List[Chunk]:
        target_words = target_chunk_words if target_chunk_words is not None else self._default_target_words
        chunks: List[Chunk] = []
        chunk_idx = 0

        for sec in doc.sections:
            section_chunks = self._chunk_section(sec, chunk_idx, target_words)
            chunks.extend(section_chunks)
            chunk_idx += len(section_chunks)

        if not chunks:
            # Fallback for plain unsectioned text
            fallback_text = doc.raw_text[:2000] if doc.raw_text else "Empty Document"
            chunks.append(Chunk(
                chunk_index=0,
                section_title="Main Body",
                content=fallback_text,
                metadata={"section_level": 1, "page": 1}
            ))

        return chunks

    def _chunk_section(self, section: ParsedSection, start_index: int, target_words: int) -> List[Chunk]:
        section_chunks: List[Chunk] = []
        paragraphs = [p.strip() for p in section.content.split("\n\n") if p.strip()]

        current_chunk_paragraphs: List[str] = []
        current_word_count = 0
        idx = start_index

        for p in paragraphs:
            p_words = len(p.split())
            if current_word_count + p_words > target_words and current_chunk_paragraphs:
                content = "\n\n".join(current_chunk_paragraphs)
                section_chunks.append(Chunk(
                    chunk_index=idx,
                    section_title=section.title,
                    content=f"--- Section: {section.title} ---\n" + content,
                    metadata={"section_number": section.section_number, "level": section.level}
                ))
                idx += 1
                current_chunk_paragraphs = [p]
                current_word_count = p_words
            else:
                current_chunk_paragraphs.append(p)
                current_word_count += p_words

        if current_chunk_paragraphs:
            content = "\n\n".join(current_chunk_paragraphs)
            section_chunks.append(Chunk(
                chunk_index=idx,
                section_title=section.title,
                content=f"--- Section: {section.title} ---\n" + content,
                metadata={"section_number": section.section_number, "level": section.level}
            ))
            idx += 1

        # Recursively chunk subsections if present
        for subsec in section.subsections:
            subsec_chunks = self._chunk_section(subsec, idx, target_words)
            section_chunks.extend(subsec_chunks)
            idx += len(subsec_chunks)

        return section_chunks


class SmartChunker:
    """Backward-compatible facade delegating to SectionAwareSmartChunker."""

    _instance: IDocumentChunker = SectionAwareSmartChunker()

    @classmethod
    def chunk_document(cls, doc: ParsedDocument, target_chunk_words: int = 400) -> List[Chunk]:
        return cls._instance.chunk_document(doc, target_chunk_words)
