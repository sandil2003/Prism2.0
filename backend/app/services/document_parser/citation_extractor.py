import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Sequence, Tuple

from app.core.config import settings
from app.domain.value_objects import ExtractedCitation


class ICitationExtractor(ABC):
    """Abstract interface for extracting bibliographic citations from document text."""

    @abstractmethod
    def extract(self, text: str) -> List[Dict[str, Any]]:
        """Extract citations as dictionary items compatible with ParsedDocument.citations."""
        pass


class ReferenceSectionLocator:
    """Locates the bibliography section, trims post-reference appendices, and cleans noise."""

    _HEADING_RE = re.compile(
        r"^(?:#{1,6}\s*|\*{2}\s*|__)?\s*"
        r"(?:(?:\d+(?:\.\d+)*|[IVXLCDM]+)\.?\s+)?"
        r"(references|bibliography|works\s+cited|literature\s+cited)"
        r"(?:\s*[:：])?\s*(?:\*{2}|__)?\s*$",
        re.IGNORECASE,
    )

    _TOC_DOTS_RE = re.compile(r"\.{3,}\s*\d+\s*$")

    _STOP_HEADING_RE = re.compile(
        r"^(?:#{1,6}\s+|\*{2}\s*|(?:[A-Z]|\d+(?:\.\d+)*)\.?\s+)"
        r"(?:appendix(?:\s+[a-z0-9]+)?|appendices|supplementary\s+material|supplemental\s+material|"
        r"neurips\s+paper\s+checklist|paper\s+checklist|broader\s+impact|ethics\s+statement|"
        r"reproducibility(?:\s+statement)?|acknowledg(?:e)?ments?|author\s+contributions?)"
        r"(?:\s*[:：.\-—].*)?(?:\*{2})?\s*$",
        re.IGNORECASE,
    )

    _PLAIN_STOP_RE = re.compile(
        r"^(?:appendix(?:\s+[A-Z0-9]+)?|appendices|supplementary\s+material|supplemental\s+material|"
        r"neurips\s+paper\s+checklist|paper\s+checklist|broader\s+impact|ethics\s+statement|"
        r"reproducibility(?:\s+statement)?)\s*$",
        re.IGNORECASE,
    )

    _PAGE_NUMBER_RE = re.compile(r"^\s*(?:[-–—]\s*)?\d{1,4}(?:\s*[-–—])?\s*$")
    _PAGE_OF_RE = re.compile(r"^\s*page\s+\d+(?:\s+of\s+\d+)?\s*$", re.IGNORECASE)
    _ARXIV_STAMP_RE = re.compile(
        r"^\s*arXiv:\d{4}\.\d{4,5}(?:v\d+)?\s*\[[^\]]+\].*$",
        re.IGNORECASE,
    )
    _HYPHEN_WRAP_RE = re.compile(r"([A-Za-z]{2,})-\n([a-z]{2,})")

    def locate(self, text: str) -> Tuple[str, str]:
        """Return (body_text, cleaned_references_text) for the document."""
        if not text or not text.strip():
            return "", ""

        lines = text.splitlines()
        heading_indices: List[int] = []
        for idx, line in enumerate(lines):
            stripped = line.strip()
            if not stripped or self._TOC_DOTS_RE.search(stripped):
                continue
            if self._HEADING_RE.match(stripped):
                heading_indices.append(idx)

        if not heading_indices:
            return text, ""

        # Prefer the last valid heading match so early TOC or prose mentions do not hijack extraction.
        ref_start = heading_indices[-1]
        body_text = "\n".join(lines[:ref_start]).strip()

        ref_end = len(lines)
        for idx in range(ref_start + 1, len(lines)):
            stripped = lines[idx].strip()
            if not stripped:
                continue
            if self._STOP_HEADING_RE.match(stripped) or self._PLAIN_STOP_RE.match(stripped):
                ref_end = idx
                break

        raw_ref_lines = lines[ref_start + 1 : ref_end]
        cleaned_lines: List[str] = []
        for line in raw_ref_lines:
            stripped = line.strip()
            if self._PAGE_NUMBER_RE.match(stripped) or self._PAGE_OF_RE.match(stripped):
                continue
            if self._ARXIV_STAMP_RE.match(stripped):
                continue
            cleaned_lines.append(line.rstrip())

        cleaned_text = "\n".join(cleaned_lines).strip()
        cleaned_text = self._HYPHEN_WRAP_RE.sub(r"\1\2", cleaned_text)
        return body_text, cleaned_text


class IReferenceSplittingStrategy(ABC):
    """Strategy interface for splitting a bibliography block into individual raw references."""

    @abstractmethod
    def score(self, ref_text: str) -> int:
        """Return a confidence score indicating how well this strategy fits ref_text."""
        pass

    @abstractmethod
    def split(self, ref_text: str) -> List[Tuple[Optional[str], str]]:
        """Split ref_text into (explicit_key, raw_reference_text) pairs."""
        pass


class NumberedReferenceSplitter(IReferenceSplittingStrategy):
    """Splits numbered ([1], 1., 1), (1), [Key]) and Docling-bulleted numbered references."""

    _MARKER_RE = re.compile(
        r"^(?:[-*•]\s+)?"
        r"(?:"
        r"\[(?P<bracket>[A-Za-z0-9][A-Za-z0-9+\-_.:]{0,23})\](?!\()"
        r"|(?P<dotnum>\d{1,3})\.(?=\s|$)"
        r"|(?P<parennum>\d{1,3})\)(?=\s|$)"
        r"|\((?P<wrapnum>\d{1,3})\)(?=\s|$)"
        r")"
        r"\s*(?P<rest>.*)$"
    )

    @classmethod
    def _match_marker(cls, line: str) -> Optional[Tuple[str, str]]:
        stripped = line.strip()
        if not stripped:
            return None
        m = cls._MARKER_RE.match(stripped)
        if not m:
            return None

        if m.group("bracket"):
            key_raw = m.group("bracket").strip()
            if key_raw.isdigit() and not (1 <= int(key_raw) <= 500):
                return None
            return f"[{key_raw}]", m.group("rest").strip()

        num_str = m.group("dotnum") or m.group("parennum") or m.group("wrapnum")
        if num_str:
            num_val = int(num_str)
            if not (1 <= num_val <= 500):
                return None
            return f"[{num_val}]", m.group("rest").strip()

        return None

    def score(self, ref_text: str) -> int:
        matches = 0
        for line in ref_text.splitlines():
            if self._match_marker(line) is not None:
                matches += 1
        return matches * 10 if matches >= 2 else (matches * 4 if matches == 1 else 0)

    def split(self, ref_text: str) -> List[Tuple[Optional[str], str]]:
        entries: List[Tuple[Optional[str], List[str]]] = []
        current_key: Optional[str] = None
        current_lines: List[str] = []

        for line in ref_text.splitlines():
            stripped = line.strip()
            if not stripped:
                continue
            matched = self._match_marker(stripped)
            if matched is not None:
                if current_lines:
                    entries.append((current_key, current_lines))
                current_key, rest = matched
                current_lines = [rest] if rest else []
            else:
                if current_key is not None:
                    current_lines.append(stripped)
                elif entries:
                    entries[-1][1].append(stripped)

        if current_lines or current_key is not None:
            if current_lines:
                entries.append((current_key, current_lines))

        return [(key, " ".join(part for part in parts if part).strip()) for key, parts in entries if parts]


class BulletReferenceSplitter(IReferenceSplittingStrategy):
    """Splits Docling Markdown bulleted bibliographies (- Author..., * Author...)."""

    _BULLET_RE = re.compile(r"^\s*[-*•]\s+(.+)$")

    def score(self, ref_text: str) -> int:
        bullets = sum(1 for line in ref_text.splitlines() if self._BULLET_RE.match(line))
        return bullets * 8 if bullets >= 2 else 0

    def split(self, ref_text: str) -> List[Tuple[Optional[str], str]]:
        entries: List[List[str]] = []
        for line in ref_text.splitlines():
            m = self._BULLET_RE.match(line)
            if m:
                entries.append([m.group(1).strip()])
            elif line.strip() and entries:
                entries[-1].append(line.strip())
        return [(None, " ".join(parts).strip()) for parts in entries if parts]


class AuthorYearReferenceSplitter(IReferenceSplittingStrategy):
    """Splits unnumbered APA / NeurIPS / ICML / ACL author-year bibliographies."""

    _AUTHOR_START_RE = re.compile(
        r"^(?:"
        r"[A-ZÀ-Ý][A-Za-zÀ-ÿ'\-]{1,30},\s+(?:[A-Z]\.|[A-Z][a-z]+)"
        r"|[A-ZÀ-Ý][A-Za-zÀ-ÿ'\-\.]{1,25}\s+(?:[A-Z]\.\s+)*[A-ZÀ-Ý][A-Za-zÀ-ÿ'\-]{1,30}(?:,|\s+and\s+|\s+&\s+|\s*\(\d{4})"
        r")"
    )
    _CONTINUATION_RE = re.compile(
        r"^(?:"
        r"https?://|doi:|arXiv:|In\s+|Proceedings\b|Journal\b|Transactions\b|Advances\b|"
        r"International\b|Conference\b|Workshop\b|pages?\b|pp\.|vol\.|volume\b|no\.|"
        r"IEEE\b|ACM\b|Springer\b|MIT\s+Press\b|Cambridge\b|\d{4}[a-z]?[.,;)]"
        r")",
        re.IGNORECASE,
    )

    @classmethod
    def _is_new_entry_start(cls, line: str, prev_entry_ended_with_period_or_year: bool, had_blank_line: bool) -> bool:
        stripped = line.strip()
        if not stripped:
            return False
        if cls._CONTINUATION_RE.match(stripped):
            return False
        if stripped[0].islower():
            return False
        if had_blank_line and len(stripped) > 20:
            return True
        if prev_entry_ended_with_period_or_year and cls._AUTHOR_START_RE.match(stripped):
            return True
        return False

    def score(self, ref_text: str) -> int:
        lines = [line.strip() for line in ref_text.splitlines() if line.strip()]
        if len(lines) < 2:
            return 0
        author_starts = sum(
            1 for line in lines if not self._CONTINUATION_RE.match(line) and self._AUTHOR_START_RE.match(line)
        )
        return author_starts * 7 if author_starts >= 2 else 0

    def split(self, ref_text: str) -> List[Tuple[Optional[str], str]]:
        entries: List[List[str]] = []
        had_blank = False

        for raw_line in ref_text.splitlines():
            stripped = raw_line.strip()
            if not stripped:
                had_blank = True
                continue

            if not entries:
                entries.append([stripped])
                had_blank = False
                continue

            last_line = entries[-1][-1]
            ended_cleanly = bool(re.search(r"(?:\d{4}[a-z]?\.?|[.)])\s*$", last_line))
            if self._is_new_entry_start(stripped, ended_cleanly, had_blank):
                entries.append([stripped])
            else:
                entries[-1].append(stripped)
            had_blank = False

        return [(None, " ".join(parts).strip()) for parts in entries if parts]


class ParagraphReferenceSplitter(IReferenceSplittingStrategy):
    """Fallback splitter separating references on blank lines."""

    def score(self, ref_text: str) -> int:
        blocks = [b.strip() for b in re.split(r"\n{2,}", ref_text) if len(b.strip()) >= 15]
        return len(blocks)

    def split(self, ref_text: str) -> List[Tuple[Optional[str], str]]:
        blocks = [re.sub(r"\s+", " ", b.strip()) for b in re.split(r"\n{2,}", ref_text) if b.strip()]
        return [(None, b) for b in blocks if len(b) >= 15 and not b.isdigit()]


class ReferenceSplitterSelector:
    """Selects the best-fitting reference splitting strategy for a bibliography block."""

    def __init__(self, strategies: Optional[Sequence[IReferenceSplittingStrategy]] = None) -> None:
        self._strategies: Tuple[IReferenceSplittingStrategy, ...] = tuple(
            strategies
            or (
                NumberedReferenceSplitter(),
                BulletReferenceSplitter(),
                AuthorYearReferenceSplitter(),
                ParagraphReferenceSplitter(),
            )
        )

    def split(self, ref_text: str) -> List[Tuple[Optional[str], str]]:
        if not ref_text or not ref_text.strip():
            return []
        best_strategy = max(self._strategies, key=lambda strat: strat.score(ref_text))
        return best_strategy.split(ref_text)


class BibliographicMetadataParser:
    """Parses authors, year, title, venue, DOI, URL, and key from a raw reference string."""

    _DOI_RE = re.compile(r"\b(10\.\d{4,9}/[-._;()/:A-Za-z0-9]+)")
    _URL_RE = re.compile(r"(https?://[^\s<>)\]]+)")
    _ARXIV_ID_RE = re.compile(r"arXiv:\s*(\d{4}\.\d{4,5}(?:v\d+)?)", re.IGNORECASE)
    _YEAR_PAREN_RE = re.compile(r"\(((?:19|20)\d{2})[a-z]?\)")
    _YEAR_PLAIN_RE = re.compile(r"(?:^|[,;\s(])((?:19|20)\d{2})(?:[a-z])?(?=[.,;\s)]|$)")
    _QUOTED_TITLE_RE = re.compile(r'["“]([^"”]{6,300})["”]')
    _AUTHOR_YEAR_SPLIT_RE = re.compile(r"^(?P<authors>.+?)\s*\((?P<year>(?:19|20)\d{2})[a-z]?\)\s*[.:]?\s*(?P<rest>.+)$")
    _BARE_AUTHOR_YEAR_SPLIT_RE = re.compile(r"^(?P<authors>.+?)\.\s+(?P<year>(?:19|20)\d{2})[a-z]?\.\s+(?P<rest>.+)$")
    _BARE_YEAR_RE = re.compile(r"^(?:19|20)\d{2}[a-z]?$")
    _SENTENCE_SPLIT_RE = re.compile(
        r"(?<!\b[A-Z])(?<!\b[A-Z][a-z])(?<!\bet\sal)(?<!\bpp)(?<!\bvol)(?<!\bno)(?<!\bed)(?<!\beds)"
        r"(?<!\bJr)(?<!\bSr)(?<!\bDr)(?<!\bMr)(?<!\bMs)(?<!\bFig)(?<!\bEq)\.\s+(?=[A-Z0-9“\"(]|arXiv|bioRxiv|medRxiv)"
    )

    @staticmethod
    def _clean_identifier(value: str) -> str:
        return value.rstrip(".,;)]}")

    @classmethod
    def _extract_year(cls, text: str) -> Optional[int]:
        paren = cls._YEAR_PAREN_RE.search(text)
        if paren:
            year_val = int(paren.group(1))
            if 1900 <= year_val <= 2035:
                return year_val
        matches = cls._YEAR_PLAIN_RE.findall(text)
        for cand in reversed(matches):
            year_val = int(cand)
            if 1900 <= year_val <= 2035:
                return year_val
        return None

    @staticmethod
    def _parse_authors(authors_text: str) -> Tuple[str, ...]:
        cleaned = re.sub(r"\s+", " ", authors_text).strip(" ,.;:")
        if not cleaned or len(cleaned) < 2:
            return ()
        if re.match(r"^(?:19|20)\d{2}$", cleaned):
            return ()

        # Handle "Last, F., Last2, F. M., and Last3, F." vs "First Last, First Last, and First Last"
        cleaned = re.sub(r"\s+et\s+al\.?$", "", cleaned, flags=re.IGNORECASE).strip(" ,.;")
        # If formatted with semicolons, split directly
        if ";" in cleaned:
            parts = [p.strip(" ,.") for p in cleaned.split(";") if p.strip(" ,.")]
            return tuple(parts[:30])

        # Detect "Surname, I." pairs
        surname_initial = re.findall(
            r"[A-ZÀ-Ý][A-Za-zÀ-ÿ'\-]+,\s*(?:[A-Z]\.(?:\s*[A-Z]\.)*|[A-Z][a-z]+)",
            cleaned,
        )
        if len(surname_initial) >= 2:
            return tuple(p.strip(" ,") for p in surname_initial[:30])

        normalized = re.sub(r",\s*(?:and|&)\s+", ", ", cleaned)
        normalized = re.sub(r"\s+(?:and|&)\s+", ", ", normalized)
        parts = [p.strip(" ,.") for p in normalized.split(",") if len(p.strip(" ,.")) >= 2]
        # Re-join single "Surname, F." when there was only 1 author
        if len(parts) == 2 and re.match(r"^[A-Z](?:\.?[A-Z]\.?)*$", parts[1].replace(" ", "")):
            return (f"{parts[0]}, {parts[1]}",)
        return tuple(parts[:30])

    @staticmethod
    def _clean_venue(venue_text: str) -> Optional[str]:
        cleaned = venue_text.strip(" ,.;:-")
        cleaned = re.sub(r"https?://\S+", "", cleaned)
        cleaned = re.sub(r"\bdoi:\s*\S+", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\b10\.\d{4,9}/\S+", "", cleaned)
        cleaned = re.sub(r",?\s*(?:19|20)\d{2}[a-z]?\.?\s*$", "", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip(" ,.;:-")
        if len(cleaned) < 2:
            return None
        return cleaned[:240]

    @staticmethod
    def _normalize_key(explicit_key: Optional[str], index: int) -> str:
        if not explicit_key:
            return f"[{index}]"
        stripped = explicit_key.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            return stripped
        return f"[{stripped.strip('().')}]"

    def parse(self, raw_entry: str, explicit_key: Optional[str], index: int) -> ExtractedCitation:
        normalized = re.sub(r"\s+", " ", raw_entry).strip()
        citation_key = self._normalize_key(explicit_key, index)

        doi_match = self._DOI_RE.search(normalized)
        doi = self._clean_identifier(doi_match.group(1)) if doi_match else None

        url_match = self._URL_RE.search(normalized)
        url = self._clean_identifier(url_match.group(1)) if url_match else None
        if not url:
            arxiv_match = self._ARXIV_ID_RE.search(normalized)
            if arxiv_match:
                url = f"https://arxiv.org/abs/{arxiv_match.group(1)}"

        year = self._extract_year(normalized)
        authors: Tuple[str, ...] = ()
        title = ""
        venue: Optional[str] = None

        # Strip trailing URL/DOI before splitting structural fields
        body = re.sub(r"\s*(?:URL\s*:?\s*)?https?://\S+", "", normalized)
        body = re.sub(r"\s*doi\s*:?\s*10\.\d{4,9}/\S+", "", body, flags=re.IGNORECASE).strip()

        quoted = self._QUOTED_TITLE_RE.search(body)
        if quoted:
            title = quoted.group(1).strip(" .,")
            authors = self._parse_authors(body[: quoted.start()])
            venue = self._clean_venue(body[quoted.end() :])
        else:
            ay_match = self._AUTHOR_YEAR_SPLIT_RE.match(body) or self._BARE_AUTHOR_YEAR_SPLIT_RE.match(body)
            if ay_match:
                if year is None:
                    year = int(ay_match.group("year"))
                authors = self._parse_authors(ay_match.group("authors"))
                rest_parts = self._SENTENCE_SPLIT_RE.split(ay_match.group("rest").strip(), maxsplit=1)
                title = rest_parts[0].strip(" .,\"“”")
                if len(rest_parts) > 1:
                    venue = self._clean_venue(rest_parts[1])
            else:
                segments = [s.strip() for s in self._SENTENCE_SPLIT_RE.split(body) if s.strip()]
                if len(segments) > 1:
                    segments = [segments[0]] + [s for s in segments[1:] if not self._BARE_YEAR_RE.match(s.strip(" ."))]
                if len(segments) >= 3:
                    authors = self._parse_authors(segments[0])
                    title = segments[1].strip(" .,\"“”")
                    venue = self._clean_venue(". ".join(segments[2:]))
                elif len(segments) == 2:
                    # Distinguish "Authors. Title." vs "Title. Venue, 2020."
                    if "," in segments[0] or " and " in segments[0].lower() or re.search(r"\b[A-Z]\.", segments[0]):
                        authors = self._parse_authors(segments[0])
                        title = segments[1].strip(" .,\"“”")
                    else:
                        title = segments[0].strip(" .,\"“”")
                        venue = self._clean_venue(segments[1])
                elif segments:
                    title = segments[0].strip(" .,\"“”")

        if not title or len(title) < 3:
            title = body[:220].strip(" .,") or f"Cited Reference {index}"

        return ExtractedCitation(
            citation_key=citation_key,
            title=title[:500],
            authors=authors,
            year=year,
            venue=venue,
            doi=doi,
            url=url,
            raw_reference=normalized[:2000],
            citation_context=None,
        )


class InPaperCitationContextExtractor:
    """Extracts the first in-paper sentence referencing a citation key or author-year pair."""

    _SENTENCE_SPLIT_RE = re.compile(
        r"(?:(?<!\bet\sal)(?<!\b[A-Z])(?<!\bFig)(?<!\bEq)(?<!\bpp)(?<!\bvol)(?<!\bno)(?<!\bDr)(?<!\bProf)\.|[!?])"
        r"\s+(?=[A-Z0-9(\[])"
    )
    _BRACKET_GROUP_RE = re.compile(r"\[([0-9,\s\-–—]+)\]")

    def split_sentences(self, body_text: str) -> List[str]:
        if not body_text or not body_text.strip():
            return []
        collapsed = re.sub(r"\s+", " ", body_text)
        return [s.strip() for s in self._SENTENCE_SPLIT_RE.split(collapsed) if len(s.strip()) >= 12]

    @classmethod
    def _sentence_contains_numeric_key(cls, sentence: str, target_num: int) -> bool:
        for group_match in cls._BRACKET_GROUP_RE.finditer(sentence):
            content = group_match.group(1)
            for token in content.split(","):
                tok = token.strip()
                if not tok:
                    continue
                if tok.isdigit() and int(tok) == target_num:
                    return True
                range_match = re.match(r"^(\d{1,3})\s*[-–—]\s*(\d{1,3})$", tok)
                if range_match:
                    low, high = int(range_match.group(1)), int(range_match.group(2))
                    if low <= target_num <= high and (high - low) <= 50:
                        return True
        return False

    @staticmethod
    def _first_author_surname(authors: Tuple[str, ...]) -> Optional[str]:
        if not authors:
            return None
        first = authors[0].strip()
        if not first:
            return None
        if "," in first:
            surname = first.split(",", 1)[0].strip()
        else:
            surname = first.split()[-1].strip(".,")
        return surname if len(surname) >= 2 else None

    def find_context(self, body_sentences: Sequence[str], citation: ExtractedCitation) -> Optional[str]:
        if not body_sentences:
            return None

        key_inner = citation.citation_key.strip("[]")
        numeric_key = int(key_inner) if key_inner.isdigit() else None
        surname = self._first_author_surname(citation.authors)
        year = citation.year

        author_year_re: Optional[re.Pattern[str]] = None
        if surname and year:
            esc = re.escape(surname)
            author_year_re = re.compile(
                rf"\b{esc}(?:\s+et\s+al\.?|\s+(?:and|&)\s+[A-Z][A-Za-z'\-]+)?\s*(?:\(\s*{year}[a-z]?\s*\)|,\s*{year}[a-z]?)",
                re.IGNORECASE,
            )

        for sentence in body_sentences:
            matched = False
            if numeric_key is not None:
                matched = self._sentence_contains_numeric_key(sentence, numeric_key)
            elif citation.citation_key and citation.citation_key in sentence:
                matched = True

            if not matched and author_year_re is not None:
                matched = bool(author_year_re.search(sentence))

            if matched:
                return sentence[:317] + "..." if len(sentence) > 320 else sentence

        return None


class AcademicCitationExtractor(ICitationExtractor):
    """Deterministic multi-strategy citation extractor for Docling-parsed academic documents."""

    def __init__(
        self,
        max_citations: Optional[int] = None,
        locator: Optional[ReferenceSectionLocator] = None,
        splitter_selector: Optional[ReferenceSplitterSelector] = None,
        metadata_parser: Optional[BibliographicMetadataParser] = None,
        context_extractor: Optional[InPaperCitationContextExtractor] = None,
    ) -> None:
        self._max_citations = max_citations if max_citations is not None else settings.MAX_EXTRACTED_CITATIONS
        self._locator = locator or ReferenceSectionLocator()
        self._splitter_selector = splitter_selector or ReferenceSplitterSelector()
        self._metadata_parser = metadata_parser or BibliographicMetadataParser()
        self._context_extractor = context_extractor or InPaperCitationContextExtractor()

    def extract(self, text: str) -> List[Dict[str, Any]]:
        body_text, references_text = self._locator.locate(text)
        if not references_text:
            return []

        raw_entries = self._splitter_selector.split(references_text)
        if not raw_entries:
            return []

        body_sentences = self._context_extractor.split_sentences(body_text)
        citations: List[Dict[str, Any]] = []
        seen_refs: set[str] = set()

        for idx, (explicit_key, raw_entry) in enumerate(raw_entries, start=1):
            parsed = self._metadata_parser.parse(raw_entry, explicit_key, idx)
            dedup_key = parsed.raw_reference.lower()
            if not dedup_key or dedup_key in seen_refs:
                continue
            seen_refs.add(dedup_key)

            context = self._context_extractor.find_context(body_sentences, parsed)
            enriched = ExtractedCitation(
                citation_key=parsed.citation_key,
                title=parsed.title,
                authors=parsed.authors,
                year=parsed.year,
                venue=parsed.venue,
                doi=parsed.doi,
                url=parsed.url,
                raw_reference=parsed.raw_reference,
                citation_context=context,
            )
            citations.append(enriched.to_dict())
            if len(citations) >= self._max_citations:
                break

        return citations
