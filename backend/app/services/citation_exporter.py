import re
from typing import Iterable, List
from app.database.models.models import Paper


class CitationExporter:
    """Formats Paper metadata into standard BibTeX (.bib) and RIS (.ris) files."""

    @staticmethod
    def _escape_bibtex(value: str) -> str:
        return (
            value.replace("\\", "\\\\")
            .replace("{", "\\{")
            .replace("}", "\\}")
            .replace("&", "\\&")
            .replace("%", "\\%")
        )

    @staticmethod
    def _cite_key(paper: Paper, used_keys: set[str]) -> str:
        first_author = "author"
        if paper.authors:
            tokens = re.findall(r"[A-Za-z]+", paper.authors[0])
            if tokens:
                first_author = tokens[-1].lower()
        year = str(paper.publication_year or "nd")
        title_word = (re.findall(r"[A-Za-z]+", paper.title) or ["paper"])[0].lower()
        base = f"{first_author}{year}{title_word}"
        key = base
        suffix = 1
        while key in used_keys:
            suffix += 1
            key = f"{base}_{suffix}"
        used_keys.add(key)
        return key

    @classmethod
    def to_bibtex(cls, papers: Iterable[Paper]) -> str:
        entries: List[str] = []
        used_keys: set[str] = set()
        for p in papers:
            key = cls._cite_key(p, used_keys)
            entry_type = "inproceedings" if p.venue else "article"
            authors_str = " and ".join(cls._escape_bibtex(a) for a in (p.authors or ["Unknown"]))
            fields = [
                f"  title = {{{cls._escape_bibtex(p.title)}}}",
                f"  author = {{{authors_str}}}",
            ]
            if p.publication_year:
                fields.append(f"  year = {{{p.publication_year}}}")
            if p.venue:
                venue_field = "booktitle" if entry_type == "inproceedings" else "journal"
                fields.append(f"  {venue_field} = {{{cls._escape_bibtex(p.venue)}}}")
            if p.doi:
                fields.append(f"  doi = {{{p.doi}}}")
            if p.source_url:
                fields.append(f"  url = {{{p.source_url}}}")
            entries.append(f"@{entry_type}{{{key},\n" + ",\n".join(fields) + "\n}")
        return "\n\n".join(entries) + ("\n" if entries else "")

    @classmethod
    def to_ris(cls, papers: Iterable[Paper]) -> str:
        records: List[str] = []
        for p in papers:
            lines = [
                "TY  - CONF" if p.venue else "TY  - JOUR",
                f"TI  - {p.title}",
            ]
            for author in p.authors or ["Unknown"]:
                lines.append(f"AU  - {author}")
            if p.publication_year:
                lines.append(f"PY  - {p.publication_year}")
            if p.venue:
                lines.append(f"JO  - {p.venue}")
            if p.doi:
                lines.append(f"DO  - {p.doi}")
            if p.source_url:
                lines.append(f"UR  - {p.source_url}")
            if p.abstract:
                lines.append(f"AB  - {' '.join(p.abstract.split())}")
            lines.append("ER  - ")
            records.append("\n".join(lines))
        return "\n\n".join(records) + ("\n" if records else "")
