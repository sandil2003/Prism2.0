from typing import List, Dict, Any
from app.services.document_parser.pdf_parser import ParsedDocument, ParsedSection

class Chunk:
    def __init__(self, chunk_index: int, section_title: str, content: str, metadata: Dict[str, Any]):
        self.chunk_index = chunk_index
        self.section_title = section_title
        self.content = content
        self.token_count = len(content.split())
        self.metadata = metadata


class SmartChunker:
    """Structure-aware PDF chunker that preserves section boundaries, hierarchy, and equations."""

    @staticmethod
    def chunk_document(doc: ParsedDocument, target_chunk_words: int = 400) -> List[Chunk]:
        chunks: List[Chunk] = []
        chunk_idx = 0

        for sec in doc.sections:
            section_chunks = SmartChunker._chunk_section(sec, chunk_idx, target_chunk_words)
            chunks.extend(section_chunks)
            chunk_idx += len(section_chunks)

        if not chunks:
            # Fallback for plain unsectioned text
            chunks.append(Chunk(
                chunk_index=0,
                section_title="Main Body",
                content=doc.raw_text[:2000],
                metadata={"section_level": 1, "page": 1}
            ))

        return chunks

    @staticmethod
    def _chunk_section(section: ParsedSection, start_index: int, target_words: int) -> List[Chunk]:
        section_chunks = []
        paragraphs = [p.strip() for p in section.content.split("\n\n") if p.strip()]
        
        current_chunk_paragraphs = []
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

        # Recursively chunk subsections if present
        for subsec in section.subsections:
            subsec_chunks = SmartChunker._chunk_section(subsec, idx + len(section_chunks), target_words)
            section_chunks.extend(subsec_chunks)

        return section_chunks
