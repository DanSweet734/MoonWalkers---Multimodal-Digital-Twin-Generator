"""OCR for Pipeline C: EasyOCR, behind the pipeline's ``OcrReader`` slot (owner: Kiran).

EasyOCR (Apache License 2.0, https://pypi.org/project/easyocr/) is imported only when a page is
first read, so the backend loads, and the pipeline runs, without it: until it is installed, the
pipeline reports "the OCR engine is not installed" for the pages that need it.

EasyOCR gives words in boxes, not lines. ``boxes_to_text`` puts them back in reading order, one
line per printed line, so ``parts_list.parse_rows`` finds rows as it does in the text layer.
"""

from __future__ import annotations

import statistics
import threading
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from .pipeline import OcrReader
from .render import render_page_png

OCR_DPI = 300  # small print in parts lists reads better at 300 dpi than at a preview's size
LINE_TOLERANCE = 0.5  # boxes whose centres are within half a line's height share a line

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
    languages: Sequence[str] = ("en",), *, gpu: bool = False, dpi: int = OCR_DPI
) -> OcrReader:
    """An ``OcrReader`` that renders the page with pypdfium2 and reads it with EasyOCR.

    The EasyOCR model loads on the first page read, not here; EasyOCR downloads its weights to
    ``~/.EasyOCR/model`` the first time (README, https://github.com/JaidedAI/EasyOCR), so that
    first read needs the network. ``gpu=False`` runs on the CPU (the README's CPU-only mode).
    Raises ImportError while EasyOCR is not installed, which the pipeline reports as an issue.
    """
    lock = threading.Lock()
    loaded: list[Any] = []  # the easyocr.Reader, once made

    def read(path: Path, page: int) -> str:
        with lock:
            if not loaded:
                import easyocr

                loaded.append(easyocr.Reader(list(languages), gpu=gpu))
            reader = loaded[0]
        try:
            png = render_page_png(path, page, dpi=dpi)
        except IndexError as exc:  # a page number past the end: not a crash, an issue
            raise ValueError(str(exc)) from exc
        # PNG bytes keep the colour order (RGB or BGR) out of the question. readtext takes an
        # image file's bytes (checked with EasyOCR 1.7.2 on 2026-11-17, worklog of that date).
        return boxes_to_text(reader.readtext(png))

    return read
