"""Read the components labelled on a manual's wiring diagram (Pipeline C, owner: Kiran).

The Grizzly T33901 manual's wiring diagram (PDF p. 46, printed page 44, titled "Wiring Diagram")
draws each component with a label of stacked lines of real text: its name, then its model and
ratings, such as "ON/OFF Switch / DKLD AN17 / 20A 125V" and "Run / Capacitor / CBB60 / 65µF /
300VAC" (worklog 2026-11-30). So the labels are read from the PDF's text boxes, with no OCR.

The wires between the components are coloured vector lines running in conduits; which component
each one joins is not read yet.

Pure functions over ``drawings.PageWords``.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

from .drawings import PageWords, Word

# A diagram's title on a line of its own: "Wiring Diagram", "Electrical Diagram", "Schematic".
DIAGRAM_TITLE = re.compile(
    r"^\s*(?:(?:wiring|electrical|electrical wiring|schematic) diagrams?|schematics?)\s*$",
    re.IGNORECASE | re.MULTILINE,
)
LINE_GAP = 6.0  # points between two lines of one label (p. 46: 0.4 to 4.6 pt)
TITLE_HEIGHT = 15.0  # points: the page's title ("Wiring Diagram", 22.6 pt tall), not a label
ENCLOSURE_HEIGHT = 9.0  # points: "SWITCH BOX", "HEADSTOCK" (10.7 pt) name the diagram's areas
FOOTER = 40.0  # points from the page's bottom: its page number and running footer
# Words on a wiring diagram that name a wire or a terminal, not a component.
WIRE_WORDS = frozenset({"ground", "hot", "neutral", "+", "−", "-", "l", "n"})


@dataclass(frozen=True)
class Component:
    """One labelled component: its name, its model and ratings, and where its label is."""

    name: str  # "ON/OFF Switch"
    specs: tuple[str, ...]  # ("DKLD AN17", "20A 125V")
    lines: tuple[str, ...]  # the label as printed, line by line
    x: float  # the label's centre, in points from the page's top left
    y: float


@dataclass(frozen=True)
class WiringDiagram:
    page: int
    title: str
    components: tuple[Component, ...]
    enclosures: tuple[str, ...]  # the areas the diagram names: "SWITCH BOX", "HEADSTOCK"


def find_wiring_pages(texts: list[str]) -> list[int]:
    """The pages (from 1) with a diagram's title on a line of their own."""
    return [i + 1 for i, text in enumerate(texts) if DIAGRAM_TITLE.search(text)]


def read_wiring_diagram(page: PageWords, title: str = "Wiring Diagram") -> WiringDiagram:
    """The components labelled on ``page``: its words, less the title and the footer, stacked
    into labels; a label of wire words ("Ground", "Hot") is not a component."""
    words = [
        w
        for w in page.words
        if w.height < TITLE_HEIGHT and w.y < page.height - FOOTER and w.text.strip()
    ]
    components = []
    enclosures = []
    for label in stack_labels(words):
        lines = tuple(w.text.strip() for w in label)
        if all(line.lower() in WIRE_WORDS for line in lines):
            continue
        if len(lines) == 1 and _is_enclosure(label[0]):
            enclosures.append(lines[0])
            continue
        name, specs = _name_and_specs(lines)
        x = sum(w.x for w in label) / len(label)
        y = (label[0].y + label[-1].y) / 2
        components.append(Component(name, specs, lines, x, y))
    return WiringDiagram(page.page, title, tuple(components), tuple(enclosures))


def stack_labels(words: Iterable[Word]) -> list[list[Word]]:
    """Words stacked into labels: a word joins the label above it when they overlap across and
    the gap between them is at most ``LINE_GAP``."""
    labels: list[list[Word]] = []
    for word in sorted(words, key=lambda w: (w.y, w.x)):
        for label in labels:
            last = label[-1]
            gap = (word.y - word.height / 2) - (last.y + last.height / 2)
            if -1.0 <= gap <= LINE_GAP and _overlap(last, word):
                label.append(word)
                break
        else:
            labels.append([word])
    return labels


def _overlap(a: Word, b: Word) -> bool:
    return a.x - a.width / 2 < b.x + b.width / 2 and b.x - b.width / 2 < a.x + a.width / 2


def _is_enclosure(word: Word) -> bool:
    """An area's name: tall capitals with no digits ("SWITCH BOX"), not "120V MOTOR"."""
    text = word.text.strip()
    return word.height >= ENCLOSURE_HEIGHT and text.isupper() and not any(c.isdigit() for c in text)


def _name_and_specs(lines: tuple[str, ...]) -> tuple[str, tuple[str, ...]]:
    """The name is the lines with lowercase letters ("Run", "Capacitor"), or the first line when
    none has any ("LED", "120V MOTOR"); the other lines are its model and ratings."""
    named = [i for i, line in enumerate(lines) if re.search(r"[a-z]", line)]
    if not named:
        named = [0]
    name = " ".join(lines[i] for i in named)
    return name, tuple(line for i, line in enumerate(lines) if i not in named)


def fact_key(name: str, taken: set[str]) -> str:
    """``electrical_on_off_switch`` for "ON/OFF Switch"; ``_2`` and on when two share a name."""
    base = "electrical_" + (re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "component")
    key, n = base, 1
    while key in taken:
        n += 1
        key = f"{base}_{n}"
    taken.add(key)
    return key
