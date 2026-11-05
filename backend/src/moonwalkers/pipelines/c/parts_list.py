"""Read a manual's parts lists from page text: pure functions, no PDF library (Pipeline C).

A parts-list page, as in Grizzly's manuals (T33901 manual, PDF pp. 49-50), has a header row
``REF PART # DESCRIPTION``, rows such as ``63 PT33901063 QUILL`` (two columns side by side, so
two rows can share a line), and a title such as ``T33901 Main Parts List`` or ``... (Cont.)``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

HEADER = re.compile(r"REF\s+PART\s*#\s+DESCRIPTION", re.IGNORECASE)
TITLE = re.compile(
    r"^\s*(?P<model>[A-Z0-9][A-Z0-9-]*\d[A-Z0-9-]*)\s+(?P<name>.*?)\s*Parts List"
    r"(?P<cont>\s*\(Cont\.\))?\s*$",
    re.MULTILINE,
)
# A row starts with a reference (63, 70-1) followed by a part number (PT33901063, PT33901070-1).
ROW_START = re.compile(
    r"(?:^|(?<=\s))(?P<ref>\d+(?:-\d+)?)\s+(?P<part>[A-Z]{1,4}\d{3,}(?:-\d+)?)\s+"
)
COPYRIGHT = re.compile(
    r"COPYRIGHT\b.*?\bBY\s+(?P<name>.+?)(?:,\s*REVISED\b.*)?$", re.IGNORECASE | re.MULTILINE
)


@dataclass(frozen=True)
class PartsRow:
    ref: str  # as printed, e.g. "70-1"
    part_number: str  # e.g. "PT33901070-1"
    description: str  # e.g. "HEX NUT M4-.7"

    @property
    def text(self) -> str:
        """The row as printed, with its spacing collapsed."""
        return f"{self.ref} {self.part_number} {self.description}"


@dataclass(frozen=True)
class PartsListPage:
    model: str  # e.g. "T33901"
    title: str  # e.g. "T33901 Main Parts List (Cont.)"
    rows: list[PartsRow]


def read_parts_list_page(text: str) -> PartsListPage | None:
    """The page's titled parts list, or None if the page has no parts table or no title."""
    if not HEADER.search(text):
        return None
    title = TITLE.search(text)
    if title is None:
        return None
    body = text[HEADER.search(text).end() : title.start()]
    return PartsListPage(
        model=title["model"], title=" ".join(title.group(0).split()), rows=parse_rows(body)
    )


def has_untitled_parts_table(text: str) -> bool:
    """A parts table without a "... Parts List" title, such as a labels page (T33901 p. 54)."""
    return bool(HEADER.search(text)) and TITLE.search(text) is None


def parse_rows(text: str) -> list[PartsRow]:
    """Every ``REF PART# DESCRIPTION`` row in ``text``, in reading order, lines joined."""
    flat = " ".join(text.split())
    starts = list(ROW_START.finditer(flat))
    rows = []
    for here, after in zip(starts, [*starts[1:], None], strict=True):
        end = after.start() if after else len(flat)
        description = flat[here.end() : end].strip()
        if description:
            rows.append(PartsRow(here["ref"], here["part"], description))
    return rows


def find_manufacturer(text: str) -> tuple[str, str] | None:
    """The copyright holder (as printed) and the line that names it, e.g. from a cover page."""
    match = COPYRIGHT.search(text)
    if match is None:
        return None
    return match["name"].strip().rstrip(","), " ".join(match.group(0).split())


def fact_key(ref: str) -> str:
    """The snake_case fact key for a row: ``63`` -> ``part_63``, ``70-1`` -> ``part_70_1``."""
    return "part_" + ref.replace("-", "_")
