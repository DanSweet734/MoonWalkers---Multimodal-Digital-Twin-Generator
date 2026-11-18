"""Find each part's callout on a manual's exploded view (Pipeline C, owner: Kiran).

An exploded view draws the machine with a number (a callout) pointing at each part; the number is
the part's reference in the parts list. In the Grizzly T33901 manual the drawings are vector
graphics whose callouts are real text with positions: PDF p. 48 (the T33901's) prints all 151 of
its parts list's references, each once, and p. 51 the T33902's (worklog 2026-11-17). So the
callouts are read from the PDF's text, with no OCR and no image model.

Each callout's leader, the thin line from the number to its part, is a vector line too. Its far
end, where it touches the part, is the part's place on the drawing (0.4.0): on p. 48 every one of
the 151 callouts starts a line 0 to 4 pt from its number, and on p. 51 all 152 (worklog
2026-11-17).

``read_pdf_words`` and ``read_pdf_lines`` read a page's text boxes and straight lines with their
positions (pypdfium2); the rest are pure functions over them.
"""

from __future__ import annotations

import ctypes
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CALLOUT = re.compile(r"\d+(?:-\d+)?")  # a reference as a callout prints it: 63, 70-1
MIN_SHARE = 0.5  # a drawing shows at least half of the model's references
# A leader starts at most this far from its callout's box (pp. 48 and 51: 4.1 pt at most), and
# its far end is at least LEADER_MIN_REACH further away, so a line passing by is not taken.
LEADER_GAP = 6.0  # points
LEADER_MIN_REACH = 2.0  # points

Point = tuple[float, float]  # points from the page's top left
Line = tuple[Point, ...]  # a straight line or a bent one (a polyline); closed shapes end at start


@dataclass(frozen=True)
class Word:
    """One text box on a page; ``x`` and ``y`` are its centre in points from the top left."""

    text: str
    x: float
    y: float
    width: float = 0.0  # points
    height: float = 0.0


@dataclass(frozen=True)
class PageWords:
    page: int  # the PDF's page number, from 1
    width: float  # points
    height: float
    words: tuple[Word, ...]


@dataclass(frozen=True)
class Drawing:
    """The exploded view found for a model: where each of its references is called out."""

    page: int
    width: float
    height: float
    title: str | None  # the drawing's own title, e.g. "T33901 Main", when printed
    callouts: dict[str, Word]  # reference -> its callout (the first, if printed twice)
    unknown: tuple[str, ...]  # callouts that are not references in the parts list
    twice: tuple[str, ...]  # references called out more than once


WordReader = Callable[[Path], list[PageWords]]
LineReader = Callable[[Path, int], list[Line]]  # one page's lines, the page numbered from 1


def read_pdf_words(path: Path) -> list[PageWords]:
    """Each page's text boxes with their centres (pypdfium2, imported here like ``read_pages``)."""
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(path)
    try:
        pages = []
        for index in range(len(pdf)):
            page = pdf[index]
            width, height = page.get_size()
            textpage = page.get_textpage()
            words = []
            for i in range(textpage.count_rects()):
                left, bottom, right, top = textpage.get_rect(i)
                text = textpage.get_text_bounded(left, bottom, right, top).strip()
                if text:  # PDF y runs up from the bottom; ours runs down from the top
                    x, y = (left + right) / 2, height - (bottom + top) / 2
                    words.append(Word(text, x, y, right - left, top - bottom))
            pages.append(PageWords(index + 1, width, height, tuple(words)))
        return pages
    finally:
        pdf.close()


def read_pdf_lines(path: Path, page: int) -> list[Line]:
    """One page's straight lines (pypdfium2): each path's runs of straight segments, with the
    transforms of the forms they sit in applied. Curves end a run: leaders are straight."""
    import pypdfium2 as pdfium
    from pypdfium2 import raw

    pdf = pdfium.PdfDocument(path)
    try:
        if not 1 <= page <= len(pdf):
            raise IndexError(f"page {page} of {len(pdf)}")
        pdf_page = pdf[page - 1]
        height = pdf_page.get_height()
        lines: list[Line] = []

        def walk(objects: list[Any], outer: _Matrix) -> None:
            for obj in objects:
                m = raw.FS_MATRIX()
                raw.FPDFPageObj_GetMatrix(obj, m)
                inner = _then((m.a, m.b, m.c, m.d, m.e, m.f), outer)
                kind = raw.FPDFPageObj_GetType(obj)
                if kind == raw.FPDF_PAGEOBJ_FORM:
                    count = raw.FPDFFormObj_CountObjects(obj)
                    walk([raw.FPDFFormObj_GetObject(obj, i) for i in range(count)], inner)
                elif kind == raw.FPDF_PAGEOBJ_PATH:
                    lines.extend(_path_lines(raw, obj, inner, height))

        count = raw.FPDFPage_CountObjects(pdf_page.raw)
        walk([raw.FPDFPage_GetObject(pdf_page.raw, i) for i in range(count)], _IDENTITY)
        return lines
    finally:
        pdf.close()


_Matrix = tuple[float, float, float, float, float, float]  # a PDF matrix: a b c d e f
_IDENTITY: _Matrix = (1, 0, 0, 1, 0, 0)


def _then(m: _Matrix, n: _Matrix) -> _Matrix:
    """``m`` applied first, then ``n``."""
    a, b, c, d, e, f = m
    na, nb, nc, nd, ne, nf = n
    return (
        a * na + b * nc,
        a * nb + b * nd,
        c * na + d * nc,
        c * nb + d * nd,
        e * na + f * nc + ne,
        e * nb + f * nd + nf,
    )


def _path_lines(raw: Any, obj: Any, m: _Matrix, height: float) -> list[Line]:
    """A path's runs of straight segments, on the page from its top left."""
    lines: list[Line] = []
    run: list[Point] = []

    def end_run() -> None:
        if len(run) > 1:
            lines.append(tuple(run))
        run.clear()

    a, b, c, d, e, f = m
    for i in range(raw.FPDFPath_CountSegments(obj)):
        segment = raw.FPDFPath_GetPathSegment(obj, i)
        x, y = ctypes.c_float(), ctypes.c_float()
        raw.FPDFPathSegment_GetPoint(segment, x, y)
        point = (a * x.value + c * y.value + e, height - (b * x.value + d * y.value + f))
        if raw.FPDFPathSegment_GetType(segment) != raw.FPDF_SEGMENT_LINETO:
            end_run()  # a move, or a curve, starts a new run
        run.append(point)
        if raw.FPDFPathSegment_GetClose(segment) and len(run) > 1:
            run.append(run[0])
            end_run()
    end_run()
    return lines


def find_leaders(drawing: Drawing, lines: Iterable[Line]) -> dict[str, Point]:
    """Each callout's leader: the open line that starts closest to its box (within
    ``LEADER_GAP``) and leads away from it. Returns reference -> the leader's far end, where it
    touches the part. A line serves one callout only, the nearest."""
    grid: dict[tuple[int, int], list[tuple[str, Word]]] = {}  # callouts by the cells they reach
    for ref, word in drawing.callouts.items():
        reach_x, reach_y = word.width / 2 + LEADER_GAP, word.height / 2 + LEADER_GAP
        for cx in range(_cell(word.x - reach_x), _cell(word.x + reach_x) + 1):
            for cy in range(_cell(word.y - reach_y), _cell(word.y + reach_y) + 1):
                grid.setdefault((cx, cy), []).append((ref, word))
    candidates: list[tuple[float, str, int, Point]] = []
    for index, line in enumerate(lines):
        if len(line) < 2 or line[0] == line[-1]:  # a closed shape is not a leader
            continue
        for near, far in ((line[0], line[-1]), (line[-1], line[0])):
            for ref, word in grid.get((_cell(near[0]), _cell(near[1])), ()):
                gap = _distance_to_box(near, word)
                if gap <= LEADER_GAP and _distance_to_box(far, word) >= gap + LEADER_MIN_REACH:
                    candidates.append((gap, ref, index, far))
    tips: dict[str, Point] = {}
    used: set[int] = set()
    for _gap, ref, index, far in sorted(candidates, key=lambda c: c[0]):
        if ref not in tips and index not in used:
            tips[ref] = far
            used.add(index)
    return {ref: tips[ref] for ref in drawing.callouts if ref in tips}


_CELL = 20.0  # points: the grid that keeps find_leaders from trying every line on every callout


def _cell(value: float) -> int:
    return int(value // _CELL)


def _distance_to_box(point: Point, word: Word) -> float:
    dx = max(abs(point[0] - word.x) - word.width / 2, 0.0)
    dy = max(abs(point[1] - word.y) - word.height / 2, 0.0)
    return (dx * dx + dy * dy) ** 0.5


def find_drawing(
    pages: Iterable[PageWords], model: str, refs: Iterable[str], skip: Iterable[int] = ()
) -> Drawing | None:
    """The page that calls out the most of ``refs`` (at least ``MIN_SHARE`` of them), or None.

    Pages in ``skip`` (the parts lists themselves) are not drawings. When two pages call out as
    many references, as a manual's drawings for two similar models do, the one whose own title
    names ``model`` wins ("T33901 Main" on p. 48, against "T33902 Main" on p. 51).
    """
    wanted = set(refs)
    skipped = set(skip)
    best: tuple[tuple[int, int], PageWords] | None = None
    for page in pages:
        if page.page in skipped or not wanted:
            continue
        found = {w.text for w in page.words if w.text in wanted}
        if len(found) < MIN_SHARE * len(wanted):
            continue
        score = (len(found), int(_title(page, model) is not None))
        if best is None or score > best[0]:
            best = (score, page)
    if best is None:
        return None
    page = best[1]
    callouts: dict[str, Word] = {}
    twice: list[str] = []
    unknown: list[str] = []
    for word in page.words:
        if not CALLOUT.fullmatch(word.text):
            continue
        if word.text not in wanted:
            unknown.append(word.text)
        elif word.text in callouts:
            twice.append(word.text)
        else:
            callouts[word.text] = word
    return Drawing(
        page.page,
        page.width,
        page.height,
        _title(page, model),
        callouts,
        tuple(dict.fromkeys(unknown)),
        tuple(dict.fromkeys(twice)),
    )


def _title(page: PageWords, model: str) -> str | None:
    """A text box that starts with the model, as a drawing's title does ("T33901 Main"); not the
    running footer, "Model T33901/T33902 (Mfd. Since 07/23)"."""
    pattern = re.compile(rf"{re.escape(model)}(?![\w/])", re.IGNORECASE)
    return next((w.text for w in page.words if pattern.match(w.text)), None)
