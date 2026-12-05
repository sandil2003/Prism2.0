import io
import os
from typing import Any, List, Optional

import pymupdf as fitz

from app.core.config import settings
from app.core.logging import logger
from app.domain.value_objects import ExtractedFigure, ParsedDocument
from app.services.document_parser.pdf_parser import IDocumentParser, PyMuPDFDocumentParser


class DoclingDocumentParser(IDocumentParser):
    """
    Layout-aware academic PDF parser backed by Docling (Markdown, tables, formulas,
    conditional OCR, and cropped figures). Reuses one converter per worker and falls
    back cleanly to PyMuPDFDocumentParser if Docling is unavailable in the runtime.
    """

    _shared_converter: Optional[Any] = None

    def __init__(self, fallback_parser: Optional[IDocumentParser] = None) -> None:
        self._fallback = fallback_parser or PyMuPDFDocumentParser()

    @classmethod
    def _get_converter(cls) -> Optional[Any]:
        if not settings.DOCLING_ENABLED:
            return None
        if cls._shared_converter is not None:
            return cls._shared_converter
        try:
            from docling.document_converter import DocumentConverter  # type: ignore

            cls._shared_converter = DocumentConverter()
            return cls._shared_converter
        except Exception as exc:
            logger.info(f"Docling unavailable ({exc}); using PyMuPDF fallback parser.")
            return None

    def parse(self, file_path: str) -> ParsedDocument:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Document file not found at: {file_path}")

        converter = self._get_converter()
        if converter is not None:
            try:
                return self._parse_with_docling(converter, file_path)
            except Exception as exc:
                logger.warning(f"Docling conversion failed ({exc}); falling back to PyMuPDF.")

        # Fallback: parse structure via PyMuPDF and extract embedded images for multimodal LLM
        base_doc = self._fallback.parse(file_path)
        figures, ocr_needed = self._extract_pymupdf_figures_and_ocr_flag(file_path)
        markdown = self._sections_to_markdown(base_doc)
        return ParsedDocument(
            title=base_doc.title,
            authors=base_doc.authors,
            abstract=base_doc.abstract,
            page_count=base_doc.page_count,
            sections=base_doc.sections,
            raw_text=base_doc.raw_text,
            equations=base_doc.equations,
            citations=base_doc.citations,
            markdown=markdown,
            figures=figures,
            ocr_applied=ocr_needed,
        )

    def _parse_with_docling(self, converter: Any, file_path: str) -> ParsedDocument:
        result = converter.convert(file_path)
        dl_doc = result.document
        markdown = dl_doc.export_to_markdown() if hasattr(dl_doc, "export_to_markdown") else ""

        # Reuse fallback structural/regex extractors on clean Markdown where needed
        base_doc = self._fallback.parse(file_path)

        figures: List[ExtractedFigure] = []
        for idx, pic in enumerate(getattr(dl_doc, "pictures", []) or []):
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

        return ParsedDocument(
            title=base_doc.title,
            authors=base_doc.authors,
            abstract=base_doc.abstract,
            page_count=base_doc.page_count,
            sections=base_doc.sections,
            raw_text=markdown or base_doc.raw_text,
            equations=base_doc.equations,
            citations=base_doc.citations,
            markdown=markdown or self._sections_to_markdown(base_doc),
            figures=figures,
            ocr_applied=bool(getattr(result, "status", "") == "PARTIAL_SUCCESS"),
        )

    @staticmethod
    def _extract_pymupdf_figures_and_ocr_flag(file_path: str) -> tuple[List[ExtractedFigure], bool]:
        figures: List[ExtractedFigure] = []
        low_text_pages = 0
        doc = fitz.open(file_path)
        try:
            total_pages = max(1, len(doc))
            for page_idx in range(len(doc)):
                page = doc[page_idx]
                if len(page.get_text().strip()) < 50:
                    low_text_pages += 1
                for img_info in page.get_images(full=True):
                    xref = img_info[0]
                    try:
                        extracted = doc.extract_image(xref)
                        raw_bytes = extracted.get("image")
                        w = int(extracted.get("width", 0))
                        h = int(extracted.get("height", 0))
                        if raw_bytes and w > 0 and h > 0:
                            figures.append(
                                ExtractedFigure(
                                    figure_number=f"Fig. {len(figures) + 1}",
                                    caption=f"Embedded figure on page {page_idx + 1}",
                                    image_bytes=raw_bytes,
                                    width_px=w,
                                    height_px=h,
                                    page_number=page_idx + 1,
                                )
                            )
                    except Exception:
                        continue
            ocr_needed = (low_text_pages / total_pages) >= 0.5
            return figures, ocr_needed
        finally:
            doc.close()

    @staticmethod
    def _sections_to_markdown(doc: ParsedDocument) -> str:
        parts = [f"# {doc.title}"]
        if doc.abstract:
            parts.append(f"## Abstract\n{doc.abstract}")
        for sec in doc.sections:
            parts.append(f"## {sec.title}\n{sec.content}")
        return "\n\n".join(parts)
