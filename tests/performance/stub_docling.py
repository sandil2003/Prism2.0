from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from PIL import Image


class DeterministicDoclingConverter:
    """In-memory Docling DocumentConverter stub for deterministic mock-mode QA and benchmarks."""

    def __init__(self, do_ocr: bool = False) -> None:
        self._do_ocr = do_ocr

    def convert(self, file_path: str) -> SimpleNamespace:
        stem = Path(file_path).stem.replace("_", " ").strip() or "Synthetic Research Paper"
        pic_img = Image.new("RGB", (400, 300), color=(36, 143, 173))
        fake_pic = SimpleNamespace(
            get_image=lambda _doc: pic_img,
            caption_text=lambda _doc: "Figure 1: System Architecture Overview",
            prov=[SimpleNamespace(page_no=2)],
        )
        markdown = (
            f"# {stem}\n"
            "QA Researcher, Prism Author\n\n"
            "## Abstract\n"
            "We investigate structured attention mechanisms for academic comprehension.\n\n"
            "## 1. Introduction\n"
            "Dense academic papers benefit from calibrated multi-section comprehension guides.\n\n"
            "## 2. Methodology\n"
            "Scaled dot-product attention computes weighted representations: "
            "$$\\text{Attention}(Q, K, V) = \\text{softmax}\\left(\\frac{QK^T}{\\sqrt{d_k}}\\right)V$$\n\n"
            "## 3. Experimental Results\n"
            "Empirical evaluation shows consistent improvements across standard benchmarks.\n\n"
            "## 4. Limitations & Future Work\n"
            "Future work explores long-context sparse attention and automated verification.\n\n"
            "## References\n"
            "[1] Vaswani et al. \"Attention Is All You Need.\" NeurIPS 2017.\n"
        )
        dl_doc = SimpleNamespace(
            export_to_markdown=lambda: markdown,
            pages={1: {}, 2: {}},
            pictures=[fake_pic],
            texts=[
                SimpleNamespace(
                    label="formula",
                    text=r"\text{Attention}(Q, K, V) = \text{softmax}(QK^T / \sqrt{d_k})V",
                    prov=[SimpleNamespace(page_no=2)],
                )
            ],
        )
        return SimpleNamespace(document=dl_doc)


class DeterministicDoclingFactory:
    """Factory creating DeterministicDoclingConverter instances compatible with DoclingDocumentParser."""

    @staticmethod
    def create(do_ocr: bool = False) -> DeterministicDoclingConverter:
        return DeterministicDoclingConverter(do_ocr=do_ocr)
