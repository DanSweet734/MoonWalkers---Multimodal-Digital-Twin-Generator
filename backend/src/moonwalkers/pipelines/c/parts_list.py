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
    r"(?P<cont>\s*\(Cont\W?\))?\s*$",  # OCR may read "(Cont.)" as "(Cont:)"
    re.MULTILINE,
)
# A row starts with a reference (63, 70-1) followed by a part number (PT33901063, PT33901070-1).
ROW_START = re.compile(
    r"(?:^|(?<=\s))(?P<ref>\d+(?:-\d+)?)\s+(?P<part>[A-Z]{1,4}\d{3,}(?:-\d+)?)\s+"
)
COPYRIGHT = re.compile(
    r"COPYRIGHT\b.*?\bBY\s+(?P<name>.+?)(?:,\s*REVISED\b.*)?$", re.IGNORECASE | re.MULTILINE
)
# A part number as the rows print it, standing alone (PT33901063, PT33901070-1).
PART_NUMBER = re.compile(r"(?<![\w-])[A-Z]{1,4}\d{3,}(?:-\d+)?(?![\w-])")
# Words that head a parts table in other layouts, e.g. "ITEM  PART NO.  DESCRIPTION  QTY".
TABLE_WORD = re.compile(
    r"\bPART\s*(?:NO\b\.?|NUMBER\b|#)|\bP/N\b|\bITEM\b|\bQTY\b|\bQUANTITY\b|\bDESCRIPTION\b",
    re.IGNORECASE,
)
# A code that looks like a part number in any layout: 5+ characters with a digit, and a capital
# letter or a dash (SB1365, 20-0123, LED-5V700), so years and page numbers are not counted.
CODE = re.compile(
    r"(?<![\w-])(?=[A-Z0-9-]{5,}(?![\w-]))(?=[A-Z0-9-]*\d)(?=[A-Z0-9-]*[A-Z-])"
    r"[A-Z0-9]+(?:-[A-Z0-9]+)*(?![\w-])"
)
MIN_TEXT_CHARS = 40  # fewer printed characters than this, and a page is probably a picture
MIN_TABLE_WORDS = 2  # on one line: a table's header row
MIN_CODES = 5  # different part-number-like codes on the page
# A letter OCR confuses with a digit (O, o, I, l) touching a digit: "M1o-1.5" for "M10-1.5",
# "LDBXQO3B" for "LDBXQ03B". On the T33901 manual's pp. 49-50 it caught 6 of OCR's 18 wrong rows
# and none of its 131 right ones, and it never matches the text layer (worklog 2026-11-17).
OCR_SUSPECT = re.compile(r"\S*(?:(?<=\d)[OoIl]|[OoIl](?=\d))\S*")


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
    # Part numbers printed between the header and the title, counted apart from the rows, so a
    # row the reader missed shows as a difference. None when not counted.
    printed_part_numbers: int | None = None


def read_parts_list_page(text: str) -> PartsListPage | None:
    """The page's titled parts list, or None if the page has no parts table or no title.

    The rows run from the header to the title, as pypdfium2 reads the text layer (the title comes
    last). OCR reads top to bottom, so the title, printed above the table, comes first; then the
    rows run from the header to the last line that starts a row, which leaves out the footer
    ("Model T33901/T33902 ... BUY PARTS ONLINE AT GRIZZLY.COM! -47-")."""
    header = HEADER.search(text)
    if header is None:
        return None
    title = TITLE.search(text)
    if title is None:
        return None
    if title.start() >= header.end():
        body = text[header.end() : title.start()]
    else:
        body = _through_last_row(text[header.end() :])
    return PartsListPage(
        model=title["model"],
        title=" ".join(title.group(0).split()),
        rows=parse_rows(body),
        printed_part_numbers=count_part_numbers(body),
    )


def _through_last_row(text: str) -> str:
    """``text`` up to and including its last line that starts a row (lines after it dropped)."""
    lines = text.splitlines()
    last = max(
        (i for i, line in enumerate(lines) if ROW_START.search(" ".join(line.split()))),
        default=-1,
    )
    return "\n".join(lines[: last + 1])


def count_part_numbers(text: str) -> int:
    """How many part numbers (``PT33901063``) ``text`` prints, whatever the rows around them."""
    return len(PART_NUMBER.findall(text))


def looks_like_a_picture(text: str, min_chars: int = MIN_TEXT_CHARS) -> bool:
    """A page with almost no text layer: a scan, a picture, or a blank page (needs OCR)."""
    return len("".join(text.split())) < min_chars


def looks_like_other_parts_table(text: str) -> bool:
    """A parts table in another layout: a header row (two table words on one line, such as
    ``ITEM PART NO. QTY``) and several part-number-like codes, without the ``REF PART #
    DESCRIPTION`` header this reader knows. The T33901 manual has none (its inventory and
    "Items Needed" lists have one table word per line)."""
    if HEADER.search(text):
        return False
    header_row = any(
        len({_table_word(w) for w in TABLE_WORD.findall(line)}) >= MIN_TABLE_WORDS
        for line in text.splitlines()
    )
    return header_row and len(set(CODE.findall(text))) >= MIN_CODES


def _table_word(word: str) -> str:
    """``Part No.``, ``PART NUMBER`` and ``part #`` are one word."""
    word = " ".join(word.upper().split())
    return "PART" if word.startswith("PART") else word


def ocr_suspects(text: str) -> list[str]:
    """The words in ``text`` with a letter where OCR may have misread a digit (``M1o-1.5``)."""
    return OCR_SUSPECT.findall(text)


def has_untitled_parts_table(text: str) -> bool:
    """A parts table without a "... Parts List" title, such as a labels page (T33901 p. 54)."""
    return bool(HEADER.search(text)) and TITLE.search(text) is None


def parse_rows(text: str) -> list[PartsRow]:
    """Every ``REF PART# DESCRIPTION`` row in ``text``, in reading order, lines joined."""
    flat = " ".join(text.split())
    starts = list(ROW_START.finditer(flat))
    # Each row ends where the next starts; the last at the end of the text.
    ends = [after.start() for after in starts[1:]] + [len(flat)]
    rows = []
    for here, end in zip(starts, ends, strict=False):  # no rows: no starts, and one end
        description = flat[here.end() : end].strip()
        if description:
            rows.append(PartsRow(here["ref"], here["part"], description))
    return rows


# "© 2013 Haas Automation, Inc." (the HA5C's layout drawing; its © comes out as U+FFFD), a
# company's name after the year.
COPYRIGHT_SIGN = re.compile(
    r"[©\ufffd]\s*\d{4}\s+(?P<name>[A-Z][\w&.\- ]*?,?\s+(?:Inc|LLC|Ltd|Corp|Corporation)\.?)",
    re.MULTILINE,
)


def find_manufacturer(text: str) -> tuple[str, str] | None:
    """The copyright holder (as printed) and the line that names it, e.g. from a cover page."""
    match = COPYRIGHT.search(text) or COPYRIGHT_SIGN.search(text)
    if match is None:
        return None
    return match["name"].strip().rstrip(","), " ".join(match.group(0).split())


def fact_key(ref: str) -> str:
    """The snake_case fact key for a row: ``63`` -> ``part_63``, ``70-1`` -> ``part_70_1``."""
    return "part_" + ref.replace("-", "_")
