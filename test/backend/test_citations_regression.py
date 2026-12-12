"""Regression tests for Docling-only citation extraction, persistence, re-extraction & hardening."""

from __future__ import annotations

import logging
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from types import ModuleType, SimpleNamespace

import pytest

from app.core.config import settings
from app.services.document_parser import pdf_parser
from app.services.document_parser.citation_extractor import AcademicCitationExtractor
from app.services.document_parser.docling_parser import (
    DoclingDocumentParser,
    DocumentConversionError,
)
from app.workers.dispatcher import IJobDispatcher

pytestmark = pytest.mark.regression


class _NoopDispatcher(IJobDispatcher):
    async def dispatch_analysis(self, job_id: str) -> None:
        return None

    async def dispatch_regeneration(self, *args, **kwargs) -> None:
        return None


def test_academic_citation_extractor_uncapped_numbered_and_metadata_regression():
    body = (
        "# Transformer Architecture\n\n"
        "## 1. Introduction\n"
        "Early sequence models relied on recurrence [1] and attention [2, 3]. "
        "Scaling studies [10-12] demonstrated consistent gains across benchmarks. "
        "Later work by Vaswani et al. (2017) removed recurrence entirely.\n\n"
        "## References\n"
    )
    refs = []
    for i in range(1, 31):
        if i == 1:
            refs.append(
                '[1] I. Sutskever, O. Vinyals, and Q. V. Le. "Sequence to Sequence Learning with Neural Networks." '
                "In Advances in Neural Information Processing Systems (NeurIPS), 2014. doi:10.48550/arXiv.1409.3215"
            )
        elif i == 11:
            refs.append(
                '[11] A. Vaswani, N. Shazeer, N. Parmar, J. Uszkoreit. "Attention Is All You Need." '
                "In NeurIPS, 2017. arXiv:1706.03762"
            )
        else:
            refs.append(
                f'[{i}] A. Author{i} and B. Coauthor{i}. "Scalable Method Number {i} for Deep Learning." '
                f"In ICML, {2000 + (i % 25)}. https://example.org/paper-{i}"
            )

    markdown = body + "\n".join(refs)
    extractor = AcademicCitationExtractor()
    results = extractor.extract(markdown)

    assert len(results) == 30
    assert results[0]["citation_key"] == "[1]"
    assert results[0]["authors"] == ["I. Sutskever", "O. Vinyals", "Q. V. Le"]
    assert results[0]["year"] == 2014
    assert results[0]["doi"] == "10.48550/arXiv.1409.3215"
    assert results[0]["citation_context"] is not None
    assert "recurrence [1]" in results[0]["citation_context"]

    # Range [10-12] matches [11], and arXiv ID derives URL automatically
    ref11 = results[10]
    assert ref11["citation_key"] == "[11]"
    assert ref11["url"] == "https://arxiv.org/abs/1706.03762"
    assert ref11["citation_context"] is not None
    assert "[10-12]" in ref11["citation_context"]
    assert results[29]["citation_key"] == "[30]"


def test_academic_citation_extractor_docling_bullets_and_appendix_cutoff_regression(tmp_path):
    docling_texts = [
        SimpleNamespace(label="section_header", text="1. Introduction"),
        SimpleNamespace(label="text", text="We build upon prior work [1] and recent sparse kernels [2]."),
        SimpleNamespace(label="page_header", text="Running Header 2026"),
        SimpleNamespace(label="section_header", text="7. References"),
        SimpleNamespace(
            label="list_item",
            text='[1] J. Doe and A. Smith. "First Docling Bulleted Paper." In NeurIPS, 2022.',
        ),
        SimpleNamespace(
            label="list_item",
            text='[2] K. Lee. "Second Docling Bulleted Paper." In ICLR, 2024. doi:10.1000/xyz123',
        ),
        SimpleNamespace(label="page_footer", text="14"),
        SimpleNamespace(label="section_header", text="Appendix A: Hyperparameters"),
        SimpleNamespace(label="list_item", text="[99] Not a citation — appendix hyperparameter bullet."),
    ]
    fake_doc = SimpleNamespace(
        pages={1: object(), 2: object()},
        texts=docling_texts,
        pictures=[],
        export_to_markdown=lambda: (
            "# Paper\n\n## 1. Introduction\nWe build upon prior work [1] and recent sparse kernels [2].\n\n"
            "## 7. References\n"
            '- [1] J. Doe and A. Smith. "First Docling Bulleted Paper." In NeurIPS, 2022.\n'
            '- [2] K. Lee. "Second Docling Bulleted Paper." In ICLR, 2024. doi:10.1000/xyz123\n\n'
            "## Appendix A: Hyperparameters\n- [99] Not a citation — appendix hyperparameter bullet.\n"
        ),
    )

    class _StubConverter:
        @staticmethod
        def convert(file_path: str, **kwargs):
            return SimpleNamespace(status="success", document=fake_doc, errors=[])

    pdf_path = tmp_path / "docling_bullets.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\n%%EOF\n")

    parsed = DoclingDocumentParser(converter_factory=lambda do_ocr: _StubConverter()).parse(str(pdf_path))
    assert len(parsed.citations) == 2
    assert [c["citation_key"] for c in parsed.citations] == ["[1]", "[2]"]
    assert parsed.citations[1]["doi"] == "10.1000/xyz123"


def test_academic_citation_extractor_author_year_and_page_noise_regression():
    markdown = (
        "# Vision Models\n\n"
        "## Abstract\n"
        "Short abstract.\n\n"
        "## 1. Introduction\n"
        "As shown by Dosovitskiy et al. (2021), patches suffice for vision.\n\n"
        "## Table of Contents\n"
        "References ........ 9\n\n"
        "**References**\n\n"
        "Dosovitskiy, A., Beyer, L., & Houlsby, N. (2021). An image is worth 16x16 words: trans-\n"
        "formers for image recognition at scale.\n"
        "In International Conference on Learning Representations (ICLR).\n"
        "arXiv:2010.11929 [cs.CV] 12 Oct 2020\n"
        "12\n"
        "He, K., Zhang, X., Ren, S., & Sun, J. (2016). Deep residual learning for image recognition.\n"
        "In Proceedings of CVPR, pages 770-778.\n"
        "Page 13 of 15\n"
        "Vaswani, A., Shazeer, N., & Polosukhin, I. (2017). Attention is all you need.\n"
        "In Advances in Neural Information Processing Systems.\n\n"
        "## Supplementary Material\n"
        "Additional ablations are provided here.\n"
    )
    results = AcademicCitationExtractor().extract(markdown)
    assert len(results) == 3
    assert results[0]["year"] == 2021
    assert "transformers for image recognition at scale" in results[0]["title"].lower()
    assert results[0]["authors"][0].startswith("Dosovitskiy")
    assert results[0]["citation_context"] is not None
    assert "Dosovitskiy et al. (2021)" in results[0]["citation_context"]
    assert results[1]["year"] == 2016
    assert results[2]["year"] == 2017


def test_academic_citation_extractor_acl_bare_year_title_regression():
    markdown = (
        "# RoBERTa\n\n"
        "## 1. Introduction\n"
        "Evaluated on STS (Agirre et al., 2007) and compared with Liu et al. (2019).\n\n"
        "## References\n\n"
        "Eneko Agirre, Llu'is M'arquez, and Richard Wicentowski, editors. 2007. "
        "Proceedings of the Fourth International Workshop on Semantic Evaluations (SemEval-2007).\n\n"
        "Yinhan Liu, Myle Ott, and Naman Goyal. 2019a. "
        "RoBERTa: A Robustly Optimized BERT Pretraining Approach. arXiv preprint arXiv:1907.11692.\n"
    )
    results = AcademicCitationExtractor().extract(markdown)
    assert len(results) == 2

    assert results[0]["year"] == 2007
    assert results[0]["title"] == "Proceedings of the Fourth International Workshop on Semantic Evaluations (SemEval-2007)"
    assert "Eneko Agirre" in results[0]["authors"]

    assert results[1]["year"] == 2019
    assert results[1]["title"] == "RoBERTa: A Robustly Optimized BERT Pretraining Approach"
    assert "arXiv" in (results[1]["venue"] or "")
    assert results[1]["url"] == "https://arxiv.org/abs/1907.11692"


def test_docling_parser_formula_enrichment_status_limits_locking_and_ephemeral_ocr_regression(
    tmp_path, monkeypatch, caplog
):
    assert not hasattr(pdf_parser, "PyMuPDFDocumentParser")
    assert isinstance(pdf_parser.build_document_parser(), DoclingDocumentParser)
    assert settings.DOCLING_DO_FORMULA_ENRICHMENT is True
    assert settings.DOCLING_MAX_NUM_PAGES >= 100

    # 1. Verify _build_docling_converter sets do_formula_enrichment from settings
    captured_options = []

    class _FakePdfPipelineOptions:
        def __init__(self) -> None:
            self.do_ocr = False
            self.do_table_structure = False
            self.do_formula_enrichment = False
            self.generate_picture_images = False
            self.images_scale = 1.0

    class _FakeDocumentConverter:
        def __init__(self, format_options=None) -> None:
            self.format_options = format_options

    fake_docling = ModuleType("docling")
    fake_datamodel = ModuleType("docling.datamodel")
    fake_base_models = ModuleType("docling.datamodel.base_models")
    fake_pipeline_opts = ModuleType("docling.datamodel.pipeline_options")
    fake_doc_conv = ModuleType("docling.document_converter")

    fake_base_models.InputFormat = SimpleNamespace(PDF="pdf")
    fake_pipeline_opts.PdfPipelineOptions = _FakePdfPipelineOptions
    fake_doc_conv.DocumentConverter = _FakeDocumentConverter
    fake_doc_conv.PdfFormatOption = lambda pipeline_options: captured_options.append(pipeline_options) or pipeline_options

    monkeypatch.setitem(sys.modules, "docling", fake_docling)
    monkeypatch.setitem(sys.modules, "docling.datamodel", fake_datamodel)
    monkeypatch.setitem(sys.modules, "docling.datamodel.base_models", fake_base_models)
    monkeypatch.setitem(sys.modules, "docling.datamodel.pipeline_options", fake_pipeline_opts)
    monkeypatch.setitem(sys.modules, "docling.document_converter", fake_doc_conv)

    DoclingDocumentParser._build_docling_converter(do_ocr=False)
    assert len(captured_options) == 1
    assert captured_options[0].do_formula_enrichment is True
    assert captured_options[0].do_table_structure is True

    # 2. Verify limits, ConversionStatus FAILURE/PARTIAL_SUCCESS, thread lock, and ephemeral OCR
    pdf_path = tmp_path / "sample.pdf"
    pdf_path.write_bytes(b"%PDF-1.4\n%%EOF\n")

    recorded_kwargs = []
    active_inside_convert = 0
    max_concurrent = 0
    counter_lock = threading.Lock()

    class _RecordingConverter:
        def __init__(self, status="success", markdown_text="# Title\n\n" + ("word " * 40), errors=None):
            self._status = status
            self._markdown = markdown_text
            self._errors = errors or []

        def convert(self, file_path: str, **kwargs):
            nonlocal active_inside_convert, max_concurrent
            recorded_kwargs.append(kwargs)
            with counter_lock:
                active_inside_convert += 1
                max_concurrent = max(max_concurrent, active_inside_convert)
            time.sleep(0.03)
            with counter_lock:
                active_inside_convert -= 1
            doc = (
                SimpleNamespace(
                    pages={1: object()},
                    texts=[],
                    pictures=[],
                    export_to_markdown=lambda: self._markdown,
                )
                if self._status != "failure"
                else None
            )
            return SimpleNamespace(status=self._status, document=doc, errors=self._errors)

    # FAILURE raises DocumentConversionError
    failing_parser = DoclingDocumentParser(
        converter_factory=lambda do_ocr: _RecordingConverter(status="failure", errors=["Corrupt xref"])
    )
    with pytest.raises(DocumentConversionError, match="Corrupt xref"):
        failing_parser.parse(str(pdf_path))

    # PARTIAL_SUCCESS logs warning and still returns ParsedDocument
    caplog.set_level(logging.WARNING)
    partial_parser = DoclingDocumentParser(
        converter_factory=lambda do_ocr: _RecordingConverter(status="partial_success", errors=["Page 4 timeout"])
    )
    partial_doc = partial_parser.parse(str(pdf_path))
    assert partial_doc.page_count == 1
    assert "PARTIAL_SUCCESS" in caplog.text

    # Conversion limits forwarded
    assert recorded_kwargs[0]["raises_on_error"] is False
    assert recorded_kwargs[0]["max_num_pages"] == settings.DOCLING_MAX_NUM_PAGES
    assert recorded_kwargs[0]["max_file_size"] == settings.MAX_FILE_SIZE_MB * 1024 * 1024

    # Concurrent parse calls serialized by _converter_lock
    concurrent_parser = DoclingDocumentParser(converter_factory=lambda do_ocr: _RecordingConverter())
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(concurrent_parser.parse, str(pdf_path)) for _ in range(4)]
        for fut in futures:
            fut.result()
    assert max_concurrent == 1

    # Conditional OCR uses ephemeral converter and does NOT retain _ocr_converter on class
    ocr_calls = []

    def _ocr_factory(do_ocr: bool):
        ocr_calls.append(do_ocr)
        if not do_ocr:
            return _RecordingConverter(markdown_text="tiny")
        return _RecordingConverter(markdown_text="# Scanned\n\n" + ("ocr text " * 30))

    ocr_parser = DoclingDocumentParser(converter_factory=_ocr_factory)
    ocr_doc = ocr_parser.parse(str(pdf_path))
    assert ocr_calls == [False, True]
    assert ocr_doc.ocr_applied is True
    assert not hasattr(DoclingDocumentParser, "_ocr_converter")


def test_citations_persistence_and_reextract_endpoint_regression(
    api_ctx, register_user, make_pdf_bytes, monkeypatch
):
    from app.api.dependencies import get_job_dispatcher

    client, _, _, _ = api_ctx
    _, owner_headers = register_user(email="cit_owner@prism.test")
    _, other_headers = register_user(email="cit_other@prism.test")

    client.app.dependency_overrides[get_job_dispatcher] = lambda: _NoopDispatcher()

    def _make_stub_doc(count: int):
        refs = "\n".join(
            f'[{i}] A. Researcher{i}. "Citation Paper {i}." In NeurIPS, {2000 + i}.'
            for i in range(1, count + 1)
        )
        md = (
            "# Target Paper\n\n"
            "## 1. Introduction\n"
            "We compare against [1] and [12] as well as [25].\n\n"
            "## References\n" + refs
        )
        return SimpleNamespace(
            pages={1: object(), 2: object()},
            texts=[],
            pictures=[],
            export_to_markdown=lambda: md,
        )

    def _make_parser(count: int) -> DoclingDocumentParser:
        stub = SimpleNamespace(
            convert=lambda file_path, **kwargs: SimpleNamespace(
                status="success", document=_make_stub_doc(count), errors=[]
            )
        )
        return DoclingDocumentParser(converter_factory=lambda do_ocr: stub)

    # Initial upload (18 citations)
    monkeypatch.setattr(
        "app.services.paper_service.build_document_parser",
        lambda: _make_parser(18),
    )

    up = client.post(
        "/api/v1/papers/upload",
        headers=owner_headers,
        files={"file": ("citations.pdf", make_pdf_bytes("citations regression pdf"), "application/pdf")},
    )
    assert up.status_code == 201
    paper_id = up.json()["paper_id"]

    # Initially 0 citations before pipeline/reextract runs
    before = client.get(f"/api/v1/papers/{paper_id}/citations", headers=owner_headers)
    assert before.status_code == 200
    assert before.json() == []

    # Re-extract via endpoint with 25 citations -> persists full metadata & returns numeric order
    monkeypatch.setattr(
        "app.services.paper_service.build_document_parser",
        lambda: _make_parser(25),
    )
    reextract = client.post(f"/api/v1/papers/{paper_id}/citations/reextract", headers=owner_headers)
    assert reextract.status_code == 200
    items = reextract.json()
    assert len(items) == 25
    assert [c["citation_key"] for c in items[:12]] == [f"[{i}]" for i in range(1, 13)]
    assert items[0]["authors"] == ["A. Researcher1"]
    assert items[0]["year"] == 2001
    assert "NeurIPS" in (items[0]["venue"] or "")
    assert "compare against [1]" in (items[0]["citation_context"] or "")
    assert items[24]["citation_key"] == "[25]"

    # Subsequent GET returns all 25 citations in numeric order
    fetched = client.get(f"/api/v1/papers/{paper_id}/citations", headers=owner_headers)
    assert fetched.status_code == 200
    assert len(fetched.json()) == 25
    assert fetched.json()[24]["citation_key"] == "[25]"

    # Cross-tenant isolation: another user receives 404
    other_get = client.get(f"/api/v1/papers/{paper_id}/citations", headers=other_headers)
    assert other_get.status_code == 404
    other_post = client.post(f"/api/v1/papers/{paper_id}/citations/reextract", headers=other_headers)
    assert other_post.status_code == 404
