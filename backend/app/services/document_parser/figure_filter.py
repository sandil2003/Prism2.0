import io
from typing import List, Tuple
from PIL import Image

from app.core.config import settings
from app.domain.value_objects import ExtractedFigure, ImagePayload


class FigureFilterService:
    """
    Filters decorative/tiny images and downscales key figures so multimodal LLM
    requests stay fast, high-signal, and within VRAM/token budgets.
    """

    def __init__(
        self,
        min_edge_px: int = settings.MIN_FIGURE_EDGE_PX,
        max_edge_px: int = settings.MAX_FIGURE_EDGE_PX,
        max_figures: int = settings.MAX_LLM_FIGURES,
    ) -> None:
        self._min_edge_px = min_edge_px
        self._max_edge_px = max_edge_px
        self._max_figures = max_figures

    def filter_and_resize(self, figures: List[ExtractedFigure]) -> Tuple[List[ImagePayload], List[int]]:
        """
        Return (selected ImagePayloads, indices in original figures list marked sent_to_llm).
        Drops images smaller than min_edge_px, prioritizes captioned main-body figures,
        downscales longest edge to max_edge_px, and caps at max_figures.
        """
        candidates: List[Tuple[int, int, ExtractedFigure]] = []
        for idx, fig in enumerate(figures):
            if fig.width_px < self._min_edge_px or fig.height_px < self._min_edge_px:
                continue
            # Prioritize captioned figures and earlier pages
            score = (10_000 if fig.caption.strip() else 0) + max(0, 100 - fig.page_number)
            candidates.append((score, idx, fig))

        candidates.sort(key=lambda item: (-item[0], item[1]))
        selected = candidates[: self._max_figures]

        payloads: List[ImagePayload] = []
        selected_indices: List[int] = []
        for _, orig_idx, fig in selected:
            resized_bytes, new_w, new_h = self._downscale_png(fig.image_bytes)
            payloads.append(
                ImagePayload(
                    figure_id=fig.figure_number or f"fig_{orig_idx + 1}",
                    caption=fig.caption or f"Figure from page {fig.page_number}",
                    mime_type="image/png",
                    data_bytes=resized_bytes,
                    width_px=new_w,
                    height_px=new_h,
                )
            )
            selected_indices.append(orig_idx)

        return payloads, selected_indices

    def _downscale_png(self, raw_bytes: bytes) -> Tuple[bytes, int, int]:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")
            w, h = img.size
            longest = max(w, h)
            if longest > self._max_edge_px:
                scale = self._max_edge_px / float(longest)
                w = max(1, int(w * scale))
                h = max(1, int(h * scale))
                img = img.resize((w, h), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            img.save(buf, format="PNG", optimize=True)
            return buf.getvalue(), w, h
