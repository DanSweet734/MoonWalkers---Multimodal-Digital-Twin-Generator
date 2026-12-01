"""Pipeline C 0.9.0: a machine's parts list, read from its manual (owner: Shankar Kiran Ragavender).

It reads PDF documents given as layout drawings or schematics, finds the titled parts lists
(``parts_list.py``), and returns the machine's identity and one cited fact per part. It carries no
parts or joints: one result per twin carries geometry, Pipeline B's (decision 0021). Anything it
cannot read becomes an issue for the reviewer, never a guess.

Pages are read from the PDF's text layer, or by OCR (``mode``): ``auto`` uses OCR only for pages
with almost no text (scans, pictures), ``text`` never does, and ``ocr`` reads every page by OCR.
The OCR engine is a function passed in (``ocr``), like ``read_pages``; ``create_pipeline()``
passes EasyOCR's. Facts read by OCR say so in their citation and carry a lower confidence.

Each part also cites its callout on the model's exploded view (``drawings.py``, 0.3.0), and the
point where the callout's line touches the part (0.4.0). Sub-assemblies drawn in dashed boxes
become facts of their own, ``assembly_70`` (0.5.0), and so do the components labelled on the
manual's wiring diagram, ``electrical_on_off_switch`` (``schematics.py``, 0.6.0). A scanned
exploded view's callouts are read by OCR, with their positions (``ocr_words``, 0.7.0). A
machine layout drawing's named dimensions are facts in metres (``dimensions.py``, 0.8.0), and
the drawing names the machine when no parts list does (0.9.0).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal, get_args

from moonwalkers.contracts.pipeline_result import (
    Citation,
    Fact,
    Issue,
    MachineIdentity,
    PipelineId,
    PipelineResult,
    Source,
)

from ..base import Pipeline, result_id_for
from .dimensions import (
    MM_PER_INCH,
    find_model,
    is_layout_drawing,
    parse_inches,
    read_dimensions,
)
from .dimensions import fact_key as dimension_key
from .drawings import (
    CALLOUT,
    MIN_SHARE,
    Drawing,
    Group,
    Line,
    LineReader,
    PageWords,
    WordReader,
    find_drawing,
    find_groups,
    find_leaders,
    read_pdf_dashed_lines,
    read_pdf_lines,
    read_pdf_words,
)
from .parts_list import (
    MIN_TEXT_CHARS,
    PartsListPage,
    fact_key,
    find_manufacturer,
    has_untitled_parts_table,
    looks_like_a_picture,
    looks_like_other_parts_table,
    ocr_suspects,
    read_parts_list_page,
)
from .schematics import fact_key as component_key
from .schematics import find_wiring_pages, read_wiring_diagram

VERSION = "0.9.0"
PageReader = Callable[[Path], list[str]]
# One page's text by OCR: the PDF and the page number, from 1. An engine that is not installed
# raises ImportError; a page it cannot read raises OSError, RuntimeError or ValueError.
OcrReader = Callable[[Path, int], str]
# One page read by OCR as words with their boxes, for a scanned exploded view (``ocr.py``).
OcrWordReader = Callable[[Path, int], PageWords]
Mode = Literal["auto", "text", "ocr"]
MODES: tuple[str, ...] = get_args(Mode)
TEXT_CONFIDENCE = 0.9
OCR_CONFIDENCE = 0.6  # OCR can misread characters (0 for O, 1 for I): a reviewer checks these
# A row with a letter mixed into a number (``ocr_suspects``) is very likely misread. EasyOCR's own
# box confidence was tried and does not tell right rows from wrong ones (median 0.74 against 0.70
# on the T33901 manual, worklog 2026-11-17), so it is not used.
OCR_SUSPECT_CONFIDENCE = 0.4


def read_pdf_pages(path: Path) -> list[str]:
    """Each page's text, in order (pypdfium2, imported here so the backend loads without it)."""
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(path)
    try:
        return [pdf[i].get_textpage().get_text_range() for i in range(len(pdf))]
    finally:
        pdf.close()


@dataclass(frozen=True)
class _Found:
    source: Source
    page: int  # the PDF's page number, from 1
    parts: PartsListPage
    ocr: bool = False  # read by OCR, not from the text layer


class PartsListPipeline(Pipeline):
    pipeline_id = PipelineId.C

    def __init__(
        self,
        read_pages: PageReader = read_pdf_pages,
        data_dir: Path | None = None,
        *,
        mode: Mode = "auto",
        ocr: OcrReader | None = None,
        ocr_words: OcrWordReader | None = None,
        model: str | None = None,
        read_words: WordReader = read_pdf_words,
        read_lines: LineReader = read_pdf_lines,
        read_dashed: LineReader = read_pdf_dashed_lines,
    ):
        """``model``: the machine requested, for a manual with several models (T33901/T33902).
        ``read_words``: each page's text boxes with positions, to find the exploded view;
        ``read_lines``: one page's solid straight lines, to follow each callout's leader to its
        part; ``read_dashed``: its dashed ones, the sub-assemblies' boxes."""
        if mode not in MODES:
            raise ValueError(f"mode must be one of {', '.join(MODES)}, not {mode!r}")
        self._read_pages = read_pages
        self._data_dir = data_dir
        self._mode = mode
        self._ocr = ocr
        self._ocr_words = ocr_words
        self._ocr_texts: dict[str, dict[int, str]] = {}  # source id -> page -> its OCR'd text
        self._model = model.strip() if model and model.strip() else None
        self._read_words = read_words
        self._read_lines = read_lines
        self._read_dashed = read_dashed
        self._words_read: dict[Path, list[PageWords]] = {}  # each file's words, read once a run

    def run(self, job_id: str, sources: list[Source]) -> PipelineResult:
        data_dir = self._data_dir or _default_data_dir()
        issues: list[Issue] = [
            Issue(
                severity="info",
                message=f"Pipeline C {VERSION} reads a manual's parts lists, finds each part's "
                "callout on its exploded view, follows the callout's line to the part, reads the "
                "sub-assemblies drawn in dashed boxes, the components labelled on its wiring "
                "diagram, and the named dimensions on a machine layout drawing. It does not read "
                "the drawings' shapes, a dimension without a name, or the wires between "
                "components, so it gives no positions on the real machine or joints.",
            )
        ]
        self._words_read = {}
        self._ocr_texts = {}
        found: list[_Found] = []
        readable: list[tuple[Source, Path]] = []  # PDFs whose pages were read
        wiring: list[tuple[Source, Path, int]] = []  # their wiring diagrams' pages
        layouts: list[tuple[Source, Path, int]] = []  # their layout drawings' pages
        layout_texts: dict[str, list[tuple[int, str]]] = {}  # source id -> its layout pages' text
        manufacturer: list[tuple[str, Citation]] = []  # the first one found

        for source in sources:
            if source.kind != "file" or not source.uri.lower().endswith(".pdf"):
                issues.append(_not_read(source, "Pipeline C reads PDF files only"))
                continue
            path = data_dir / source.uri
            try:
                texts = self._read_pages(path)
            # Missing (OSError), broken (pypdfium2's PdfiumError is a RuntimeError), or pypdfium2
            # not installed (a dev dependency only): an issue, and the other sources still run.
            except (OSError, RuntimeError, ImportError) as exc:
                issues.append(_not_read(source, f"{type(exc).__name__}: {exc}"))
                continue
            readable.append((source, path))
            wiring.extend((source, path, page) for page in find_wiring_pages(texts))
            layouts.extend(
                (source, path, page)
                for page, text in enumerate(texts, start=1)
                if is_layout_drawing(text)
            )
            layout_texts[source.source_id] = [
                (page, text) for page, text in enumerate(texts, start=1) if is_layout_drawing(text)
            ]
            self._read_source(source, path, texts, found, manufacturer, issues)

        components = self._wiring(wiring, issues) + self._dimensions(layouts, issues)
        models = list(dict.fromkeys(f.parts.model for f in found))
        if not models:
            issues.append(
                Issue(
                    severity="info",
                    message="No titled parts list was found; only the wiring diagrams and "
                    "layout drawings were read.",
                )
                if components
                else Issue(severity="warning", message="No titled parts list was found.")
            )
            identity = self._layout_identity(sources, layout_texts, issues)
            return self._result(job_id, sources, identity, components, issues)

        model = self._choose_model(models, found, issues)
        if model is None:
            return self._result(job_id, sources, None, components, issues)
        pages = [f for f in found if f.parts.model == model]
        unsure = len(models) > 1 and self._model is None
        identity = self._identity(
            model, pages[0], manufacturer[0] if manufacturer else None, unsure=unsure, issues=issues
        )
        facts = self._facts(pages, issues)
        self._cite_drawing(model, pages, found, facts, readable, issues)
        return self._result(job_id, sources, identity, facts + components, issues)

    def _read_source(
        self,
        source: Source,
        path: Path,
        texts: list[str],
        found: list[_Found],
        manufacturer: list[tuple[str, Citation]],
        issues: list[Issue],
    ) -> None:
        """Read one PDF's pages, by text layer or OCR, into ``found`` and ``issues``."""
        name = source.title or source.uri
        pictures: list[int] = []  # pages with almost no text, after OCR if it was tried
        no_engine: str | None = None  # why OCR is unavailable, once known
        by_ocr: list[int] = []
        for page, layer in enumerate(texts, start=1):
            text, ocr = layer, False
            wants_ocr = self._mode == "ocr" or (
                self._mode == "auto" and looks_like_a_picture(layer)
            )
            if wants_ocr and no_engine is None:
                if self._ocr is None:
                    no_engine = "no OCR engine is installed"
                else:
                    try:
                        text, ocr = self._ocr(path, page), True
                        by_ocr.append(page)
                        if looks_like_a_picture(layer):  # a scan: its drawing, if any, needs OCR
                            self._ocr_texts.setdefault(source.source_id, {})[page] = text
                    except ImportError as exc:
                        no_engine = f"the OCR engine is not installed ({exc})"
                    except (OSError, RuntimeError, ValueError) as exc:
                        issues.append(
                            Issue(
                                severity="warning",
                                message=f"{name}, PDF p. {page}: OCR failed "
                                f"({type(exc).__name__}: {exc}); the text layer was used.",
                                ref=source.source_id,
                            )
                        )
            if looks_like_a_picture(text):
                pictures.append(page)
                continue
            self._read_page(source, page, text, ocr, found, manufacturer, issues)

        if no_engine and self._mode == "ocr":
            issues.append(
                Issue(
                    severity="warning",
                    message=f"{name}: OCR was asked for every page, but {no_engine}; the text "
                    "layer was read instead.",
                    ref=source.source_id,
                )
            )
        if by_ocr:
            issues.append(
                Issue(
                    severity="info",
                    message=f"{name}, {_pages(by_ocr)}: read by OCR. Facts from these pages say "
                    f"(OCR) in their citation and have confidence {OCR_CONFIDENCE}: check them "
                    "against the page.",
                    ref=source.source_id,
                )
            )
        if pictures:
            if self._mode == "text":
                how = "reading it needs OCR (mode 'text' does not use OCR)."
            elif no_engine:
                how = f"reading it needs OCR, and {no_engine}."
            else:
                how = "OCR found almost no text either: it may be a picture with no words."
            issues.append(
                Issue(
                    severity="warning",
                    message=f"{name}, {_pages(pictures)}: almost no text (under "
                    f"{MIN_TEXT_CHARS} characters). "
                    + (
                        "It may be a scan or a picture, and its text was not read"
                        if len(pictures) == 1
                        else "They may be scans or pictures, and their text was not read"
                    )
                    + f"; {how}",
                    ref=source.source_id,
                )
            )

    def _read_page(
        self,
        source: Source,
        page: int,
        text: str,
        ocr: bool,
        found: list[_Found],
        manufacturer: list[tuple[str, Citation]],
        issues: list[Issue],
    ) -> None:
        name = source.title or source.uri
        where = f"PDF p. {page}" + (" (OCR)" if ocr else "")
        parts = read_parts_list_page(text)
        if parts is not None:
            found.append(_Found(source, page, parts, ocr))
            if _miscounted(parts):
                issues.append(
                    Issue(
                        severity="warning",
                        message=f"{name}, {where} ({parts.title}): "
                        f"{parts.printed_part_numbers} part numbers are printed but "
                        f"{len(parts.rows)} rows were read. Check the page for rows "
                        "that were missed or joined.",
                        ref=source.source_id,
                    )
                )
            elif not parts.rows:
                issues.append(
                    Issue(
                        severity="warning",
                        message=f"{name}, {where} ({parts.title}): a titled parts list, but no "
                        "rows were read from it. Check the page.",
                        ref=source.source_id,
                    )
                )
        elif has_untitled_parts_table(text):
            issues.append(
                Issue(
                    severity="info",
                    message=f"{name}, {where}: a parts table without a 'Parts "
                    "List' title (labels, for example) was not read.",
                    ref=source.source_id,
                )
            )
        elif looks_like_other_parts_table(text):
            issues.append(
                Issue(
                    severity="info",
                    message=f"{name}, {where}: this looks like a parts table in "
                    "another layout (no 'REF PART # DESCRIPTION' header) and was not "
                    "read.",
                    ref=source.source_id,
                )
            )
        if not manufacturer and (named := find_manufacturer(text)):
            holder, line = named
            manufacturer.append((holder, _cite(source, page, line, ocr=ocr)))

    def _cite_drawing(
        self,
        model: str,
        pages: list[_Found],
        found: list[_Found],
        facts: list[Fact],
        readable: list[tuple[Source, Path]],
        issues: list[Issue],
    ) -> None:
        """Add to each part fact a second citation: its callout on the model's exploded view."""
        refs = {fact_key(row.ref): row.ref for f in pages for row in f.parts.rows}
        drawing: Drawing | None = None
        for source, path in readable:
            try:
                words = self._words(path)
            except (OSError, RuntimeError, ImportError) as exc:
                issues.append(
                    Issue(
                        severity="info",  # its parts list was read; only the drawing is lost
                        message=f"{source.title or source.uri}: its drawings were not read "
                        f"({type(exc).__name__}: {exc}).",
                        ref=source.source_id,
                    )
                )
                continue
            skip = [f.page for f in found if f.source.source_id == source.source_id]
            drawing = find_drawing(words, model, refs.values(), skip)
            if drawing is not None:
                break
        by_ocr = False
        if drawing is None and (scanned := self._ocr_drawing(model, refs, found, readable, issues)):
            drawing, source, path = scanned
            by_ocr = True
        if drawing is None:
            tried = " or by OCR of its scanned pages" if self._ocr_texts else ""
            issues.append(
                Issue(
                    severity="info",
                    message=f"No exploded view calling out {model}'s parts was found (from the "
                    f"text layer{tried}); each part is cited from its parts list only.",
                )
            )
            return
        page_label = f"PDF p. {drawing.page}" + (" (OCR)" if by_ocr else "")
        where = page_label + (f" ({drawing.title})" if drawing.title else "")
        if by_ocr:
            issues.append(
                Issue(
                    severity="info",
                    message=f"{where}: the exploded view is a scan; its callouts were read by "
                    "OCR, so check them against the page. A scan has no lines to follow.",
                    ref=source.source_id,
                )
            )
        solid = _read_or_note(
            self._read_lines,
            path,
            drawing.page,
            issues,
            source,
            f"{where}: the drawing's lines were not read",
            "each part cites its callout only",
        )
        dashed = _read_or_note(
            self._read_dashed,
            path,
            drawing.page,
            issues,
            source,
            f"{where}: the drawing's dashed lines were not read",
            "no sub-assembly is read",
        )
        tips = (  # a scan has no vector lines
            self._leaders(drawing, solid, source, where, issues)
            if solid is not None and not by_ocr
            else {}
        )
        for fact in facts:
            ref = refs.get(fact.key, "")
            callout = drawing.callouts.get(ref)
            if callout is not None:
                locator = (
                    f"{page_label}, exploded view, callout {callout.text} "
                    f"at ({callout.x:.0f}, {callout.y:.0f}) pt, {callout.width:.0f} pt wide"
                )
                if ref in tips:
                    locator += f", pointing to ({tips[ref][0]:.0f}, {tips[ref][1]:.0f}) pt"
                fact.citations.append(
                    Citation(source_id=source.source_id, locator=locator, quote=callout.text)
                )
        missing = [r for r in refs.values() if r not in drawing.callouts]
        issues.append(
            Issue(
                severity="info",
                message=f"{where}: the exploded view calls out "
                f"{len(refs) - len(missing)} of {model}'s {len(refs)} parts; each found part "
                "cites its callout too.",
                ref=source.source_id,
            )
        )
        if missing:
            issues.append(
                Issue(
                    severity="warning",
                    message=f"{where}: no callout for refs {', '.join(missing)} on the exploded "
                    "view. Check the drawing for them.",
                    ref=source.source_id,
                )
            )
        if drawing.unknown:
            issues.append(
                Issue(
                    severity="info",
                    message=f"{where}: callouts {', '.join(drawing.unknown)} are not in "
                    f"{model}'s parts list.",
                    ref=source.source_id,
                )
            )
        if drawing.twice:
            issues.append(
                Issue(
                    severity="info",
                    message=f"{where}: refs {', '.join(drawing.twice)} are called out more than "
                    "once; the first callout is cited.",
                    ref=source.source_id,
                )
            )
        if dashed is not None:
            groups = find_groups(drawing, dashed, solid or [])
            facts.extend(_group_fact(g, source) for g in groups)
            issues.extend(_group_issues(groups, where, source))

    def _ocr_drawing(
        self,
        model: str,
        refs: dict[str, str],
        found: list[_Found],
        readable: list[tuple[Source, Path]],
        issues: list[Issue],
    ) -> tuple[Drawing, Source, Path] | None:
        """A scanned exploded view: among the scanned pages already read by OCR, the ones whose
        text holds at least ``MIN_SHARE`` of the references are read again for their words'
        positions (``ocr_words``), and searched as ``find_drawing`` searches the text layer."""
        if self._ocr_words is None:
            return None
        wanted = set(refs.values())
        for source, path in readable:
            listed = {f.page for f in found if f.source.source_id == source.source_id}
            candidates = [
                page
                for page, text in self._ocr_texts.get(source.source_id, {}).items()
                if page not in listed
                and len(wanted & set(CALLOUT.findall(text))) >= MIN_SHARE * len(wanted)
            ]
            pages = []
            for page in candidates:
                try:
                    pages.append(self._ocr_words(path, page))
                except (ImportError, OSError, RuntimeError, ValueError) as exc:
                    issues.append(
                        Issue(
                            severity="info",
                            message=f"{source.title or source.uri}, PDF p. {page}: its words' "
                            f"positions were not read by OCR ({type(exc).__name__}: {exc}).",
                            ref=source.source_id,
                        )
                    )
            if pages and (drawing := find_drawing(pages, model, wanted)) is not None:
                return drawing, source, path
        return None

    def _words(self, path: Path) -> list[PageWords]:
        """``read_words(path)``, read once a run: the drawings and the wiring diagram share it."""
        if path not in self._words_read:
            self._words_read[path] = self._read_words(path)
        return self._words_read[path]

    def _wiring(self, wiring: list[tuple[Source, Path, int]], issues: list[Issue]) -> list[Fact]:
        """One fact per component labelled on each wiring diagram, ``electrical_on_off_switch`` =
        "ON/OFF Switch: DKLD AN17, 20A 125V", citing its label."""
        facts: list[Fact] = []
        taken: set[str] = set()
        for source, path, page in wiring:
            where = f"PDF p. {page} (wiring diagram)"
            try:
                words = next((p for p in self._words(path) if p.page == page), None)
            except (OSError, RuntimeError, ImportError) as exc:
                issues.append(
                    Issue(
                        severity="info",
                        message=f"{where}: its labels were not read ({type(exc).__name__}: {exc}).",
                        ref=source.source_id,
                    )
                )
                continue
            if words is None:
                continue
            diagram = read_wiring_diagram(words)
            for c in diagram.components:
                value = f"{c.name}: {', '.join(c.specs)}" if c.specs else c.name
                locator = f"PDF p. {page}, wiring diagram, label at ({c.x:.0f}, {c.y:.0f}) pt"
                facts.append(
                    Fact(
                        key=component_key(c.name, taken),
                        value=value,
                        confidence=TEXT_CONFIDENCE,
                        citations=[
                            Citation(
                                source_id=source.source_id, locator=locator, quote=" ".join(c.lines)
                            )
                        ],
                    )
                )
            names = ", ".join(c.name for c in diagram.components) or "none"
            areas = f" Its areas: {', '.join(diagram.enclosures)}." if diagram.enclosures else ""
            issues.append(
                Issue(
                    severity="info",
                    message=f"{where}: {len(diagram.components)} labelled components read: "
                    f"{names}.{areas} The wires between them are not read yet.",
                    ref=source.source_id,
                )
            )
        return facts

    def _layout_identity(
        self,
        sources: list[Source],
        layout_texts: dict[str, list[tuple[int, str]]],
        issues: list[Issue],
    ) -> MachineIdentity | None:
        """The machine a layout drawing is of, when no parts list names it: its model from the
        title (``dimensions.find_model``), its maker from a copyright line, if printed."""
        named: list[tuple[Source, str, int, str]] = []
        for source in sources:
            pages = layout_texts.get(source.source_id, [])
            if pages and (found := find_model(pages)) is not None:
                named.append((source, *found))
        if not named:
            return None
        source, model, page, quote = named[0]
        others = sorted({m for _, m, _, _ in named[1:] if m != model})
        if others:
            issues.append(
                Issue(
                    severity="warning",
                    message=f"The layout drawings are of several models: {model}, then "
                    f"{', '.join(others)}. The identity is {model}'s, the first.",
                )
            )
        citations = [_cite(source, page, quote, "layout drawing's title")]
        maker = None
        for pg, text in layout_texts[source.source_id]:
            if (holder := find_manufacturer(text)) is not None:
                maker = _title_case(holder[0])
                citations.append(_cite(source, pg, holder[1]))
                break
        if maker is None:
            issues.append(
                Issue(
                    severity="warning",
                    message=f"{source.title or source.uri}: its layout drawing names no "
                    "manufacturer (no copyright line); identity has the model only.",
                    ref=source.source_id,
                )
            )
        return MachineIdentity(
            manufacturer=maker,
            model=model,
            confidence=0.9 if maker else 0.7,
            citations=citations,
        )

    def _dimensions(
        self, layouts: list[tuple[Source, Path, int]], issues: list[Issue]
    ) -> list[Fact]:
        """One fact per named dimension on each layout drawing, in metres, from its millimetres:
        ``dimension_x_axis_travel`` = 1.016 m ("40in / 1016mm"). A dimension whose millimetres
        disagree with its inches is a warning, not a fact."""
        facts: list[Fact] = []
        taken: set[str] = set()
        by_source: dict[str, list[int]] = {}  # source id -> [dimensions, named, unnamed]
        names: dict[str, list[str]] = {}  # source id -> names met, to report repeats
        for source, path, page in layouts:
            try:
                words = next((p for p in self._words(path) if p.page == page), None)
            except (OSError, RuntimeError, ImportError) as exc:
                issues.append(
                    Issue(
                        severity="info",
                        message=f"PDF p. {page} (layout drawing): its dimensions were not read "
                        f"({type(exc).__name__}: {exc}).",
                        ref=source.source_id,
                    )
                )
                continue
            if words is None:
                continue
            counts = by_source.setdefault(source.source_id, [0, 0, 0])
            for d in read_dimensions(words):
                counts[0] += 1
                if not d.agrees:
                    issues.append(
                        Issue(
                            severity="warning",
                            message=f"PDF p. {page} (layout drawing): {d.inches} and {d.mm} "
                            f"at ({d.x:.0f}, {d.y:.0f}) pt disagree ({d.inches} is "
                            f"{_to_mm(d.inches)}). Not used; check the drawing.",
                            ref=source.source_id,
                        )
                    )
                    continue
                if d.name is None:
                    counts[2] += 1
                    continue
                counts[1] += 1
                names.setdefault(source.source_id, []).append(d.name)
                facts.append(
                    Fact(
                        key=dimension_key(d.name, taken),
                        value=d.metres,
                        unit="m",
                        original=f"{d.inches} / {d.mm}",
                        confidence=TEXT_CONFIDENCE,
                        citations=[
                            Citation(
                                source_id=source.source_id,
                                locator=f'PDF p. {page}, layout drawing, "{d.name}" at '
                                f"({d.x:.0f}, {d.y:.0f}) pt",
                                quote=f"{d.inches} {d.mm} {d.name}",
                            )
                        ],
                    )
                )
        sources = {s.source_id: s for s, _path, _page in layouts}  # each once, in order
        for source in sources.values():
            total, named, unnamed = by_source.get(source.source_id, [0, 0, 0])
            seen = names.get(source.source_id, [])
            repeats = sorted({n for n in seen if seen.count(n) > 1})
            again = (
                f" Names printed more than once, each a fact of its own: {', '.join(repeats)}."
                if repeats
                else ""
            )
            issues.append(
                Issue(
                    severity="info",
                    message=f"{source.title or source.uri} (layout drawing): {total} dimensions "
                    f"read, {named} with a name, each a fact in metres. The {unnamed} without a "
                    "name mean what the drawing's lines show, which is not read." + again,
                    ref=source.source_id,
                )
            )
        return facts

    def _leaders(
        self, drawing: Drawing, solid: list[Line], source: Source, where: str, issues: list[Issue]
    ) -> dict[str, tuple[float, float]]:
        """Where each callout's leader touches its part, with an issue saying how many were
        followed."""
        tips = find_leaders(drawing, solid)
        issues.append(
            Issue(
                severity="info",
                message=f"{where}: {len(tips)} of {len(drawing.callouts)} callouts have a line "
                "to their part; its end is cited as the part's place on the drawing.",
                ref=source.source_id,
            )
        )
        lost = [ref for ref in drawing.callouts if ref not in tips]
        if lost:
            issues.append(
                Issue(
                    severity="info",
                    message=f"{where}: no line was found from callouts {', '.join(lost)}; "
                    "those parts cite their callout only.",
                    ref=source.source_id,
                )
            )
        return tips

    def _choose_model(
        self, models: list[str], found: list[_Found], issues: list[Issue]
    ) -> str | None:
        """The requested model if set (None, with a warning, when the document lacks it), else
        the first, with a warning when there are several."""

        def listed(ms: list[str]) -> str:
            return ", ".join(
                f"{m} (PDF p. {', '.join(str(f.page) for f in found if f.parts.model == m)})"
                for m in ms
            )

        if self._model is not None:
            match = next((m for m in models if _same_model(m, self._model)), None)
            if match is None:
                issues.append(
                    Issue(
                        severity="warning",
                        message=f"The requested model {self._model} has no parts list in the "
                        f"document, which has {listed(models)}. No parts were taken, so another "
                        "machine's parts are not given as this one's.",
                    )
                )
                return None
            others = [m for m in models if m != match]
            if others:
                issues.append(
                    Issue(
                        severity="info",
                        message=f"Used the requested model, {match}. Also in the document, not "
                        f"used: {listed(others)}.",
                    )
                )
            return match

        model = models[0]
        if len(models) > 1:
            issues.append(
                Issue(
                    severity="warning",
                    message=f"The document has parts lists for several models; this result is "
                    f"{model}'s, the first. Not used: {listed(models[1:])}. Check that {model} "
                    "is the machine requested, or set the model.",
                )
            )
        return model

    def _identity(
        self,
        model: str,
        first: _Found,
        manufacturer: tuple[str, Citation] | None,
        *,
        unsure: bool,
        issues: list[Issue],
    ) -> MachineIdentity:
        citations = [_cite(first.source, first.page, first.parts.title, ocr=first.ocr)]
        name = None
        if manufacturer is not None:
            name, cited = manufacturer
            name = _title_case(name)
            citations.append(cited)
        else:
            issues.append(
                Issue(
                    severity="warning",
                    message="No manufacturer was found (no copyright line); identity has the "
                    "model only.",
                )
            )
        return MachineIdentity(
            manufacturer=name,
            model=model,
            confidence=0.7 if unsure or name is None or first.ocr else 0.9,
            citations=citations,
        )

    def _facts(self, pages: list[_Found], issues: list[Issue]) -> list[Fact]:
        facts: dict[str, Fact] = {}
        for f in pages:
            for row in f.parts.rows:
                key = fact_key(row.ref)
                if key in facts:
                    issues.append(
                        Issue(
                            severity="warning",
                            message=f"Ref {row.ref} appears twice; kept the first "
                            f"({facts[key].value}), not '{row.part_number} {row.description}' "
                            f"(PDF p. {f.page}).",
                            ref=key,
                        )
                    )
                    continue
                confidence = OCR_CONFIDENCE if f.ocr else TEXT_CONFIDENCE
                suspects = ocr_suspects(row.description) if f.ocr else []
                if suspects:
                    confidence = OCR_SUSPECT_CONFIDENCE
                    issues.append(
                        Issue(
                            severity="warning",
                            message=f"Ref {row.ref} (PDF p. {f.page}, OCR): "
                            f"{', '.join(repr(s) for s in suspects)} mixes a letter into a "
                            "number; OCR may have misread a digit (0 as O, 1 as l). Check "
                            "it against the page.",
                            ref=key,
                        )
                    )
                facts[key] = Fact(
                    key=key,
                    value=f"{row.part_number} {row.description}",
                    confidence=confidence,
                    citations=[_cite(f.source, f.page, row.text, f.parts.title, ocr=f.ocr)],
                )
        return list(facts.values())

    def _result(
        self,
        job_id: str,
        sources: list[Source],
        identity: MachineIdentity | None,
        facts: list[Fact],
        issues: list[Issue],
    ) -> PipelineResult:
        return PipelineResult(
            result_id=result_id_for(job_id, self.pipeline_id),
            job_id=job_id,
            pipeline=self.pipeline_id,
            input_types=sorted(
                {s.input_type for s in sources if s.input_type}, key=lambda t: t.value
            ),
            produced_at=datetime.now(UTC),
            produced_by=f"pipeline-c {VERSION}",
            sources=sources,
            identity=identity,
            facts=facts,
            issues=issues,
        )


def _to_mm(inches: str) -> str:
    """'4'-3"' -> '1295 mm': what the inches come to, for a disagreement's message."""
    value = parse_inches(inches)
    return f"{value * MM_PER_INCH:.0f} mm" if value is not None else "not read"


def _read_or_note(
    read: LineReader,
    path: Path,
    page: int,
    issues: list[Issue],
    source: Source,
    what: str,
    so: str,
) -> list[Line] | None:
    """``read(path, page)``, or None with an info issue: the parts list was read regardless."""
    try:
        return read(path, page)
    except (OSError, RuntimeError, ImportError, IndexError) as exc:
        issues.append(
            Issue(
                severity="info",
                message=f"{what} ({type(exc).__name__}: {exc}); {so}.",
                ref=source.source_id,
            )
        )
        return None


def _group_fact(group: Group, source: Source) -> Fact:
    """A sub-assembly as a fact: ``assembly_70`` = "70-1, 70-2, ...", citing its dashed box."""
    members = sorted(group.members, key=_ref_numbers)
    left, top, right, bottom = group.box
    locator = (
        f"PDF p. {group.page}, exploded view, dashed box around callouts {members[0]} to "
        f"{members[-1]} at ({left:.0f}, {top:.0f})-({right:.0f}, {bottom:.0f}) pt"
    )
    if group.parent:
        locator += f", its dashed line to callout {group.parent}"
        key = "assembly_" + group.parent.replace("-", "_")
    else:
        key = f"assembly_p{group.page}_" + members[0].replace("-", "_")
    return Fact(
        key=key,
        value=", ".join(members),
        confidence=TEXT_CONFIDENCE,
        citations=[Citation(source_id=source.source_id, locator=locator)],
    )


def _group_issues(groups: list[Group], where: str, source: Source) -> list[Issue]:
    """How many sub-assemblies were read, and any box whose numbers disagree with its parent."""
    if not groups:
        return []
    named = ", ".join(
        f"{g.parent or 'no parent found'} ({len(g.members)} parts)"
        for g in sorted(groups, key=lambda g: _ref_numbers(g.parent or "0"))
    )
    issues = [
        Issue(
            severity="info",
            message=f"{where}: {len(groups)} dashed boxes draw sub-assemblies: {named}. Each is "
            "a fact, assembly_<parent>.",
            ref=source.source_id,
        )
    ]
    for g in groups:
        odd = [m for m in g.members if g.parent and not m.startswith(f"{g.parent}-")]
        if g.parent is None:
            detail = "has no line to a parent callout that could be followed."
        elif odd:
            detail = (
                f"is joined to callout {g.parent}, but {', '.join(odd)} are not numbered "
                f"{g.parent}-n. Check the drawing."
            )
        else:
            continue
        issues.append(
            Issue(
                severity="info",
                message=f"{where}: the dashed box around {', '.join(g.members)} {detail}",
                ref=source.source_id,
            )
        )
    return issues


def _ref_numbers(ref: str) -> tuple[int, ...]:
    """``63`` before ``70-1`` before ``70-14`` before ``102``."""
    return tuple(int(n) if n.isdigit() else 0 for n in ref.split("-"))


def _same_model(printed: str, requested: str) -> bool:
    """``T33901`` is ``t33901`` and `` T33901 ``."""
    return printed.strip().upper() == requested.strip().upper()


def _miscounted(parts: PartsListPage) -> bool:
    printed = parts.printed_part_numbers
    return printed is not None and printed != len(parts.rows)


def _pages(pages: list[int]) -> str:
    """``[56]`` -> ``PDF p. 56``; ``[3, 56]`` -> ``PDF pp. 3, 56``."""
    numbers = ", ".join(str(p) for p in pages)
    return f"PDF p. {numbers}" if len(pages) == 1 else f"PDF pp. {numbers}"


def _default_data_dir() -> Path:
    """The platform's data folder. Imported here, and only when no ``data_dir`` is given:
    moonwalkers.workspace imports the pipelines package (a circular import at the top), and
    through Pipeline B it loads usd-core, which Pipeline C does not otherwise need."""
    from moonwalkers.workspace import default_data_dir

    return default_data_dir()


def _cite(
    source: Source, page: int, quote: str, where: str | None = None, *, ocr: bool = False
) -> Citation:
    locator = f"PDF p. {page}" + (" (OCR)" if ocr else "") + (f", {where}" if where else "")
    return Citation(source_id=source.source_id, locator=locator, quote=quote)


def _not_read(source: Source, why: str) -> Issue:
    return Issue(
        severity="warning",
        message=f"{source.title or source.uri} was not read: {why}.",
        ref=source.source_id,
    )


def _title_case(name: str) -> str:
    """'GRIZZLY INDUSTRIAL, INC.' -> 'Grizzly Industrial, Inc.'; mixed case is kept."""
    return name.title() if name.isupper() else name
