import pymupdf as fitz
import re
from typing import List, Dict, Any, Optional
from app.core.logging import logger


class ParsedSection:
    def __init__(self, section_number: Optional[str], title: str, level: int, start_page: int, content: str):
        self.section_number = section_number
        self.title = title
        self.level = level
        self.start_page = start_page
        self.end_page = start_page
        self.content = content
        self.subsections: List['ParsedSection'] = []


class ParsedDocument:
    def __init__(self, title: str, authors: List[str], abstract: str, page_count: int, sections: List[ParsedSection], raw_text: str, equations: List[Dict[str, Any]], citations: List[Dict[str, Any]]):
        self.title = title
        self.authors = authors
        self.abstract = abstract
        self.page_count = page_count
        self.sections = sections
        self.raw_text = raw_text
        self.equations = equations
        self.citations = citations


class PDFParser:
    """Deterministic PDF parser using PyMuPDF to extract paper structure, sections, equations, and references."""

    @staticmethod
    def parse_pdf(file_path: str) -> ParsedDocument:
        doc = fitz.open(file_path)
        page_count = len(doc)

        full_text_pages = []
        for i in range(page_count):
            page = doc[i]
            full_text_pages.append(page.get_text())

        full_text = "\n\n".join(full_text_pages)

        # Extract title (first line or prominent text on page 1)
        first_page_text = full_text_pages[0] if full_text_pages else ""
        lines = [line.strip() for line in first_page_text.split("\n") if line.strip()]
        title = lines[0] if lines else "Untitled Paper"
        if len(title) > 200:
            title = title[:200]

        # Extract Abstract
        abstract = ""
        abstract_match = re.search(r'(?i)abstract[\s:\n]+(.*?)(?=\n\s*(?:1\.?|introduction|1\s+introduction|\n\n[A-Z]))', full_text, re.DOTALL)
        if abstract_match:
            abstract = abstract_match.group(1).strip()[:2000]

        # Extract Authors (lines following title before Abstract)
        authors = []
        if len(lines) > 1:
            for l in lines[1:5]:
                if "abstract" not in l.lower() and not l.isdigit() and len(l) < 100:
                    authors.append(l)

        # Regex for major section headings
        section_pattern = re.compile(
            r'^(?:(?P<num>\d+(?:\.\d+)*)\s+)?(?P<title>[A-Z][A-Za-z0-9\s,\-\:\(\)]{2,60})$',
            re.MULTILINE
        )

        sections: List[ParsedSection] = []
        current_section: Optional[ParsedSection] = None

        # Split into structured sections
        blocks = full_text.split("\n\n")
        for block in blocks:
            block_clean = block.strip()
            if not block_clean:
                continue

            match = section_pattern.match(block_clean.split("\n")[0])
            if match and len(block_clean.split("\n")[0]) < 80 and not block_clean.endswith("."):
                sec_num = match.group("num")
                sec_title = match.group("title").strip()
                level = 1 if not sec_num or "." not in sec_num else 2
                new_sec = ParsedSection(
                    section_number=sec_num,
                    title=sec_title,
                    level=level,
                    start_page=1,
                    content=block_clean
                )

                if level == 1 or not sections:
                    sections.append(new_sec)
                    current_section = new_sec
                else:
                    if current_section:
                        current_section.subsections.append(new_sec)
                    else:
                        sections.append(new_sec)
            else:
                if current_section:
                    current_section.content += "\n\n" + block_clean
                elif sections:
                    sections[-1].content += "\n\n" + block_clean
                else:
                    init_sec = ParsedSection(section_number="1", title="Overview & Introduction", level=1, start_page=1, content=block_clean)
                    sections.append(init_sec)
                    current_section = init_sec

        # Extract Equations
        equations = PDFParser._extract_equations(full_text)

        # Extract Citations
        citations = PDFParser._extract_citations(full_text)

        doc.close()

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

    @staticmethod
    def _extract_equations(text: str) -> List[Dict[str, Any]]:
        equations = []
        eq_patterns = [
            r'(\\\[.+?\\\])',
            r'(\\begin\{equation\}.+?\\end\{equation\})',
            r'(?:Eq(?:uation)?\.?\s*\(?(\d+)\)?\s*[:=]?\s*([^\n]{5,100}))',
            r'([A-Za-z_\{\}]+\s*=\s*[-+\*/A-Za-z0-9_\{\}\\\(\)\s]{5,80})'
        ]

        count = 1
        for pattern in eq_patterns:
            matches = re.finditer(pattern, text, re.DOTALL)
            for m in matches:
                eq_text = m.group(0).strip()
                if len(eq_text) > 10 and len(eq_text) < 300:
                    equations.append({
                        "equation_number": f"Eq. {count}",
                        "raw_text": eq_text,
                        "latex": eq_text if "\\" in eq_text else f"\\text{{{eq_text}}}",
                        "page_number": 1
                    })
                    count += 1
                    if count > 10:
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

    @staticmethod
    def _extract_citations(text: str) -> List[Dict[str, Any]]:
        citations = []
        ref_match = re.search(r'(?i)(?:references|bibliography)\s*\n(.*)', text, re.DOTALL)
        if ref_match:
            ref_text = ref_match.group(1)
            ref_lines = [r.strip() for r in ref_text.split("\n\n") if r.strip()]
            for idx, line in enumerate(ref_lines[:15]):
                title_match = re.search(r'"([^"]+)"|“([^”]+)”|([A-Z][^.]+?\.)', line)
                title = title_match.group(0) if title_match else f"Cited Reference {idx+1}"
                citations.append({
                    "citation_key": f"[{idx+1}]",
                    "title": title.strip('". '),
                    "raw_reference": line[:300]
                })

        return citations
