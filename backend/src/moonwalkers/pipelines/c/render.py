"""PDF pages as PNG images, for the demo's previews and for OCR (Pipeline C).

pypdfium2 renders, and a minimal PNG writer encodes, so no image library (Pillow) is needed.
"""

from __future__ import annotations

import struct
import threading
import zlib
from pathlib import Path

PREVIEW_WIDTH = 900  # pixels
PDF_POINTS_PER_INCH = 72  # a PDF page's size is in points
# pdfium is not thread-safe, and FastAPI serves previews on several threads at once.
_PDFIUM_LOCK = threading.Lock()


def render_page_png(
    path: Path, page: int, width: int = PREVIEW_WIDTH, *, dpi: float | None = None
) -> bytes:
    """One PDF page (numbered from 1) as PNG bytes, ``width`` pixels wide, or at ``dpi`` dots per
    inch when given (OCR reads small print better at 300 than at a preview's width)."""
    import pypdfium2 as pdfium

    with _PDFIUM_LOCK:
        pdf = pdfium.PdfDocument(path)
        try:
            if not 1 <= page <= len(pdf):
                raise IndexError(f"page {page} of {len(pdf)}")
            pdf_page = pdf[page - 1]
            scale = dpi / PDF_POINTS_PER_INCH if dpi else width / pdf_page.get_width()
            bitmap = pdf_page.render(scale=scale, rev_byteorder=True)  # RGB(A) byte order
            pixels = bitmap.to_numpy().copy()
        finally:
            pdf.close()
    return encode_png(pixels[:, :, :3].tobytes(), pixels.shape[1], pixels.shape[0])


def encode_png(rgb: bytes, width: int, height: int) -> bytes:
    """A minimal 8-bit RGB PNG (no Pillow needed)."""
    stride = width * 3
    raw = b"".join(b"\x00" + rgb[y * stride : (y + 1) * stride] for y in range(height))

    def chunk(kind: bytes, data: bytes) -> bytes:
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw, 6))
        + chunk(b"IEND", b"")
    )
