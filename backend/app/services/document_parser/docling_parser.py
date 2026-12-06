import io
import os
from typing import Any, Callable, Dict, List, Optional

from app.core.config import settings
from app.core.logging import logger
from app.domain.value_objects import ExtractedFigure, ParsedDocument
from app.services.document_parser.pdf_parser import (
    ICitationExtractor,
    IDocumentParser,
    IEquationExtractor,
    MarkdownStructureExtractor,
    RegexCitationExtractor,
    RegexEquationExtractor,
)


class DoclingDocumentParser(IDocumentParser):
    """
    Single-pass, layout-aware academic PDF parser powered exclusively by Docling
    (Markdown, TableFormer tables, formula enrichment, conditional OCR, and cropped figures).
    PyMuPDF double-parsing has been completely removed.
    """

    _standard_converter: Optional[Any] = None
    _ocr_converter: Optional[Any] = None
    _SPARSE_CHARS_PER_PAGE_THRESHOLD = 80

    def __init__(
        self,
        equation_extractor: Optional[IEquationExtractor] = None,
        citation_extractor: Optional[ICitationExtractor] = None,
        structure_extractor: Optional[MarkdownStructureExtractor] = None,
        converter_factory: Optional[Callable[[bool], Any]] = None,
    ) -> None:
        self._equation_extractor = equation_extractor or RegexEquationExtractor()
        self._citation_extractor = citation_extractor or RegexCitationExtractor()
        self._structure_extractor = structure_extractor or MarkdownStructureExtractor()
        self._converter_factory = converter_factory

    @classmethod
    def _build_docling_converter(cls, do_ocr: bool) -> Any:
        """Build a configured Docling DocumentConverter with PdfPipelineOptions."""
        from docling.datamodel.base_models import InputFormat  # type: ignore
        from docling.datamodel.pipeline_options import PdfPipelineOptions  # type: ignore
        from docling.document_converter import DocumentConverter, PdfFormatOption  # type: ignore

        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_ocr = do_ocr
        pipeline_options.do_table_structure = True
        pipeline_options.generate_picture_images = True
        pipeline_options.images_scale = settings.DOCLING_IMAGES_SCALE

        return DocumentConverter(
            format_options={
                InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options),
            }
        )

    def _get_converter(self, do_ocr: bool) -> Any:
        if self._converter_factory is not None:
            return self._converter_factory(do_ocr)

        if not settings.DOCLING_ENABLED:
            raise RuntimeError("Docling parsing is disabled via DOCLING_ENABLED=False.")

        try:
            if do_ocr:
                if self.__class__._ocr_converter is None:
                    self.__class__._ocr_converter = self._build_docling_converter(do_ocr=True)
                return self.__class__._ocr_converter

            if self.__class__._standard_converter is None:
                self.__class__._standard_converter = self._build_docling_converter(do_ocr=settings.DOCLING_DO_OCR)
            return self.__class__._standard_converter
        except ImportError as exc:
            raise RuntimeError(
                "Docling is required for PDF parsing (PyMuPDF fallback removed). "
                "Install 'docling>=2.0.0' in the backend runtime."
            ) from exc

    def parse(self, file_path: str) -> ParsedDocument:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Document file not found at: {file_path}")

        ocr_applied = bool(settings.DOCLING_DO_OCR)
        converter = self._get_converter(do_ocr=ocr_applied)
        result = converter.convert(file_path)
        dl_doc = result.document
        markdown = dl_doc.export_to_markdown() if hasattr(dl_doc, "export_to_markdown") else ""
        page_count = self._resolve_page_count(dl_doc)

        # Conditional OCR: only re-run with OCR enabled when selectable text is sparse (scanned PDFs)
        if not ocr_applied and self._needs_ocr(markdown, page_count):
            logger.info(
                f"Sparse embedded text detected ({len(markdown.strip())} chars across {page_count} pages); "
                "re-running Docling conversion with conditional OCR enabled."
            )
            ocr_converter = self._get_converter(do_ocr=True)
            result = ocr_converter.convert(file_path)
            dl_doc = result.document
            markdown = dl_doc.export_to_markdown() if hasattr(dl_doc, "export_to_markdown") else markdown
            page_count = self._resolve_page_count(dl_doc)
            ocr_applied = True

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
        for item in getattr(dl_doc, "texts", None) or []:
            label = str(getattr(item, "label", "")).lower()
            text = str(getattr(item, "text", "") or "").strip()
            if "formula" in label and text:
                prov = (getattr(item, "prov", None) or [None])[0]
                page_no = getattr(prov, "page_no", 1) if prov else 1
                formulas.append({
                    "equation_number": f"Eq. {len(formulas) + 1}",
                    "raw_text": text,
                    "latex": text,
                    "page_number": page_no,
                })
        return formulas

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

        native_equations = self._extract_native_formulas(dl_doc)
        regex_equations = self._equation_extractor.extract(markdown)
        seen_eq = {e["raw_text"] for e in native_equations}
        equations = list(native_equations)
        for eq in regex_equations:
            if eq["raw_text"] not in seen_eq:
                equations.append(eq)
                seen_eq.add(eq["raw_text"])

        citations = self._citation_extractor.extract(markdown)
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
