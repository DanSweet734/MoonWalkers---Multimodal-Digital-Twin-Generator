"""Printed catalog values read as numbers in SI units (decision 0044).

Pipeline D keeps each value as printed: "3-1/4 in.", "15 x 25-1/2 x 39 in.", "9-5/8 - 24 in.".
A CadQuery template needs metres, so this module reads the forms catalogs print:

* a number: whole ("18"), decimal ("1.85"), fraction ("5/8") or mixed fraction ("3-1/4");
* a range: two numbers joined by a hyphen with spaces around it ("9-5/8 - 24", "0 - 45");
* a list: items joined by " x " ("15 x 25-1/2 x 39"), each one a number or a range;
* one unit at the end, from ``UNITS``, or none for a count ("4").

Anything else raises ``PrintedValueError``: a value is read, never guessed. A mixed fraction's
hyphen has no spaces around it ("3-1/4"); a range's has them ("9-5/8 - 24").

1 in = 0.0254 m exactly: NIST SP 811, Appendix B.8, "inch (in) ... meter (m) ... 2.54 E-02", in
boldface, which marks an exact factor (https://www.nist.gov/pml/special-publication-811/
nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8, accessed 2026-12-02).
Degrees become radians with ``math.radians`` (pi/180; the same page gives "1.745 329 E-02").
Masses are not read: the pound's row could not be confirmed there, and no template uses a mass.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

INCH_M = 0.0254

# Unit as printed (lower case) -> (SI unit, factor to it).
UNITS: dict[str, tuple[str, float]] = {
    "in": ("m", INCH_M),
    "in.": ("m", INCH_M),
    "inch": ("m", INCH_M),
    "inches": ("m", INCH_M),
    '"': ("m", INCH_M),
    "mm": ("m", 0.001),
    "cm": ("m", 0.01),
    "m": ("m", 1.0),
    "deg": ("rad", math.pi / 180),
    "deg.": ("rad", math.pi / 180),
    "°": ("rad", math.pi / 180),
}
COUNT = "1"  # the SI unit of a plain count

_UNIT_AT_END = re.compile(
    r"^(?P<numbers>.*?)\s*(?P<unit>"
    + "|".join(re.escape(u) for u in sorted(UNITS, key=len, reverse=True))
    + r")$",
    re.IGNORECASE,
)
_NUMBER = re.compile(
    r"^(?:(?P<whole>\d+)-(?P<num>\d+)/(?P<den>\d+)"  # 3-1/4
    r"|(?P<fnum>\d+)/(?P<fden>\d+)"  # 5/8
    r"|(?P<dec>\d+(?:\.\d+)?|\.\d+))$"  # 18, 1.85, .5
)
_LIST = re.compile(r"\s+[x×]\s+", re.IGNORECASE)
_RANGE = re.compile(r"\s+[-–]\s+|\s+to\s+", re.IGNORECASE)


class PrintedValueError(ValueError):
    """The printed text is not a form this module reads."""


@dataclass(frozen=True)
class PrintedValue:
    """A printed value in SI: each item is one number, or a range's (low, high)."""

    text: str
    items: tuple[tuple[float, ...], ...]
    unit: str  # "m", "rad" or COUNT

    def pick(self, item: int = 0, end: Literal["low", "high"] | None = None) -> float:
        """One number: the ``item``-th of a list, and a range's ``end``."""
        if not 0 <= item < len(self.items):
            raise PrintedValueError(f"{self.text!r} has {len(self.items)} item(s), not {item + 1}")
        numbers = self.items[item]
        if end is None:
            if len(numbers) != 1:
                raise PrintedValueError(f"{self.text!r} is a range here: pick its low or high end")
            return numbers[0]
        if len(numbers) != 2:
            raise PrintedValueError(f"{self.text!r} is one number here, not a range")
        return numbers[0] if end == "low" else numbers[1]


def _number(text: str) -> Fraction:
    match = _NUMBER.match(text.strip())
    if match is None:
        raise PrintedValueError(f"not a number: {text!r}")
    if match["whole"] is not None:
        if int(match["den"]) == 0:
            raise PrintedValueError(f"zero denominator: {text!r}")
        return int(match["whole"]) + Fraction(int(match["num"]), int(match["den"]))
    if match["fnum"] is not None:
        if int(match["fden"]) == 0:
            raise PrintedValueError(f"zero denominator: {text!r}")
        return Fraction(int(match["fnum"]), int(match["fden"]))
    return Fraction(match["dec"])


def read_printed(text: str) -> PrintedValue:
    """Read a printed value such as "15 x 25-1/2 x 39 in." into SI numbers."""
    stripped = text.strip()
    match = _UNIT_AT_END.match(stripped)
    if match is not None and match["numbers"]:
        numbers, (unit, factor) = match["numbers"], UNITS[match["unit"].lower()]
    else:
        numbers, unit, factor = stripped, COUNT, 1.0
    if not numbers:
        raise PrintedValueError(f"no number in {text!r}")
    items = []
    for part in _LIST.split(numbers):
        ends = _RANGE.split(part.strip())
        if len(ends) > 2:
            raise PrintedValueError(f"more than two ends in a range: {text!r}")
        items.append(tuple(float(_number(end)) * factor for end in ends))
    if unit == COUNT and any(n != int(n) for item in items for n in item):
        raise PrintedValueError(f"no unit, and not a whole count: {text!r}")
    return PrintedValue(text=text, items=tuple(items), unit=unit)
