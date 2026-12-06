import io
from typing import List, Tuple
from PIL import Image, features

from app.core.config import settings
from app.domain.value_objects import ExtractedFigure, ImagePayload


class FigureFilterService:
    """
    Filters decorative/tiny images and downscales/compresses key figures to WebP/JPEG
    so multimodal LLM payloads and disk storage stay lean and within VRAM/token budgets.
    """

    _FORMAT_META = {
        "WEBP": ("image/webp", ".webp"),
        "JPEG": ("image/jpeg", ".jpg"),
        "PNG": ("image/png", ".png"),
    }

    def __init__(
        self,
        min_edge_px: int = settings.MIN_FIGURE_EDGE_PX,
        max_edge_px: int = settings.MAX_FIGURE_EDGE_PX,
        max_figures: int = settings.MAX_LLM_FIGURES,
        output_format: str = settings.FIGURE_STORAGE_FORMAT,
        quality: int = settings.FIGURE_IMAGE_QUALITY,
    ) -> None:
        self._min_edge_px = min_edge_px
        self._max_edge_px = max_edge_px
        self._max_figures = max_figures
        fmt = (output_format or "WEBP").upper()
        if fmt == "WEBP" and not features.check("webp"):
            fmt = "JPEG"
        self._output_format = fmt if fmt in self._FORMAT_META else "WEBP"
        self._quality = max(30, min(95, quality))

    @property
    def mime_type(self) -> str:
        return self._FORMAT_META[self._output_format][0]

    @property
    def file_extension(self) -> str:
        return self._FORMAT_META[self._output_format][1]

    def filter_and_resize(self, figures: List[ExtractedFigure]) -> Tuple[List[ImagePayload], List[int]]:
        """
        Return (selected ImagePayloads, indices in original figures list marked sent_to_llm).
        Drops images smaller than min_edge_px, prioritizes captioned main-body figures,
        downscales longest edge to max_edge_px, encodes to WebP/JPEG, and caps at max_figures.
        """
        candidates: List[Tuple[int, int, ExtractedFigure]] = []
        for idx, fig in enumerate(figures):
            if fig.width_px < self._min_edge_px or fig.height_px < self._min_edge_px:
                continue
            score = (10_000 if fig.caption.strip() else 0) + max(0, 100 - fig.page_number)
            candidates.append((score, idx, fig))

        candidates.sort(key=lambda item: (-item[0], item[1]))
        selected = candidates[: self._max_figures]

        payloads: List[ImagePayload] = []
        selected_indices: List[int] = []
        for _, orig_idx, fig in selected:
            resized_bytes, new_w, new_h = self._downscale_and_encode(fig.image_bytes)
            payloads.append(
                ImagePayload(
                    figure_id=fig.figure_number or f"fig_{orig_idx + 1}",
                    caption=fig.caption or f"Figure from page {fig.page_number}",
                    mime_type=self.mime_type,
                    data_bytes=resized_bytes,
                    width_px=new_w,
                    height_px=new_h,
                )
            )
            selected_indices.append(orig_idx)

        return payloads, selected_indices

    def compress_for_storage(self, raw_bytes: bytes) -> Tuple[bytes, int, int, str, str]:
        """Downscale and encode any figure for compact disk storage: (bytes, w, h, ext, mime)."""
        encoded, new_w, new_h = self._downscale_and_encode(raw_bytes)
        return encoded, new_w, new_h, self.file_extension, self.mime_type

    def _downscale_and_encode(self, raw_bytes: bytes) -> Tuple[bytes, int, int]:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            if self._output_format == "JPEG":
                if img.mode != "RGB":
                    img = img.convert("RGB")
            elif img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")

            w, h = img.size
            longest = max(w, h)
            if longest > self._max_edge_px:
                scale = self._max_edge_px / float(longest)
                w = max(1, int(w * scale))
                h = max(1, int(h * scale))
                img = img.resize((w, h), Image.Resampling.LANCZOS)

            buf = io.BytesIO()
            if self._output_format == "WEBP":
                img.save(buf, format="WEBP", quality=self._quality, method=4)
            elif self._output_format == "JPEG":
                img.save(buf, format="JPEG", quality=self._quality, optimize=True)
            else:
                img.save(buf, format="PNG", optimize=True)
            return buf.getvalue(), w, h
