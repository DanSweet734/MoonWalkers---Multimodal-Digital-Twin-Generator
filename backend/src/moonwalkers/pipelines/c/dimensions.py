"""Read the named dimensions on a machine layout drawing (Pipeline C, owner: Kiran).

A manufacturer's machine layout drawing prints each dimension as a small stack of text: the value
in inches, the same in millimetres, and often its name below. Haas's VF-3/SS drawing (2/23/2023)
prints "40in" / "1016mm" / "X-AXIS TRAVEL" on its p. 4, and the TM-1/TM-1P drawing (3/6/2023)
"16in" / "406mm" / "Y-Axis Travel" (worklog 2026-11-30). So the dimensions are read from the
PDF's text boxes, and each is checked: its millimetres must agree with its inches.

A dimension printed without a name means what the drawing's lines show; that is not read, so it
gives no fact.

Pure functions over ``drawings.PageWords``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .drawings import PageWords, Word
from .schematics import stack_labels

MM_PER_INCH = 25.4
MM_SLACK = 0.5  # the millimetres' own rounding, to the millimetre
# "40in", "R34.9in", "3ft", "4'-3"", "4.000±.001"" (± may come out as U+FFFD); "1016mm",
# "(101.60±0.03 mm)".
TOLERANCE = r"(?:\s*[±�]\s*\.?\d+(?:\.\d+)?)?"
INCHES = re.compile(rf"^(?P<r>R)?(?P<value>\d*\.?\d+){TOLERANCE}\s*(?:in|\")$")
FEET = re.compile(r"^(?P<feet>\d+)(?:ft|'-(?P<inches>\d+(?:\.\d+)?)\")$")
MILLIMETRES = re.compile(rf"^\(?(?P<r>R)?(?P<value>\d*\.?\d+){TOLERANCE}\s*mm\)?$")
BOTH = re.compile(r"^(?P<inches>.+?(?:in|\"))\s+(?P<mm>\(.+mm\))$")  # '7.93" (201.4 mm)'
LAYOUT_TITLE = re.compile(r"layout drawing", re.IGNORECASE)
MAX_NAME = 40  # characters: a longer line is a note, not a dimension's name
# Text below a value that is not its name: a view's caption ("Side View", HA5C) or a note
# ("NON-CUMULATIVE", VF-3 p. 7).
NOT_A_NAME = re.compile(r"\bview\b|^section\b|cumulative|^typ\.?$|^scale\b", re.IGNORECASE)


@dataclass(frozen=True)
class Dimension:
    """One dimension as printed: inches, millimetres and its name, if any."""

    inches: str  # as printed, "40in"
    mm: str  # "1016mm"
    metres: float  # from the millimetres, the more precise of the two
    name: str | None  # "X-AXIS TRAVEL"
    agrees: bool  # the millimetres agree with the inches, to their rounding
    x: float  # the stack's centre, points from the page's top left
    y: float


def is_layout_drawing(text: str) -> bool:
    """A page that calls itself a layout drawing ("Machine Layout Drawing", "HA5C Layout
    Drawing")."""
    return bool(LAYOUT_TITLE.search(text))


# "HA5C Layout Drawing" names its model; Haas's machine drawings print it on every page instead
# ("VF-3/SS", "TM-1/TM-1P").
TITLED = re.compile(
    r"^\s*(?P<model>[A-Z][A-Z0-9/-]*\d[A-Z0-9/-]*)\s+Layout Drawing\b", re.MULTILINE
)
MODEL_CODE = re.compile(r"(?<![\w/.-])[A-Z]{1,4}-?\d[A-Z0-9]*(?:[/-][A-Z0-9]+)*(?![\w/.-])")


def find_model(pages: list[tuple[int, str]]) -> tuple[str, int, str] | None:
    """The model a layout drawing is of, from its pages' text: (model, page, the text naming it).

    A title "<model> Layout Drawing" names it. Else it is the model code printed on the most of
    the drawing's pages, and at least half of them (``[INFERENCE]``: a title block repeats the
    model; other codes, a thread "UNC-2B" or a bolt "M12", are printed once)."""
    for page, text in pages:
        if m := TITLED.search(text):
            return m["model"], page, m.group(0).strip()
    seen: dict[str, list[int]] = {}
    for page, text in pages:
        for code in set(MODEL_CODE.findall(text)):
            seen.setdefault(code, []).append(page)
    if not seen:
        return None
    code, on = max(seen.items(), key=lambda item: (len(item[1]), -item[1][0]))
    if len(on) * 2 < len(pages) or (len(pages) > 1 and len(on) < 2):
        return None
    return code, on[0], code


def read_dimensions(page: PageWords) -> list[Dimension]:
    """Every inch value on ``page`` with its millimetres just below it, and the name lines below
    those, up to the next value."""
    dimensions = []
    for stack in stack_labels(_split_both(page.words)):
        lines = [w.text.strip() for w in stack]
        i = 0
        while i < len(lines) - 1:
            inches, mm = lines[i], lines[i + 1]
            if parse_inches(inches) is None or _mm(mm) is None:
                i += 1
                continue
            j = i + 2
            names = []
            while j < len(lines) and parse_inches(lines[j]) is None and _mm(lines[j]) is None:
                names.append(lines[j])
                j += 1
            name = _name(names)
            words = stack[i:j]
            dimensions.append(
                Dimension(
                    inches,
                    mm,
                    round(_mm(mm) / 1000, 6),
                    name,
                    _agree(inches, mm),
                    sum(w.x for w in words) / len(words),
                    (words[0].y + words[-1].y) / 2,
                )
            )
            i = j
    return dimensions


def _split_both(words: tuple[Word, ...]) -> list[Word]:
    """'7.93" (201.4 mm)' printed as one text box becomes two, one above the other."""
    out = []
    for w in words:
        m = BOTH.match(w.text.strip())
        if m and parse_inches(m["inches"]) is not None and _mm(m["mm"]) is not None:
            half = w.height / 2
            out.append(Word(m["inches"], w.x, w.y - half, w.width, half))
            out.append(Word(m["mm"], w.x, w.y + half, w.width, half))
        else:
            out.append(w)
    return out


def parse_inches(text: str) -> float | None:
    text = text.strip()
    if m := INCHES.match(text):
        return float(m["value"])
    if m := FEET.match(text):
        return 12 * float(m["feet"]) + float(m["inches"] or 0)
    return None


def _mm(text: str) -> float | None:
    m = MILLIMETRES.match(text.strip())
    return float(m["value"]) if m else None


def _decimals(text: str) -> int:
    m = re.search(r"\.(\d+)", text.split("±")[0].split("�")[0])
    return len(m.group(1)) if m else 0


def _agree(inches: str, mm: str) -> bool:
    """Inches times 25.4 within the inches' rounding (half their last digit) and the
    millimetres' own (``MM_SLACK``)."""
    value, metric = parse_inches(inches), _mm(mm)
    if value is None or metric is None:
        return False
    slack = 0.5 * 10 ** -_decimals(inches) * MM_PER_INCH + MM_SLACK
    return abs(value * MM_PER_INCH - metric) <= slack


def _name(lines: list[str]) -> str | None:
    """The name lines, joined, if they read as a name: letters, and not a long note."""
    names = [line.strip(" ~*") for line in lines if line.strip(" ~*")]
    named = " ".join(names)
    if not named or len(named) > MAX_NAME or not re.search(r"[A-Za-z]{2}", named):
        return None
    if NOT_A_NAME.search(named):
        return None
    return named


def fact_key(name: str, taken: set[str]) -> str:
    """``dimension_x_axis_travel`` for "X-AXIS TRAVEL"; ``_2`` and on for a name met again."""
    slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "dimension"
    base = "dimension_" + slug
    key, n = base, 1
    while key in taken:
        n += 1
        key = f"{base}_{n}"
    taken.add(key)
    return key
