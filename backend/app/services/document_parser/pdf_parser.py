import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

from app.domain.value_objects import ParsedDocument, ParsedSection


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
    """Concrete equation extractor operating on Docling Markdown text."""

    def __init__(self, max_equations: int = 10) -> None:
        self._max_equations = max_equations
        self._patterns = [
            r"(\$\$.+?\$\$)",
            r"(\\\[.+?\\\])",
            r"(\\begin\{equation\}.+?\\end\{equation\})",
            r"(?:Eq(?:uation)?\.?\s*\(?(\d+)\)?\s*[:=]?\s*([^\n]{5,100}))",
            r"([A-Za-z_\{\}]+\s*=\s*[-+\*/A-Za-z0-9_\{\}\\\(\)\s]{5,80})",
        ]

    def extract(self, text: str) -> List[Dict[str, Any]]:
        equations: List[Dict[str, Any]] = []
        seen: set[str] = set()
        count = 1

        for pattern in self._patterns:
            matches = re.finditer(pattern, text, re.DOTALL)
            for m in matches:
                eq_text = m.group(0).strip()
                if not (6 < len(eq_text) < 300) or eq_text in seen:
                    continue
                seen.add(eq_text)
                cleaned = eq_text.strip("$").strip()
                equations.append({
                    "equation_number": f"Eq. {count}",
                    "raw_text": eq_text,
                    "latex": cleaned if ("\\" in cleaned or eq_text.startswith("$")) else f"\\text{{{cleaned}}}",
                    "page_number": 1,
                })
                count += 1
                if count > self._max_equations:
                    break
            if len(equations) >= 8:
                break

        return equations


class RegexCitationExtractor(ICitationExtractor):
    """Concrete citation extractor parsing reference sections from Docling Markdown."""

    def __init__(self, max_citations: int = 15) -> None:
        self._max_citations = max_citations

    def extract(self, text: str) -> List[Dict[str, Any]]:
        citations: List[Dict[str, Any]] = []
        ref_match = re.search(r"(?i)(?:^|\n)#*\s*(?:references|bibliography)\s*\n(.*)", text, re.DOTALL)
        if ref_match:
            ref_text = ref_match.group(1)
            ref_lines = [r.strip() for r in re.split(r"\n{2,}|\n(?=\[\d+\]|\d+\.\s)", ref_text) if r.strip()]
            for idx, line in enumerate(ref_lines[: self._max_citations]):
                title_match = re.search(r'"([^"]+)"|“([^”]+)”|([A-Z][^.]+?\.)', line)
                title = title_match.group(0) if title_match else f"Cited Reference {idx + 1}"
                citations.append({
                    "citation_key": f"[{idx + 1}]",
                    "title": title.strip('". '),
                    "raw_reference": line[:300],
                })
        return citations


class MarkdownStructureExtractor:
    """Extracts title, authors, abstract, and hierarchical sections directly from Docling Markdown."""

    _HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$")
    _NUM_PREFIX_RE = re.compile(r"^(?P<num>\d+(?:\.\d+)*)\.?[\s\-:]+(?P<title>.+)$")

    def extract_all(self, markdown: str) -> Tuple[str, List[str], str, List[ParsedSection]]:
        lines = markdown.splitlines()
        title = self._extract_title(lines)
        authors = self._extract_authors(lines, title)
        abstract = self._extract_abstract(markdown)
        sections = self._extract_sections(lines, title)
        return title, authors, abstract, sections

    def _extract_title(self, lines: List[str]) -> str:
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            m = self._HEADING_RE.match(stripped)
            if m and len(m.group(1)) <= 2:
                return m.group(2).strip()[:200]
            return stripped.lstrip("# ").strip()[:200]
        return "Untitled Paper"

    def _extract_authors(self, lines: List[str], title: str) -> List[str]:
        authors: List[str] = []
        seen_title = False
        for line in lines[:25]:
            stripped = line.strip()
            if not stripped:
                continue
            if not seen_title:
                if title[:30].lower() in stripped.lower():
                    seen_title = True
                continue
            if stripped.startswith("#") or "abstract" in stripped.lower():
                break
            if len(stripped) < 120 and not stripped.startswith("|") and not stripped.startswith("!"):
                parts = [p.strip() for p in re.split(r",|;|\band\b", stripped) if p.strip()]
                for part in parts:
                    if 2 <= len(part) <= 60 and not part.isdigit():
                        authors.append(part)
            if len(authors) >= 12:
                break
        return authors[:12]

    def _extract_abstract(self, markdown: str) -> str:
        match = re.search(
            r"(?is)(?:^|\n)#*\s*abstract\b[:\s]*\n+(.*?)(?=\n#{1,3}\s|\n\s*1\.?\s+introduction\b|\Z)",
            markdown,
        )
        if match:
            return match.group(1).strip()[:2000]
        return ""

    def _extract_sections(self, lines: List[str], title: str) -> List[ParsedSection]:
        raw_sections: List[Dict[str, Any]] = []
        current: Optional[Dict[str, Any]] = None

        for line in lines:
            m = self._HEADING_RE.match(line.strip())
            if m:
                hashes, heading_text = m.group(1), m.group(2).strip()
                if not raw_sections and heading_text[:40].lower() == title[:40].lower():
                    continue
                level = 1 if len(hashes) <= 2 else 2
                num_match = self._NUM_PREFIX_RE.match(heading_text)
                sec_num = num_match.group("num") if num_match else None
                sec_title = num_match.group("title").strip() if num_match else heading_text
                if sec_num and "." in sec_num:
                    level = 2
                current = {
                    "section_number": sec_num,
                    "title": sec_title[:160],
                    "level": level,
                    "lines": [],
                }
                raw_sections.append(current)
            else:
                if current is None:
                    if not line.strip():
                        continue
                    current = {
                        "section_number": "1",
                        "title": "Overview & Introduction",
                        "level": 1,
                        "lines": [],
                    }
                    raw_sections.append(current)
                current["lines"].append(line)

        sections: List[ParsedSection] = []
        for idx, item in enumerate(raw_sections, start=1):
            content = "\n".join(item["lines"]).strip()
            if not content:
                content = item["title"]
            sec_obj = ParsedSection(
                section_number=item["section_number"] or str(idx),
                title=item["title"],
                start_page=1,
                end_page=1,
                content=content,
                level=item["level"],
                subsections=[],
            )
            if sec_obj.level == 2 and sections:
                parent = sections[-1]
                sections[-1] = ParsedSection(
                    section_number=parent.section_number,
                    title=parent.title,
                    start_page=parent.start_page,
                    end_page=parent.end_page,
                    content=parent.content,
                    level=parent.level,
                    subsections=list(parent.subsections) + [sec_obj],
                )
            else:
                sections.append(sec_obj)

        return sections


class IDocumentParser(ABC):
    """Abstract interface defining the contract for document parsers."""

    @abstractmethod
    def parse(self, file_path: str) -> ParsedDocument:
        """Parses a document file and returns a structured ParsedDocument."""
        pass


class PDFParser:
    """Backward-compatible facade delegating PDF parsing to DoclingDocumentParser (PyMuPDF removed)."""

    @staticmethod
    def parse_pdf(file_path: str) -> ParsedDocument:
        from app.services.document_parser.docling_parser import DoclingDocumentParser

        return DoclingDocumentParser().parse(file_path)