"""Zero-ML-RAM cloud academic PDF parser backed by LlamaParse v2 REST API + local PyMuPDF figure extraction."""

from __future__ import annotations

import gc
import json
import os
import re
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import httpx
import pymupdf as fitz

from app.core.config import settings
from app.core.logging import logger
from app.domain.value_objects import ExtractedFigure, ParsedDocument
from app.services.document_parser.citation_extractor import AcademicCitationExtractor, ICitationExtractor
from app.services.document_parser.pdf_parser import (
    IDocumentParser,
    IEquationExtractor,
    MarkdownStructureExtractor,
)


class LlamaParseConversionError(RuntimeError):
    """Raised when LlamaParse API fails, rejects, or times out while parsing a PDF."""


class MarkdownEquationExtractor(IEquationExtractor):
    """Extracts display LaTeX equations from LlamaParse Markdown output."""

    _DISPLAY_PATTERNS = (
        re.compile(r"\$\$(.+?)\$\$", re.DOTALL),
        re.compile(r"\\\[(.+?)\\\]", re.DOTALL),
        re.compile(r"\\begin\{equation\*?\}(.+?)\\end\{equation\*?\}", re.DOTALL),
        re.compile(r"\\begin\{align\*?\}(.+?)\\end\{align\*?\}", re.DOTALL),
    )

    def __init__(self, max_equations: Optional[int] = None) -> None:
        self._max_equations = max_equations

    def extract(self, text: str) -> List[Dict[str, Any]]:
        limit = max(1, int(self._max_equations or settings.MAX_EXTRACTED_EQUATIONS))
        equations: List[Dict[str, Any]] = []
        seen: set[str] = set()

        for pattern in self._DISPLAY_PATTERNS:
            for match in pattern.finditer(text or ""):
                raw = " ".join(match.group(1).strip().split())
                if len(raw) < 3 or raw in seen:
                    continue
                seen.add(raw)
                equations.append(
                    {
                        "equation_number": f"Eq. {len(equations) + 1}",
                        "raw_text": raw,
                        "latex": raw,
                        "page_number": 1,
                    }
                )
                if len(equations) >= limit:
                    return equations

        return equations


class PyMuPDFFigureExtractor:
    """Lightweight local extractor (~30 MB RAM) pulling page count and embedded figures via PyMuPDF."""

    _CAPTION_RE = re.compile(
        r"(?:^|\n)\s*(Fig(?:ure)?\.?\s*\d+[a-zA-Z]?\s*[:.\-]\s*[^\n]{5,350})",
        re.IGNORECASE,
    )

    def __init__(
        self,
        min_edge_px: Optional[int] = None,
        max_figures: int = 30,
    ) -> None:
        self._min_edge_px = min_edge_px
        self._max_figures = max_figures

    def extract_metadata_and_figures(self, file_path: str) -> Tuple[int, List[ExtractedFigure]]:
        min_edge = int(self._min_edge_px if self._min_edge_px is not None else settings.MIN_FIGURE_EDGE_PX)
        figures: List[ExtractedFigure] = []
        seen_xrefs: set[int] = set()
        page_count = 1

        doc = fitz.open(file_path)
        try:
            page_count = max(1, len(doc))
            max_pages = min(page_count, max(1, int(settings.DOCLING_MAX_NUM_PAGES)))

            for page_idx in range(max_pages):
                if len(figures) >= self._max_figures:
                    break
                page = doc[page_idx]
                page_text = page.get_text("text") or ""
                captions = [m.group(1).strip() for m in self._CAPTION_RE.finditer(page_text)]
                cap_cursor = 0

                for img_info in page.get_images(full=True):
                    if len(figures) >= self._max_figures:
                        break
                    xref = int(img_info[0])
                    if xref in seen_xrefs:
                        continue
                    seen_xrefs.add(xref)
                    try:
                        extracted = doc.extract_image(xref)
                        if not extracted:
                            continue
                        img_bytes = extracted.get("image")
                        width = int(extracted.get("width") or 0)
                        height = int(extracted.get("height") or 0)
                        if not img_bytes or min(width, height) < min_edge:
                            continue
                        caption = captions[cap_cursor] if cap_cursor < len(captions) else ""
                        if caption:
                            cap_cursor += 1
                        figures.append(
                            ExtractedFigure(
                                figure_number=f"Fig. {len(figures) + 1}",
                                caption=caption[:400],
                                image_bytes=img_bytes,
                                width_px=width,
                                height_px=height,
                                page_number=page_idx + 1,
                            )
                        )
                    except Exception:
                        continue
        finally:
            doc.close()
            gc.collect()

        return page_count, figures


class LlamaParseDocumentParser(IDocumentParser):
    """
    Production lightweight academic PDF parser using LlamaCloud LlamaParse API v2
    (POST /api/v2/parse/upload + GET /api/v2/parse/{job_id}?expand=markdown) over httpx,
    paired with PyMuPDFFigureExtractor for zero-ML-RAM embedded figure extraction.
    """

    _SUCCESS_STATUSES = {"COMPLETED", "SUCCESS"}
    _FAILURE_STATUSES = {"FAILED", "ERROR", "CANCELLED", "CANCELED"}

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        tier: Optional[str] = None,
        version: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        poll_interval_seconds: Optional[float] = None,
        citation_extractor: Optional[ICitationExtractor] = None,
        structure_extractor: Optional[MarkdownStructureExtractor] = None,
        equation_extractor: Optional[IEquationExtractor] = None,
        figure_extractor: Optional[PyMuPDFFigureExtractor] = None,
        http_client_factory: Optional[Callable[[], httpx.Client]] = None,
    ) -> None:
        self._api_key = (api_key if api_key is not None else settings.LLAMAPARSE_API_KEY) or ""
        self._base_url = (base_url or settings.LLAMAPARSE_BASE_URL).rstrip("/")
        self._tier = (tier or settings.LLAMAPARSE_TIER).strip() or "cost_effective"
        self._version = (version or settings.LLAMAPARSE_VERSION).strip() or "latest"
        self._timeout_seconds = float(
            timeout_seconds if timeout_seconds is not None else settings.LLAMAPARSE_TIMEOUT_SECONDS
        )
        self._poll_interval_seconds = max(
            0.05,
            float(
                poll_interval_seconds
                if poll_interval_seconds is not None
                else settings.LLAMAPARSE_POLL_INTERVAL_SECONDS
            ),
        )
        self._citation_extractor = citation_extractor or AcademicCitationExtractor()
        self._structure_extractor = structure_extractor or MarkdownStructureExtractor()
        self._equation_extractor = equation_extractor or MarkdownEquationExtractor()
        self._figure_extractor = figure_extractor or PyMuPDFFigureExtractor()
        self._http_client_factory = http_client_factory

    def _build_client(self) -> httpx.Client:
        if self._http_client_factory is not None:
            return self._http_client_factory()
        return httpx.Client(timeout=httpx.Timeout(60.0, connect=15.0))

    @staticmethod
    def _extract_job_id(payload: Dict[str, Any]) -> str:
        if isinstance(payload.get("id"), str) and payload["id"].strip():
            return payload["id"].strip()
        job = payload.get("job")
        if isinstance(job, dict) and isinstance(job.get("id"), str) and job["id"].strip():
            return job["id"].strip()
        raise LlamaParseConversionError("LlamaParse upload response did not include a job id.")

    @staticmethod
    def _extract_status(payload: Dict[str, Any]) -> str:
        raw = payload.get("status")
        if not raw and isinstance(payload.get("job"), dict):
            raw = payload["job"].get("status")
        return str(raw or "").strip().upper()

    @staticmethod
    def _extract_markdown_and_pages(payload: Dict[str, Any]) -> Tuple[str, int]:
        md_node = payload.get("markdown")
        pages: List[Any] = []
        if isinstance(md_node, dict):
            pages = list(md_node.get("pages") or [])
        elif isinstance(md_node, str) and md_node.strip():
            return md_node.strip(), 1

        if not pages and isinstance(payload.get("result"), dict):
            res_md = payload["result"].get("markdown")
            if isinstance(res_md, dict):
                pages = list(res_md.get("pages") or [])
            elif isinstance(res_md, str) and res_md.strip():
                return res_md.strip(), 1

        if not pages and isinstance(payload.get("pages"), list):
            pages = list(payload["pages"])

        page_chunks: List[str] = []
        for page in pages:
            if isinstance(page, dict):
                text = page.get("markdown") or page.get("md") or page.get("text") or ""
                if isinstance(text, str) and text.strip():
                    page_chunks.append(text.strip())
            elif isinstance(page, str) and page.strip():
                page_chunks.append(page.strip())

        return "\n\n".join(page_chunks).strip(), len(pages)

    def _parse_via_api(self, file_path: str) -> Tuple[str, int]:
        api_key = self._api_key.strip()
        if not api_key:
            raise LlamaParseConversionError(
                "LLAMAPARSE_API_KEY is required when PDF_PARSER_BACKEND=llamaparse."
            )

        headers = {"Authorization": f"Bearer {api_key}"}
        config_payload = json.dumps({"tier": self._tier, "version": self._version})
        filename = os.path.basename(file_path) or "paper.pdf"

        with self._build_client() as client:
            with open(file_path, "rb") as pdf_file:
                upload_resp = client.post(
                    f"{self._base_url}/api/v2/parse/upload",
                    headers=headers,
                    files={"file": (filename, pdf_file, "application/pdf")},
                    data={"configuration": config_payload},
                )
            if upload_resp.status_code >= 400:
                raise LlamaParseConversionError(
                    f"LlamaParse upload failed (HTTP {upload_resp.status_code}): {upload_resp.text[:300]}"
                )
            upload_json = upload_resp.json()
            job_id = self._extract_job_id(upload_json)
            logger.info(f"LlamaParse job queued: {job_id} (tier={self._tier}, file={filename})")

            deadline = time.monotonic() + self._timeout_seconds
            poll_url = f"{self._base_url}/api/v2/parse/{job_id}"
            while True:
                poll_resp = client.get(poll_url, headers=headers, params={"expand": "markdown"})
                if poll_resp.status_code >= 400:
                    raise LlamaParseConversionError(
                        f"LlamaParse poll failed for job {job_id} (HTTP {poll_resp.status_code}): {poll_resp.text[:300]}"
                    )
                poll_json = poll_resp.json()
                status_val = self._extract_status(poll_json)

                if status_val in self._SUCCESS_STATUSES:
                    markdown, api_pages = self._extract_markdown_and_pages(poll_json)
                    if not markdown:
                        raise LlamaParseConversionError(
                            f"LlamaParse job {job_id} completed with empty markdown output."
                        )
                    return markdown, api_pages

                if status_val in self._FAILURE_STATUSES:
                    err_msg = (
                        poll_json.get("error_message")
                        or (poll_json.get("job") or {}).get("error_message")
                        or poll_json.get("detail")
                        or f"status={status_val}"
                    )
                    raise LlamaParseConversionError(f"LlamaParse job {job_id} failed: {err_msg}")

                if time.monotonic() >= deadline:
                    raise LlamaParseConversionError(
                        f"LlamaParse job {job_id} timed out after {self._timeout_seconds:.0f}s (last status={status_val})."
                    )
                time.sleep(self._poll_interval_seconds)

    def parse(self, file_path: str) -> ParsedDocument:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Document file not found at: {file_path}")

        markdown, api_pages = self._parse_via_api(file_path)

        try:
            local_pages, figures = self._figure_extractor.extract_metadata_and_figures(file_path)
        except Exception as fig_err:
            logger.warning(f"PyMuPDF figure extraction skipped for '{os.path.basename(file_path)}': {fig_err}")
            local_pages, figures = max(1, api_pages), []

        page_count = max(local_pages, api_pages, 1)
        title, authors, abstract, sections = self._structure_extractor.extract_all(markdown)
        equations = self._equation_extractor.extract(markdown)
        citations = self._citation_extractor.extract(markdown)

        return ParsedDocument(
            title=title,
            authors=authors,
            abstract=abstract,
            page_count=page_count,
            sections=sections,
            raw_text=markdown,
            equations=equations,
            citations=citations,
            markdown=markdown,
            figures=figures,
            ocr_applied=True,
        )
