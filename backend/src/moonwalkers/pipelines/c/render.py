"""PDF pages as PNG images, for the demo's previews and for OCR (Pipeline C).

pypdfium2 renders, and a minimal PNG writer encodes, so no image library (Pillow) is needed.
"""

from __future__ import annotations

import struct
import threading
import zlib
from pathlib import Path
from typing import Any

PREVIEW_WIDTH = 900  # pixels
CALLOUT_DPI = 144  # a drawing's small callouts read well at twice a screen's 72
CALLOUT_SIZE = (720, 520)  # pixels around a callout: enough to see the part it points at
RING_RADIUS_PT = 9  # points: the smallest ring, around a one- to three-digit callout
RING_MARGIN_PT = 3  # points of space between a callout's ends and its ring
RING_COLOUR = (220, 38, 38)  # red: the callout
TIP_COLOUR = (22, 163, 74)  # green: where the callout's line touches its part
TIP_RADIUS_PT = 5
PDF_POINTS_PER_INCH = 72  # a PDF page's size is in points
# pdfium is not thread-safe, and FastAPI serves previews on several threads at once.
_PDFIUM_LOCK = threading.Lock()


def render_page_png(
    path: Path, page: int, width: int = PREVIEW_WIDTH, *, dpi: float | None = None
) -> bytes:
    """One PDF page (numbered from 1) as PNG bytes, ``width`` pixels wide, or at ``dpi`` dots per
    inch when given (OCR reads small print better at 300 than at a preview's width)."""
    pixels, _scale = render_page_pixels(path, page, width, dpi=dpi)
    return encode_png(pixels.tobytes(), pixels.shape[1], pixels.shape[0])


def render_page_pixels(
    path: Path, page: int, width: int = PREVIEW_WIDTH, *, dpi: float | None = None
) -> tuple[Any, float]:
    """One PDF page as an RGB array (height x width x 3), and the pixels per point it used."""
    import pypdfium2 as pdfium

    with _PDFIUM_LOCK:
        pdf = pdfium.PdfDocument(path)
        try:
            if not 1 <= page <= len(pdf):
                raise IndexError(f"page {page} of {len(pdf)}")
            pdf_page = pdf[page - 1]
            scale = dpi / PDF_POINTS_PER_INCH if dpi else width / pdf_page.get_width()
            bitmap = pdf_page.render(scale=scale, rev_byteorder=True)  # RGB(A) byte order
            pixels = bitmap.to_numpy()[:, :, :3].copy()
        finally:
            pdf.close()
    return pixels, scale


def callout_png(
    path: Path,
    page: int,
    x: float,
    y: float,
    *,
    text_width: float = 0.0,
    tip: tuple[float, float] | None = None,
    dpi: float = CALLOUT_DPI,
    size: tuple[int, int] = CALLOUT_SIZE,
) -> bytes:
    """The part of a drawing around a callout, the callout ringed in red. ``x`` and ``y`` are
    the callout's centre in points from the page's top left, and ``text_width`` its width
    (``drawings.Word``): the ring grows to fit a wide callout such as "70-14". ``tip``, where
    the callout's line touches its part, is ringed in green."""
    pixels, scale = render_page_pixels(path, page, dpi=dpi)
    cx, cy = round(x * scale), round(y * scale)
    radius_pt = max(RING_RADIUS_PT, text_width / 2 + RING_MARGIN_PT)
    thickness = max(2, round(scale))
    ring(pixels, cx, cy, radius=round(radius_pt * scale), thickness=thickness)
    if tip is not None:
        tx, ty = round(tip[0] * scale), round(tip[1] * scale)
        ring(pixels, tx, ty, round(TIP_RADIUS_PT * scale), thickness, colour=TIP_COLOUR)
        cx, cy = (cx + tx) // 2, (cy + ty) // 2  # both in view
    window = crop(pixels, cx, cy, *size)
    return encode_png(window.tobytes(), window.shape[1], window.shape[0])


def ring(
    pixels: Any,
    cx: int,
    cy: int,
    radius: int,
    thickness: int = 3,
    colour: tuple[int, int, int] = RING_COLOUR,
) -> None:
    """Draw a ring on ``pixels`` (in place), centred on (cx, cy), clipped to the image."""
    import numpy as np

    height, width = pixels.shape[:2]
    ys, xs = np.ogrid[:height, :width]
    distance = np.sqrt((xs - cx) ** 2 + (ys - cy) ** 2)
    pixels[np.abs(distance - radius) <= thickness / 2] = colour


def crop(pixels: Any, cx: int, cy: int, width: int, height: int) -> Any:
    """A ``width`` x ``height`` window of ``pixels`` centred on (cx, cy), kept inside the image
    (smaller only when the image is)."""
    rows, cols = pixels.shape[:2]
    width, height = min(width, cols), min(height, rows)
    left = min(max(cx - width // 2, 0), cols - width)
    top = min(max(cy - height // 2, 0), rows - height)
    return pixels[top : top + height, left : left + width].copy()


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
