import gc
import inspect
import io
import os
import threading
from typing import Any, Callable, Dict, List, Optional

from app.core.config import settings
from app.core.logging import logger
from app.domain.value_objects import ExtractedFigure, ParsedDocument
from app.services.document_parser.citation_extractor import AcademicCitationExtractor, ICitationExtractor
from app.services.document_parser.pdf_parser import (
    IDocumentParser,
    IEquationExtractor,
    MarkdownStructureExtractor,
)


class DocumentConversionError(RuntimeError):
    """Raised when Docling fails or skips document conversion."""


class DoclingDocumentParser(IDocumentParser):
    """
    Single-pass, layout-aware academic PDF parser powered exclusively by Docling
    (Markdown, TableFormer tables, formula enrichment, conditional OCR, and cropped figures).
    Thread-safe via a class-level conversion lock; conditional OCR uses an ephemeral converter
    so OCR model weights are not kept permanently in RAM when DOCLING_DO_OCR=False.
    """

    _standard_converter: Optional[Any] = None
    _converter_lock: threading.Lock = threading.Lock()
    _SPARSE_CHARS_PER_PAGE_THRESHOLD = 80

    def __init__(
        self,
        equation_extractor: Optional[IEquationExtractor] = None,
        citation_extractor: Optional[ICitationExtractor] = None,
        structure_extractor: Optional[MarkdownStructureExtractor] = None,
        converter_factory: Optional[Callable[[bool], Any]] = None,
    ) -> None:
        self._equation_extractor = equation_extractor
        self._citation_extractor = citation_extractor or AcademicCitationExtractor()
        self._structure_extractor = structure_extractor or MarkdownStructureExtractor()
        self._converter_factory = converter_factory

    @classmethod
    def reset_cached_converter(cls) -> None:
        """Clear the cached standard Docling converter (thread-safe helper for tests/reloading)."""
        with cls._converter_lock:
            cls._standard_converter = None

    @classmethod
    def _build_docling_converter(cls, do_ocr: bool) -> Any:
        """Build a configured Docling DocumentConverter with PdfPipelineOptions."""
        from docling.datamodel.base_models import InputFormat  # type: ignore
        from docling.datamodel.pipeline_options import PdfPipelineOptions  # type: ignore
        from docling.document_converter import DocumentConverter, PdfFormatOption  # type: ignore

        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_ocr = do_ocr
        pipeline_options.do_table_structure = True
        pipeline_options.do_formula_enrichment = settings.DOCLING_DO_FORMULA_ENRICHMENT
        pipeline_options.generate_picture_images = True
        pipeline_options.images_scale = settings.DOCLING_IMAGES_SCALE

        return DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options),
            }
        )

    def _get_standard_converter(self) -> Any:
        """Return the cached standard converter (caller must hold _converter_lock)."""
        if self._converter_factory is not None:
            return self._converter_factory(bool(settings.DOCLING_DO_OCR))

        if not settings.DOCLING_ENABLED:
            raise RuntimeError("Docling parsing is disabled via DOCLING_ENABLED=False.")

        try:
            if self.__class__._standard_converter is None:
                self.__class__._standard_converter = self._build_docling_converter(do_ocr=settings.DOCLING_DO_OCR)
            return self.__class__._standard_converter
        except ImportError as exc:
            raise RuntimeError(
                "Docling is required for PDF parsing. Install 'docling>=2.0.0' in the backend runtime."
            ) from exc

    def _build_ephemeral_ocr_converter(self) -> Any:
        """Build a single-use OCR converter without retaining it on the class (caller holds _converter_lock)."""
        if self._converter_factory is not None:
            return self._converter_factory(True)

        if not settings.DOCLING_ENABLED:
            raise RuntimeError("Docling parsing is disabled via DOCLING_ENABLED=False.")

        try:
            return self._build_docling_converter(do_ocr=True)
        except ImportError as exc:
            raise RuntimeError(
                "Docling is required for PDF parsing. Install 'docling>=2.0.0' in the backend runtime."
            ) from exc

    @staticmethod
    def _invoke_converter(converter: Any, file_path: str) -> Any:
        """Invoke converter.convert() with configured page/size limits and raises_on_error=False."""
        desired_kwargs: Dict[str, Any] = {
            "raises_on_error": False,
            "max_num_pages": settings.DOCLING_MAX_NUM_PAGES,
            "max_file_size": settings.MAX_FILE_SIZE_MB * 1024 * 1024,
        }
        try:
            sig = inspect.signature(converter.convert)
            accepts_var_kw = any(
                p.kind == inspect.Parameter.VAR_KEYWORD for p in sig.parameters.values()
            )
            if accepts_var_kw:
                call_kwargs = desired_kwargs
            else:
                call_kwargs = {k: v for k, v in desired_kwargs.items() if k in sig.parameters}
        except (TypeError, ValueError):
            call_kwargs = desired_kwargs

        return converter.convert(file_path, **call_kwargs)

    @staticmethod
    def _validate_conversion_result(result: Any, file_path: str) -> Any:
        """Validate Docling ConversionStatus, log warnings on PARTIAL_SUCCESS, and fail on FAILURE/SKIPPED."""
        raw_status = getattr(result, "status", None)
        status_val = (raw_status.value if hasattr(raw_status, "value") else str(raw_status or "")).strip().lower()
        errors = getattr(result, "errors", None) or []
        err_summary = "; ".join(str(getattr(e, "error_message", None) or e) for e in errors)
        filename = os.path.basename(file_path)

        if status_val in ("failure", "skipped") or getattr(result, "document", None) is None:
            detail = err_summary or "No document output produced by Docling."
            logger.error(f"Docling conversion failed for '{filename}' (status={status_val or 'unknown'}): {detail}")
            raise DocumentConversionError(
                f"Docling conversion failed for '{filename}' (status={status_val or 'unknown'}): {detail}"
            )

        if status_val == "partial_success":
            logger.warning(
                f"Docling conversion completed with PARTIAL_SUCCESS for '{filename}'"
                + (f": {err_summary}" if err_summary else ".")
            )

        return result.document

    def parse(self, file_path: str) -> ParsedDocument:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Document file not found at: {file_path}")

        ocr_applied = bool(settings.DOCLING_DO_OCR)
        with self.__class__._converter_lock:
            converter = self._get_standard_converter()
            result = self._invoke_converter(converter, file_path)
            dl_doc = self._validate_conversion_result(result, file_path)
            markdown = dl_doc.export_to_markdown() if hasattr(dl_doc, "export_to_markdown") else ""
            page_count = self._resolve_page_count(dl_doc)

        # Conditional OCR: only re-run with an ephemeral OCR converter when selectable text is sparse
        if not ocr_applied and self._needs_ocr(markdown, page_count):
            logger.info(
                f"Sparse embedded text detected ({len(markdown.strip())} chars across {page_count} pages); "
                "re-running Docling conversion with ephemeral conditional OCR."
            )
            with self.__class__._converter_lock:
                ocr_converter = self._build_ephemeral_ocr_converter()
                try:
                    ocr_result = self._invoke_converter(ocr_converter, file_path)
                    dl_doc = self._validate_conversion_result(ocr_result, file_path)
                    markdown = dl_doc.export_to_markdown() if hasattr(dl_doc, "export_to_markdown") else markdown
                    page_count = self._resolve_page_count(dl_doc)
                    ocr_applied = True
                finally:
                    del ocr_converter
                    gc.collect()

        return self._build_parsed_document(dl_doc, markdown, page_count, ocr_applied)

    def _needs_ocr(self, markdown: str, page_count: int) -> bool:
        chars_per_page = len(markdown.strip()) / max(1, page_count)
        return chars_per_page < self._SPARSE_CHARS_PER_PAGE_THRESHOLD

    @staticmethod
    def _resolve_page_count(dl_doc: Any) -> int:
        pages = getattr(dl_doc, "pages", None)
        if isinstance(pages, (dict, list, tuple, set)) and len(pages) > 0:
            return len(pages)
        max_page = 1
        for collection_name in ("texts", "pictures", "tables"):
            for item in getattr(dl_doc, collection_name, None) or []:
                for prov in getattr(item, "prov", None) or []:
                    pno = getattr(prov, "page_no", 1)
                    if isinstance(pno, int) and pno > max_page:
                        max_page = pno
        return max_page

    def _extract_native_formulas(self, dl_doc: Any) -> List[Dict[str, Any]]:
        formulas: List[Dict[str, Any]] = []
        seen: set[str] = set()
        max_eq = max(1, int(settings.MAX_EXTRACTED_EQUATIONS))
        for item in getattr(dl_doc, "texts", None) or []:
            label = str(getattr(item, "label", "")).lower()
            text = str(getattr(item, "text", "") or "").strip()
            if "formula" in label and text:
                norm_key = " ".join(text.split())
                if norm_key in seen:
                    continue
                seen.add(norm_key)
                prov = (getattr(item, "prov", None) or [None])[0]
                page_no = getattr(prov, "page_no", 1) if prov else 1
                formulas.append({
                    "equation_number": f"Eq. {len(formulas) + 1}",
                    "raw_text": text,
                    "latex": text,
                    "page_number": page_no,
                })
                if len(formulas) >= max_eq:
                    break
        return formulas

    @staticmethod
    def _build_docling_citation_text(dl_doc: Any) -> Optional[str]:
        """Build clean citation-extraction text directly from Docling document items (no headers/footers)."""
        texts = getattr(dl_doc, "texts", None)
        if not texts:
            return None

        lines: List[str] = []
        for item in texts:
            label = str(getattr(item, "label", "")).lower()
            if "page_header" in label or "page_footer" in label:
                continue
            text = str(getattr(item, "text", "") or "").strip()
            if not text:
                continue
            if "section_header" in label or "title" in label:
                lines.append(f"\n## {text}\n")
            elif "list_item" in label:
                lines.append(f"- {text}")
            else:
                lines.append(text)

        joined = "\n".join(lines).strip()
        return joined if joined else None

    @staticmethod
    def _extract_figures(dl_doc: Any) -> List[ExtractedFigure]:
        figures: List[ExtractedFigure] = []
        for idx, pic in enumerate(getattr(dl_doc, "pictures", None) or []):
            try:
                pil_img = pic.get_image(dl_doc)
                if pil_img is None:
                    continue
                buf = io.BytesIO()
                pil_img.save(buf, format="PNG")
                caption = ""
                if hasattr(pic, "caption_text"):
                    caption = pic.caption_text(dl_doc) or ""
                prov = (getattr(pic, "prov", None) or [None])[0]
                page_no = getattr(prov, "page_no", 1) if prov else 1
                figures.append(
                    ExtractedFigure(
                        figure_number=f"Fig. {idx + 1}",
                        caption=caption[:400],
                        image_bytes=buf.getvalue(),
                        width_px=pil_img.width,
                        height_px=pil_img.height,
                        page_number=page_no,
                    )
                )
            except Exception:
                continue
        return figures

    def _build_parsed_document(
        self,
        dl_doc: Any,
        markdown: str,
        page_count: int,
        ocr_applied: bool,
    ) -> ParsedDocument:
        title, authors, abstract, sections = self._structure_extractor.extract_all(markdown)

        equations = self._extract_native_formulas(dl_doc)
        if self._equation_extractor is not None:
            max_eq = max(1, int(settings.MAX_EXTRACTED_EQUATIONS))
            seen_eq = {e["raw_text"] for e in equations}
            for eq in self._equation_extractor.extract(markdown):
                if len(equations) >= max_eq:
                    break
                if eq.get("raw_text") not in seen_eq:
                    equations.append(eq)
                    seen_eq.add(eq.get("raw_text", ""))

        markdown_citations = self._citation_extractor.extract(markdown)
        docling_text = self._build_docling_citation_text(dl_doc)
        if docling_text:
            docling_citations = self._citation_extractor.extract(docling_text)
            citations = docling_citations if len(docling_citations) >= len(markdown_citations) else markdown_citations
        else:
            citations = markdown_citations

        figures = self._extract_figures(dl_doc)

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
            ocr_applied=ocr_applied,
        )
