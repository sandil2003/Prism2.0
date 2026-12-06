from __future__ import annotations

import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class SyntheticPdfPayload:
    """Immutable synthetic PDF payload used by upload intake load tests."""

    filename: str
    content: bytes
    size_bytes: int


class SyntheticPdfGenerator:
    """Generates unique valid PDF-1.4 payloads of configurable target size."""

    def __init__(self, default_size_mb: float = 1.0) -> None:
        self._default_size_bytes = max(1024, int(default_size_mb * 1024 * 1024))

    def build_unique_pdf(self, target_bytes: int | None = None) -> SyntheticPdfPayload:
        size = target_bytes if target_bytes is not None else self._default_size_bytes
        salt = uuid.uuid4().hex
        stream = f"BT /F1 12 Tf 72 720 Td (Prism Perf Payload {salt}) Tj ET"
        header = (
            "%PDF-1.4\n"
            f"% PrismLoadSalt: {salt}\n"
            "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
            "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
            "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R >> endobj\n"
            f"4 0 obj << /Length {len(stream)} >> stream\n{stream}\nendstream\nendobj\n"
        ).encode("utf-8")
        trailer = b"\ntrailer << /Root 1 0 R >>\n%%EOF\n"

        if size > len(header) + len(trailer) + 4:
            pad_len = size - len(header) - len(trailer) - 2
            payload = header + b"%" + (b"0" * pad_len) + b"\n" + trailer
        else:
            payload = header + trailer

        return SyntheticPdfPayload(
            filename=f"perf_{salt[:10]}.pdf",
            content=payload,
            size_bytes=len(payload),
        )
