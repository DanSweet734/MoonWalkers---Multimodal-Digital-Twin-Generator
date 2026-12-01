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

A dashed box around several callouts draws a sub-assembly, and a dashed line joins the box to
its parent's callout (0.5.0): on p. 48, four boxes, around 70-1 to 70-14, 84-1 to 84-5, 33-1 and
33-2, and 99-1 and 99-2, and the same four on p. 51 (worklog 2026-11-30).

``read_pdf_words`` reads a page's text boxes, and ``read_pdf_lines`` and ``read_pdf_dashed_lines``
its solid and dashed straight lines, with their positions (pypdfium2); the rest are pure
functions over them.
"""

from __future__ import annotations

import ctypes
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from typing import Any

# A reference as a callout prints it: 63, 70-1. Short, so a phone number on the page
# ("523-4777", read by OCR on p. 48) is not one.
CALLOUT = re.compile(r"\d{1,4}(?:-\d{1,3})?")
MIN_SHARE = 0.5  # a drawing shows at least half of the model's references
# A leader starts at most this far from its callout's box (pp. 48 and 51: 4.1 pt at most), and
# its far end is at least LEADER_MIN_REACH further away, so a line passing by is not taken.
LEADER_GAP = 6.0  # points
LEADER_MIN_REACH = 2.0  # points
MIN_BOX = 20.0  # points: a dashed box is at least this wide and tall; shorter dashes are lines
# A box's line to its parent: dashed, or drawn as short solid dashes in a row (p. 48's 99). It
# starts within CONNECTOR_START of the box and ends within CONNECTOR_END of the parent's callout
# (p. 51's 99: 5.8 and 7.9 pt; worklog 2026-11-30).
CONNECTOR_START = 8.0  # points
CONNECTOR_END = 10.0  # points
DASH_MAX = 6.0  # points: a solid piece this short may be one dash of a line
DASH_GAP = 4.0  # points between two dashes of one line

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


@dataclass(frozen=True)
class Group:
    """A sub-assembly on the exploded view: the callouts a dashed box encloses, and the callout
    the box's dashed line leads to (its parent, when one is found)."""

    page: int
    members: tuple[str, ...]  # references, in the order printed
    box: tuple[float, float, float, float]  # left, top, right, bottom, in points
    parent: str | None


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
    """One page's solid straight lines (pypdfium2): each path's runs of straight segments, with
    the transforms of the forms they sit in applied. Curves end a run: leaders are straight."""
    return _read_lines(path, page, dashed=False)


def read_pdf_dashed_lines(path: Path, page: int) -> list[Line]:
    """One page's dashed straight lines: sub-assemblies' boxes and the lines from them."""
    return _read_lines(path, page, dashed=True)


def _read_lines(path: Path, page: int, *, dashed: bool) -> list[Line]:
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
                elif kind == raw.FPDF_PAGEOBJ_PATH and (
                    (raw.FPDFPageObj_GetDashCount(obj) > 0) == dashed
                ):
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


def find_groups(
    drawing: Drawing, dashed: Iterable[Line], solid: Iterable[Line] = ()
) -> list[Group]:
    """The sub-assemblies on ``drawing``: each dashed box (at least ``MIN_BOX`` each way) around
    two or more callouts, with the callout its dashed line leads to. ``solid``, the page's solid
    lines, may hold that line drawn as short dashes. A box with fewer callouts is not a group."""
    dashed = list(dashed)
    pieces = [ln for ln in dashed if not _is_box(ln)] + [
        ln for ln in solid if len(ln) == 2 and _length(ln) <= DASH_MAX
    ]
    groups = []
    for line in dashed:
        left, top, right, bottom = _bounds(line)
        if right - left < MIN_BOX or bottom - top < MIN_BOX:
            continue
        box = (left, top, right, bottom)
        members = tuple(
            ref
            for ref, word in drawing.callouts.items()
            if left <= word.x <= right and top <= word.y <= bottom
        )
        if len(members) >= 2:  # one callout in a box is not a group
            groups.append(Group(drawing.page, members, box, _parent(drawing, box, pieces, members)))
    return groups


def _is_box(line: Line) -> bool:
    left, top, right, bottom = _bounds(line)
    return right - left >= MIN_BOX and bottom - top >= MIN_BOX


def _length(line: Line) -> float:
    return sum(((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5 for a, b in pairwise(line))


def _bounds(line: Line) -> tuple[float, float, float, float]:
    xs, ys = [p[0] for p in line], [p[1] for p in line]
    return min(xs), min(ys), max(xs), max(ys)


def _parent(
    drawing: Drawing,
    box: tuple[float, float, float, float],
    pieces: list[Line],
    members: tuple[str, ...],
) -> str | None:
    """The callout, not in the box, nearest the far end of a line of ``pieces`` that starts at
    the box (within ``CONNECTOR_START``) and leads away from it, within ``CONNECTOR_END``."""
    best: tuple[float, str] | None = None
    for line in pieces:
        for near, far in ((line[0], line[-1]), (line[-1], line[0])):
            start = _border_distance(near, box)
            if start > CONNECTOR_START or _border_distance(far, box) <= start:
                continue
            end = _follow(near, far, pieces)
            for ref, word in drawing.callouts.items():
                gap = _distance_to_box(end, word)
                if ref not in members and gap <= CONNECTOR_END and (best is None or gap < best[0]):
                    best = (gap, ref)
    return best[1] if best else None


def _follow(start: Point, end: Point, pieces: list[Line]) -> Point:
    """The end of the dashed line ``start``-``end`` once the dashes in a row after it are
    joined: each next piece lies along the same direction, within ``DASH_GAP``."""
    length = ((end[0] - start[0]) ** 2 + (end[1] - start[1]) ** 2) ** 0.5
    if length == 0:
        return end
    ux, uy = (end[0] - start[0]) / length, (end[1] - start[1]) / length
    moved = True
    while moved:
        moved = False
        for line in pieces:
            for near, far in ((line[0], line[-1]), (line[-1], line[0])):
                ahead = (near[0] - end[0]) * ux + (near[1] - end[1]) * uy
                aside = abs((near[0] - end[0]) * uy - (near[1] - end[1]) * ux)
                beyond = (far[0] - end[0]) * ux + (far[1] - end[1]) * uy
                if 0 <= ahead <= DASH_GAP and aside <= 1.0 and beyond > ahead:
                    end, moved = far, True
    return end


def _border_distance(point: Point, box: tuple[float, float, float, float]) -> float:
    """How far ``point`` is from the nearest side of ``box``, inside or out."""
    left, top, right, bottom = box
    x, y = point
    if left <= x <= right and top <= y <= bottom:
        return min(x - left, right - x, y - top, bottom - y)
    dx = max(left - x, 0.0, x - right)
    dy = max(top - y, 0.0, y - bottom)
    return (dx * dx + dy * dy) ** 0.5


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
