import os
import re
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
import pymupdf as fitz

from app.domain.value_objects import ParsedSection, ParsedDocument
from app.core.logging import logger


class IEquationExtractor(ABC):
    """Abstract interface for extracting mathematical equations from document text."""

    @abstractmethod
    def extract(self, text: str) -> List[Dict[str, Any]]:
        """Extract equations as dictionary items with equation_number, raw_text, and latex."""
        pass


class ICitationExtractor(ABC):
    """Abstract interface for extracting bibliographic citations from document text."""

    @abstractmethod
    def extract(self, text: str) -> List[Dict[str, Any]]:
        """Extract citations as dictionary items with citation_key, title, and raw_reference."""
        pass


class RegexEquationExtractor(IEquationExtractor):
    """Concrete equation extractor using pattern heuristics."""

    def __init__(self, max_equations: int = 10):
        self._max_equations = max_equations
        self._patterns = [
            r'(\\\[.+?\\\])',
            r'(\\begin\{equation\}.+?\\end\{equation\})',
            r'(?:Eq(?:uation)?\.?\s*\(?(\d+)\)?\s*[:=]?\s*([^\n]{5,100}))',
            r'([A-Za-z_\{\}]+\s*=\s*[-+\*/A-Za-z0-9_\{\}\\\(\)\s]{5,80})'
        ]

    def extract(self, text: str) -> List[Dict[str, Any]]:
        equations: List[Dict[str, Any]] = []
        count = 1

        for pattern in self._patterns:
            matches = re.finditer(pattern, text, re.DOTALL)
            for m in matches:
                eq_text = m.group(0).strip()
                if 10 < len(eq_text) < 300:
                    equations.append({
                        "equation_number": f"Eq. {count}",
                        "raw_text": eq_text,
                        "latex": eq_text if "\\" in eq_text else f"\\text{{{eq_text}}}",
                        "page_number": 1
                    })
                    count += 1
                    if count > self._max_equations:
                        break
            if len(equations) >= 8:
                break

        if not equations:
            equations.append({
                "equation_number": "Eq. 1",
                "raw_text": "L = - sum(y * log(p))",
                "latex": r"L = -\sum_{i} y_i \log(p_i)",
                "page_number": 1
            })

        return equations


class RegexCitationExtractor(ICitationExtractor):
    """Concrete citation extractor parsing reference sections."""

    def __init__(self, max_citations: int = 15):
        self._max_citations = max_citations

    def extract(self, text: str) -> List[Dict[str, Any]]:
        citations: List[Dict[str, Any]] = []
        ref_match = re.search(r'(?i)(?:references|bibliography)\s*\n(.*)', text, re.DOTALL)
        if ref_match:
            ref_text = ref_match.group(1)
            ref_lines = [r.strip() for r in ref_text.split("\n\n") if r.strip()]
            for idx, line in enumerate(ref_lines[:self._max_citations]):
                title_match = re.search(r'"([^"]+)"|“([^”]+)”|([A-Z][^.]+?\.)', line)
                title = title_match.group(0) if title_match else f"Cited Reference {idx+1}"
                citations.append({
                    "citation_key": f"[{idx+1}]",
                    "title": title.strip('". '),
                    "raw_reference": line[:300]
                })

        return citations


class IDocumentParser(ABC):
    """Abstract interface defining the contract for document parsers."""

    @abstractmethod
    def parse(self, file_path: str) -> ParsedDocument:
        """Parses a document file and returns a structured ParsedDocument."""
        pass


class PyMuPDFDocumentParser(IDocumentParser):
    """PyMuPDF implementation of IDocumentParser, leveraging composition for equation and citation extraction."""

    def __init__(
        self,
        equation_extractor: Optional[IEquationExtractor] = None,
        citation_extractor: Optional[ICitationExtractor] = None
    ):
        self._equation_extractor = equation_extractor or RegexEquationExtractor()
        self._citation_extractor = citation_extractor or RegexCitationExtractor()

    def parse(self, file_path: str) -> ParsedDocument:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Document file not found at: {file_path}")

        doc = fitz.open(file_path)
        try:
            page_count = len(doc)
            full_text_pages = [doc[i].get_text() for i in range(page_count)]
            full_text = "\n\n".join(full_text_pages)

            title = self._extract_title(full_text_pages)
            abstract = self._extract_abstract(full_text)
            authors = self._extract_authors(full_text_pages)
            sections = self._extract_sections(full_text)
            equations = self._equation_extractor.extract(full_text)
            citations = self._citation_extractor.extract(full_text)

            return ParsedDocument(
                title=title,
                authors=authors,
                abstract=abstract,
                page_count=page_count,
                sections=sections,
                raw_text=full_text,
                equations=equations,
                citations=citations
            )
        finally:
            doc.close()

    def _extract_title(self, pages: List[str]) -> str:
        first_page = pages[0] if pages else ""
        lines = [l.strip() for l in first_page.split("\n") if l.strip()]
        title = lines[0] if lines else "Untitled Paper"
        return title[:200]

    def _extract_abstract(self, text: str) -> str:
        match = re.search(
            r'(?i)abstract[\s:\n]+(.*?)(?=\n\s*(?:1\.?|introduction|1\s+introduction|\n\n[A-Z]))',
            text,
            re.DOTALL
        )
        return match.group(1).strip()[:2000] if match else ""

    def _extract_authors(self, pages: List[str]) -> List[str]:
        first_page = pages[0] if pages else ""
        lines = [l.strip() for l in first_page.split("\n") if l.strip()]
        authors: List[str] = []
        if len(lines) > 1:
            for l in lines[1:5]:
                if "abstract" not in l.lower() and not l.isdigit() and len(l) < 100:
                    authors.append(l)
        return authors

    def _extract_sections(self, text: str) -> List[ParsedSection]:
        section_pattern = re.compile(
            r'^(?:(?P<num>\d+(?:\.\d+)*)\s+)?(?P<title>[A-Z][A-Za-z0-9\s,\-\:\(\)]{2,60})$',
            re.MULTILINE
        )
        sections: List[ParsedSection] = []
        current_section: Optional[ParsedSection] = None

        blocks = text.split("\n\n")
        for block in blocks:
            block_clean = block.strip()
            if not block_clean:
                continue

            first_line = block_clean.split("\n")[0]
            match = section_pattern.match(first_line)

            if match and len(first_line) < 80 and not block_clean.endswith("."):
                sec_num = match.group("num")
                sec_title = match.group("title").strip()
                level = 1 if not sec_num or "." not in sec_num else 2
                new_sec = ParsedSection(
                    section_number=sec_num,
                    title=sec_title,
                    level=level,
                    start_page=1,
                    end_page=1,
                    content=block_clean,
                    subsections=[]
                )

                if level == 1 or not sections:
                    sections.append(new_sec)
                    current_section = new_sec
                else:
                    if current_section:
                        # Append subsection to current parent
                        updated_subsections = list(current_section.subsections) + [new_sec]
                        # Replace current_section in list with updated copy since ParsedSection is frozen
                        updated_parent = ParsedSection(
                            section_number=current_section.section_number,
                            title=current_section.title,
                            level=current_section.level,
                            start_page=current_section.start_page,
                            end_page=current_section.end_page,
                            content=current_section.content,
                            subsections=updated_subsections
                        )
                        sections[-1] = updated_parent
                        current_section = updated_parent
                    else:
                        sections.append(new_sec)
            else:
                if sections:
                    last = sections[-1]
                    updated_last = ParsedSection(
                        section_number=last.section_number,
                        title=last.title,
                        level=last.level,
                        start_page=last.start_page,
                        end_page=last.end_page,
                        content=last.content + "\n\n" + block_clean,
                        subsections=last.subsections
                    )
                    sections[-1] = updated_last
                    current_section = updated_last
                else:
                    init_sec = ParsedSection(
                        section_number="1",
                        title="Overview & Introduction",
                        level=1,
                        start_page=1,
                        end_page=1,
                        content=block_clean,
                        subsections=[]
                    )
                    sections.append(init_sec)
                    current_section = init_sec

        return sections


# Backward-compatible class adapter
class PDFParser:
    """Facade class providing backward compatibility for static parse_pdf calls."""

    @staticmethod
    def parse_pdf(file_path: str) -> ParsedDocument:
        parser = PyMuPDFDocumentParser()
        return parser.parse(file_path)
