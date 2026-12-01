"""OCR for Pipeline C: EasyOCR, behind the pipeline's ``OcrReader`` slot (owner: Kiran).

EasyOCR (Apache License 2.0, https://pypi.org/project/easyocr/) is imported only when a page is
first read, so the backend loads, and the pipeline runs, without it: until it is installed, the
pipeline reports "the OCR engine is not installed" for the pages that need it.

EasyOCR gives words in boxes, not lines. ``boxes_to_text`` puts them back in reading order, one
line per printed line, so ``parts_list.parse_rows`` finds rows as it does in the text layer.

``easyocr_words`` keeps the boxes instead, as ``drawings.PageWords``, so a scanned exploded view's
callouts can be found by their positions (0.7.0). On the T33901 manual's p. 48 rendered as a
picture, EasyOCR read 141 of its 151 callouts where they are printed, and no wrong one, with
``DRAWING_SETTINGS`` (worklog 2026-11-30).
"""

from __future__ import annotations

import statistics
import threading
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .drawings import PageWords, Word
from .pipeline import OcrReader, OcrWordReader
from .render import encode_png, render_page_pixels, render_page_png

OCR_DPI = 300  # small print in parts lists reads better at 300 dpi than at a preview's size
LINE_TOLERANCE = 0.5  # boxes whose centres are within half a line's height share a line
# For a drawing's callouts (measured on p. 48, worklog 2026-11-30): width_ths 0.1 keeps two
# callouts side by side apart ("36" and "35", read as "3635" at EasyOCR's 0.5), and the lower
# thresholds keep faint ones (141 of 151 right and none wrong, against 139 and 2 wrong).
DRAWING_SETTINGS: dict[str, float] = {"width_ths": 0.1, "low_text": 0.3, "text_threshold": 0.5}

Point = Sequence[float]  # (x, y), y down
Box = tuple[Sequence[Point], str, float]  # EasyOCR's readtext item: corners, text, confidence


def boxes_to_text(boxes: Sequence[Box]) -> str:
    """Words in boxes -> lines of text, top to bottom and each left to right, joined by CRLF
    as pypdfium2 joins the text layer's lines."""
    words = []
    for corners, text, _confidence in boxes:
        if not text.strip():
            continue
        ys = [p[1] for p in corners]
        words.append((min(p[0] for p in corners), (min(ys) + max(ys)) / 2, max(ys) - min(ys), text))
    if not words:
        return ""
    tolerance = LINE_TOLERANCE * statistics.median(w[2] for w in words)
    lines: list[list[tuple[float, float, float, str]]] = []
    for word in sorted(words, key=lambda w: w[1]):
        line = lines[-1] if lines else None
        if line is not None and word[1] - statistics.fmean(w[1] for w in line) <= tolerance:
            line.append(word)
        else:
            lines.append([word])
    return "\r\n".join(" ".join(w[3].strip() for w in sorted(line)) for line in lines)


def easyocr_reader(
    languages: Sequence[str] = ("en",),
    *,
    gpu: bool = False,
    dpi: int = OCR_DPI,
    engine: EasyOcrEngine | None = None,
) -> OcrReader:
    """An ``OcrReader`` that renders the page with pypdfium2 and reads it with EasyOCR.

    The EasyOCR model loads on the first page read, not here; EasyOCR downloads its weights to
    ``~/.EasyOCR/model`` the first time (README, https://github.com/JaidedAI/EasyOCR), so that
    first read needs the network. ``gpu=False`` runs on the CPU (the README's CPU-only mode).
    Raises ImportError while EasyOCR is not installed, which the pipeline reports as an issue.
    """
    engine = engine or EasyOcrEngine(languages, gpu=gpu)

    def read(path: Path, page: int) -> str:
        reader = engine.get()
        try:
            png = render_page_png(path, page, dpi=dpi)
        except IndexError as exc:  # a page number past the end: not a crash, an issue
            raise ValueError(str(exc)) from exc
        # PNG bytes keep the colour order (RGB or BGR) out of the question. readtext takes an
        # image file's bytes (checked with EasyOCR 1.7.2 on 2026-11-17, worklog of that date).
        return boxes_to_text(reader.readtext(png))

    return read


def easyocr_words(
    languages: Sequence[str] = ("en",),
    *,
    gpu: bool = False,
    dpi: int = OCR_DPI,
    engine: EasyOcrEngine | None = None,
) -> OcrWordReader:
    """An ``OcrWordReader``: one page rendered and read by EasyOCR, as words with their boxes in
    points from the page's top left, like ``drawings.read_pdf_words``. Given the same
    ``engine`` as ``easyocr_reader``, it shares its model."""
    engine = engine or EasyOcrEngine(languages, gpu=gpu)

    def read(path: Path, page: int) -> PageWords:
        reader = engine.get()
        try:
            pixels, scale = render_page_pixels(path, page, dpi=dpi)
        except IndexError as exc:
            raise ValueError(str(exc)) from exc
        height, width = pixels.shape[:2]
        png = encode_png(pixels.tobytes(), width, height)
        return boxes_to_words(reader.readtext(png, **DRAWING_SETTINGS), page, scale, width, height)

    return read


def boxes_to_words(
    boxes: Sequence[Box], page: int, scale: float, width_px: int, height_px: int
) -> PageWords:
    """EasyOCR's boxes, in pixels at ``scale`` pixels a point, as a page's words in points."""
    words = []
    for corners, text, _confidence in boxes:
        if not text.strip():
            continue
        xs, ys = [p[0] for p in corners], [p[1] for p in corners]
        words.append(
            Word(
                text.strip(),
                (min(xs) + max(xs)) / 2 / scale,
                (min(ys) + max(ys)) / 2 / scale,
                (max(xs) - min(xs)) / scale,
                (max(ys) - min(ys)) / scale,
            )
        )
    return PageWords(page, width_px / scale, height_px / scale, tuple(words))


class EasyOcrEngine:
    """EasyOCR's model, loaded on first use and shared by the readers given it, so a pipeline
    that reads both text and words loads it once."""

    def __init__(self, languages: Sequence[str] = ("en",), *, gpu: bool = False) -> None:
        self.languages, self.gpu = list(languages), gpu
        self._lock = threading.Lock()
        self._reader: Any = None

    def get(self) -> Any:
        with self._lock:
            if self._reader is None:
                import easyocr

                self._reader = easyocr.Reader(self.languages, gpu=self.gpu)
            return self._reader
