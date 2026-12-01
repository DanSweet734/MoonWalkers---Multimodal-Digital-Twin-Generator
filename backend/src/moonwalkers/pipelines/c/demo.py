"""A local demo page for Pipeline C (owner: Shankar Kiran Ragavender).

Upload a manual, schematic or layout drawing (PDF) in the browser and see what Pipeline C reads:
a summary of the run (pages, parts-list pages, OCR, issues, time), the machine's identity, every
part with the page it came from (searchable, and filtered by page or by OCR), the issues (filtered
by severity), and a preview of each cited page. Nothing is stored in the knowledge base: uploads go
to a temporary folder, and the result can be downloaded as JSON (the same ``PipelineResult`` the
platform gets) or its parts as CSV.

Run from ``backend/``:  ``uv run python -m moonwalkers.pipelines.c.demo``  then open
http://127.0.0.1:8001/  (127.0.0.1 only, like the platform's API).
"""

from __future__ import annotations

import csv
import hashlib
import html
import io
import json
import re
import tempfile
import time
import uuid
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated
from urllib.parse import urlparse

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, Response

from moonwalkers.contracts.pipeline_result import Fact, InputType, PipelineResult, Source

from .drawings import (
    LineReader,
    WordReader,
    read_pdf_dashed_lines,
    read_pdf_lines,
    read_pdf_words,
)
from .ocr import EasyOcrEngine, easyocr_reader, easyocr_words
from .pipeline import (
    MODES,
    OcrReader,
    OcrWordReader,
    PageReader,
    PartsListPipeline,
    read_pdf_pages,
)
from .render import callout_png, render_page_png

INPUT_TYPES = {
    "schematic": InputType.SCHEMATIC,
    "layout_drawing": InputType.LAYOUT_DRAWING,
}
MODE_LABELS = {
    "auto": "auto: text layer, OCR for pages with almost no text",
    "text": "text: text layer only, never OCR",
    "ocr": "ocr: OCR every page",
}
# Where main() keeps the demo's runs, so their links survive a restart (the system's temp folder;
# uploads are copies, safe to delete).
DEMO_FOLDER = Path(tempfile.gettempdir()) / "moonwalkers-pipeline-c-demo"
OCR_BADGE = ' <span class="badge">OCR</span>'
CSV_COLUMNS = (
    "ref",
    "part_number",
    "description",
    "confidence",
    "read_by",
    "page",
    "locator",
    "drawing",
)
# The citation Pipeline C adds for a part's callout on the exploded view (pipeline.py).
DRAWING_CITATION = re.compile(
    r"PDF p\. (?P<page>\d+)(?: \(OCR\))?, exploded view, callout (?P<ref>\S+) "
    r"at \((?P<x>\d+), (?P<y>\d+)\) pt, (?P<width>\d+) pt wide"
    r"(?:, pointing to \((?P<tx>\d+), (?P<ty>\d+)\) pt)?"
)


@dataclass
class _Stats:
    """What the demo sees around the pipeline: the result itself does not carry these."""

    mode: str = "auto"
    model: str | None = None
    pages: dict[str, int] = field(default_factory=dict)  # file name -> its PDF's page count
    ocr_pages: list[tuple[str, int]] = field(default_factory=list)  # (file name, page) sent to OCR
    seconds: float = 0.0
    # Where the uploaded PDF was downloaded from, as the user typed it: provenance, shown beside
    # the file's SHA-256, never a link to a page (the site's copy may be another revision). Shown
    # here only: a Source holds one location, the uploaded file's (a contract question).
    source_url: str | None = None


@dataclass
class _Run:
    folder: Path
    result: PipelineResult
    stats: _Stats = field(default_factory=_Stats)


def create_app(
    read_pages: PageReader = read_pdf_pages,
    ocr: OcrReader | None = None,
    ocr_words: OcrWordReader | None = None,
    workdir: Path | None = None,
    read_words: WordReader = read_pdf_words,
    read_lines: LineReader = read_pdf_lines,
    read_dashed: LineReader = read_pdf_dashed_lines,
) -> FastAPI:
    """The demo app. ``read_pages`` and ``ocr`` are swappable so the tests need no real PDF and
    no OCR engine. With ``ocr`` None, the modes that use OCR report that no engine is installed;
    ``main()`` passes EasyOCR.

    Each run is saved in ``workdir`` (its PDFs, result and summary), so a result page's links
    still work after the demo restarts. ``main()`` passes a fixed folder (``DEMO_FOLDER``); with
    none, a new temporary folder is made (the tests)."""
    app = FastAPI(title="Pipeline C demo")
    runs: dict[str, _Run] = {}
    workdir = workdir or Path(tempfile.mkdtemp(prefix="pipeline-c-demo-"))
    workdir.mkdir(parents=True, exist_ok=True)

    @app.exception_handler(_RunNotFound)
    def run_not_found(_request: Request, _exc: _RunNotFound) -> HTMLResponse:
        return HTMLResponse(
            _page(
                "Result not found",
                '<section class="card"><h2>This result is no longer here</h2>'
                '<p class="none">It was not found in the folder where the demo saves runs (it '
                "may be from another "
                "computer, or the folder was cleared). Run the file again to see it.</p>"
                '<p><a href="/">&larr; Run a file</a></p></section>',
            ),
            status_code=404,
        )

    @app.get("/", response_class=HTMLResponse)
    def home() -> str:
        return _page("Pipeline C demo", _upload_form())

    @app.post("/run", response_class=HTMLResponse)
    async def run(
        files: Annotated[list[UploadFile], File()],
        input_type: Annotated[str, Form()] = "schematic",
        mode: Annotated[str, Form()] = "auto",
        model: Annotated[str, Form()] = "",
        source_url: Annotated[str, Form()] = "",
    ) -> str:
        if input_type not in INPUT_TYPES:
            raise HTTPException(400, f"Unknown input type: {input_type}")
        if mode not in MODES:
            raise HTTPException(400, f"Unknown mode: {mode}")
        url = source_url.strip() or None
        if url is not None and not is_web_url(url):
            raise HTTPException(400, "The source URL must start with http:// or https://")
        run_id = uuid.uuid4().hex[:8]
        folder = workdir / run_id
        folder.mkdir()
        sources = []
        for n, upload in enumerate(files, start=1):
            name = Path(upload.filename or f"upload-{n}").name
            data = await upload.read()
            (folder / name).write_bytes(data)
            sources.append(
                Source(
                    source_id=f"src-{n}",
                    kind="file",
                    input_type=INPUT_TYPES[input_type],
                    uri=name,
                    title=name,
                    sha256=hashlib.sha256(data).hexdigest(),
                    retrieved_at=datetime.now(UTC),
                )
            )
        stats = _Stats(mode=mode, model=model.strip() or None, source_url=url)

        def counted_pages(path: Path) -> list[str]:
            texts = read_pages(path)
            stats.pages[path.name] = len(texts)
            return texts

        def counted_ocr(path: Path, page: int) -> str:
            stats.ocr_pages.append((path.name, page))
            return ocr(path, page)  # type: ignore[misc]  # only passed on when ocr is set

        pipeline = PartsListPipeline(
            read_pages=counted_pages,
            data_dir=folder,
            mode=mode,  # type: ignore[arg-type]  # checked against MODES above
            ocr=counted_ocr if ocr is not None else None,
            ocr_words=ocr_words,
            model=stats.model,
            read_words=read_words,
            read_lines=read_lines,
            read_dashed=read_dashed,
        )
        started = time.perf_counter()
        result = pipeline.run(f"demo-{run_id}", sources)
        stats.seconds = time.perf_counter() - started
        runs[run_id] = _Run(folder, result, stats)
        _save(folder, result, stats)
        return _page("Pipeline C result", _result_html(run_id, result, stats))

    @app.get("/result/{run_id}.json")
    def result_json(run_id: str) -> Response:
        found = _get(runs, workdir, run_id)
        return Response(
            found.result.model_dump_json(indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="pipeline_c_{run_id}.json"'},
        )

    @app.get("/result/{run_id}.csv")
    def result_csv(run_id: str) -> Response:
        found = _get(runs, workdir, run_id)
        return Response(
            parts_csv(found.result).encode("utf-8-sig"),  # the BOM lets Excel read UTF-8
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="pipeline_c_{run_id}.csv"'},
        )

    @app.get("/file/{run_id}/{source_id}.pdf")
    def uploaded_pdf(run_id: str, source_id: str) -> Response:
        """The uploaded PDF, shown in the browser; a link adds ``#page=N`` to open that page."""
        found = _get(runs, workdir, run_id)
        source = next((s for s in found.result.sources if s.source_id == source_id), None)
        path = found.folder / source.uri if source is not None else None
        if path is None or not path.is_file():
            raise HTTPException(404, "No such file")
        return Response(
            path.read_bytes(),
            media_type="application/pdf",
            headers={"Content-Disposition": f'inline; filename="{source.uri}"'},
        )

    @app.get("/callout/{run_id}/{source_id}/{page}.png")
    def callout(
        run_id: str,
        source_id: str,
        page: int,
        x: float,
        y: float,
        w: float = 0.0,
        tx: float | None = None,
        ty: float | None = None,
    ) -> Response:
        """The drawing around a part's callout: the callout ringed in red, and where its line
        touches the part in green."""
        found = _get(runs, workdir, run_id)
        source = next((s for s in found.result.sources if s.source_id == source_id), None)
        if source is None:
            raise HTTPException(404, "No such source")
        try:
            tip = (tx, ty) if tx is not None and ty is not None else None
            png = callout_png(found.folder / source.uri, page, x, y, text_width=w, tip=tip)
        except (OSError, RuntimeError, ImportError, IndexError) as exc:
            raise HTTPException(404, f"No drawing: {type(exc).__name__}") from exc
        return Response(png, media_type="image/png")

    @app.get("/preview/{run_id}/{source_id}/{page}.png")
    def preview(run_id: str, source_id: str, page: int) -> Response:
        found = _get(runs, workdir, run_id)
        source = next((s for s in found.result.sources if s.source_id == source_id), None)
        if source is None:
            raise HTTPException(404, "No such source")
        try:
            png = render_page_png(found.folder / source.uri, page)
        except (OSError, RuntimeError, ImportError, IndexError) as exc:
            raise HTTPException(404, f"No preview: {type(exc).__name__}") from exc
        return Response(png, media_type="image/png")

    return app


class _RunNotFound(Exception):
    """A result page's run is in neither the demo's memory nor its folder."""


RUN_ID = re.compile(r"[0-9a-f]{8}")  # uuid4().hex[:8]; anything else could name another folder


def _save(folder: Path, result: PipelineResult, stats: _Stats) -> None:
    (folder / "result.json").write_text(result.model_dump_json(), encoding="utf-8")
    (folder / "summary.json").write_text(json.dumps(asdict(stats)), encoding="utf-8")


def _get(runs: dict[str, _Run], workdir: Path, run_id: str) -> _Run:
    """The run in memory, or saved in ``workdir`` by an earlier start of the demo."""
    if run_id in runs:
        return runs[run_id]
    folder = workdir / run_id
    if not RUN_ID.fullmatch(run_id) or not (folder / "result.json").is_file():
        raise _RunNotFound(run_id)
    result = PipelineResult.model_validate_json((folder / "result.json").read_text("utf-8"))
    saved = json.loads((folder / "summary.json").read_text("utf-8"))
    saved["ocr_pages"] = [tuple(p) for p in saved.get("ocr_pages", [])]
    runs[run_id] = _Run(folder, result, _Stats(**saved))
    return runs[run_id]


# --- the parts, as rows -----------------------------------------------------------------------
@dataclass(frozen=True)
class _Callout:
    """Where a part is called out on the exploded view, read back from its citation."""

    page: int
    x: int
    y: int
    width: int
    locator: str
    tip: tuple[int, int] | None = None  # where the callout's line touches the part


@dataclass(frozen=True)
class _PartRow:
    ref: str
    part_number: str
    description: str
    confidence: float
    ocr: bool
    source_id: str
    page: int | None
    locator: str
    drawing: _Callout | None = None


def _part_rows(result: PipelineResult) -> list[_PartRow]:
    """One row per part fact, in reference order."""
    rows = []
    for fact in sorted((f for f in result.facts if f.key.startswith("part_")), key=_ref_order):
        cite = fact.citations[0]
        number, _, description = str(fact.value).partition(" ")
        rows.append(
            _PartRow(
                ref=fact.key.removeprefix("part_").replace("_", "-"),
                part_number=number,
                description=description,
                confidence=fact.confidence,
                ocr="(OCR)" in (cite.locator or ""),
                source_id=cite.source_id,
                page=_page_number(cite.locator),
                locator=cite.locator or "",
                drawing=_drawing_callout(fact),
            )
        )
    return rows


def _drawing_callout(fact: Fact) -> _Callout | None:
    for cite in fact.citations[1:]:
        if cite.locator and (m := DRAWING_CITATION.fullmatch(cite.locator)):
            tip = (int(m["tx"]), int(m["ty"])) if m["tx"] else None
            page, x, y, width = int(m["page"]), int(m["x"]), int(m["y"]), int(m["width"])
            return _Callout(page, x, y, width, cite.locator, tip)
    return None


def parts_csv(result: PipelineResult) -> str:
    """The parts as CSV, one row per part, with where each was read."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    for r in _part_rows(result):
        writer.writerow(
            [
                r.ref,
                r.part_number,
                r.description,
                r.confidence,
                "OCR" if r.ocr else "text layer",
                r.page or "",
                r.locator,
                r.drawing.locator if r.drawing else "",
            ]
        )
    return out.getvalue()


# --- HTML -------------------------------------------------------------------------------------
def _esc(value: object) -> str:
    return html.escape(str(value))


def is_web_url(url: str) -> bool:
    """Only http(s) addresses become links: a typed ``javascript:`` URL must never be one."""
    parts = urlparse(url)
    return parts.scheme in ("http", "https") and bool(parts.netloc)


@dataclass(frozen=True)
class _Links:
    """Citations as links to the copy Pipeline C read: the uploaded PDF at its page (``#page=N``
    opens a page in browsers' PDF viewers). Never to a site's copy, which may be another
    revision with other page numbers."""

    run_id: str

    def cite(self, source_id: str, page: int | None, label: str) -> str:
        if page is None:
            return _esc(label)
        return (
            f'<a href="/file/{self.run_id}/{_esc(source_id)}.pdf#page={page}" target="_blank" '
            f'rel="noopener" title="Open the PDF at this page">{_esc(label)}</a>'
        )

    def callout(self, source_id: str, callout: _Callout | None, ref: str) -> str:
        if callout is None:
            return '<span class="none">not found</span>'
        tip, title = "", "Show this part on the drawing, its callout ringed"
        if callout.tip:
            tip = f"&amp;tx={callout.tip[0]}&amp;ty={callout.tip[1]}"
            title += " in red and the part, where the callout's line touches it, in green"
        return (
            f'<a href="/callout/{self.run_id}/{_esc(source_id)}/{callout.page}.png'
            f'?x={callout.x}&amp;y={callout.y}&amp;w={callout.width}{tip}" target="_blank" '
            f'rel="noopener" title="{title}">'
            f"p. {callout.page}, callout {_esc(ref)}{' → part' if callout.tip else ''}</a>"
        )


def _upload_form() -> str:
    options = "".join(
        f'<option value="{key}">{_esc(key.replace("_", " "))}</option>' for key in INPUT_TYPES
    )
    modes = "".join(f'<option value="{key}">{_esc(MODE_LABELS[key])}</option>' for key in MODES)
    return f"""
<p class="lead">Upload a machine's manual, schematic or layout drawing (PDF). Pipeline C reads
its parts lists and shows the machine, every part, and the page each one came from.</p>
<form action="/run" method="post" enctype="multipart/form-data" class="card">
  <label>Files (PDF)<input type="file" name="files" accept=".pdf" multiple required></label>
  <label>Input type<select name="input_type">{options}</select></label>
  <label>Read mode<select name="mode">{modes}</select></label>
  <label>Model (optional, for a manual with several, e.g. T33902)
    <input type="text" name="model" placeholder="the first one found"></label>
  <label>Downloaded from (optional: the address the PDF came from, shown as its provenance)
    <input type="url" name="source_url" size="60"
      placeholder="https://cdn0.grizzly.com/manuals/t33901_m.pdf"></label>
  <button type="submit">Run Pipeline C</button>
  <p class="none">OCR takes about 30 s a page on this computer's CPU; "auto" uses it only for
  pages with almost no text.</p>
</form>"""


def _summary_html(result: PipelineResult, rows: list[_PartRow], stats: _Stats) -> str:
    names = {s.source_id: s.title or s.uri for s in result.sources}
    list_pages = sorted({(r.source_id, r.page) for r in rows if r.page is not None})
    severities = Counter(i.severity for i in result.issues)
    by_ocr = sum(1 for r in rows if r.ocr)
    tiles = [
        ("Total pages", sum(stats.pages.values()) if stats.pages else "–"),
        ("Parts-list pages", _pages_label(list_pages, names) or "none"),
        ("Parts", len(rows)),
        ("On the drawing", _drawing_tile(rows)),
        ("Read by OCR", f"{_count(by_ocr, 'part')} · {_count(len(stats.ocr_pages), 'page')} sent"),
        (
            "Issues",
            " · ".join(f"{n} {s}" for s, n in sorted(severities.items())) or "none",
        ),
        ("Time", f"{stats.seconds:.1f} s"),
        ("Mode", stats.mode),
        ("Model asked for", stats.model or "none (the first found)"),
    ]
    files = "".join(
        f"<li>{_esc(s.title or s.uri)}: "
        + (_count(stats.pages[s.uri], "page") if s.uri in stats.pages else "not read")
        + (
            f' · SHA-256 <code title="{_esc(s.sha256)}">{_esc(s.sha256[:16])}…</code>'
            if s.sha256
            else ""
        )
        + "</li>"
        for s in result.sources
    )
    if stats.source_url and len(result.sources) == 1:
        files += (
            f'<li>Downloaded from (as given): <a href="{_esc(stats.source_url)}" '
            f'target="_blank" rel="noopener noreferrer">{_esc(stats.source_url)}</a>. The site\'s '
            "copy may be a newer revision: the citations link to this copy.</li>"
        )
    return (
        '<div class="tiles">'
        + "".join(
            f'<div class="tile"><span>{_esc(label)}</span><b>{_esc(value)}</b></div>'
            for label, value in tiles
        )
        + f'</div><ul class="files">{files}</ul>'
    )


def _drawing_tile(rows: list[_PartRow]) -> str:
    """``p. 48 · 151 of 151 parts``, or ``none found``."""
    drawn = [r for r in rows if r.drawing is not None]
    if not drawn:
        return "none found"
    pages = ", ".join(str(p) for p in sorted({r.drawing.page for r in drawn if r.drawing}))
    return f"p. {pages} · {len(drawn)} of {_count(len(rows), 'part')}"


def _count(n: int, word: str) -> str:
    """``1 page``, ``2 pages``, ``0 pages``."""
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _pages_label(pages: list[tuple[str, int]], names: dict[str, str]) -> str:
    """``[("src-1", 49), ("src-1", 50)]`` -> ``p. 49, 50`` (with file names when several)."""
    by_source: dict[str, list[int]] = {}
    for sid, page in pages:
        by_source.setdefault(sid, []).append(page)
    parts = [
        ("" if len(by_source) == 1 else f"{names.get(sid, sid)} ")
        + ("p. " if len(ps) == 1 else "pp. ")
        + ", ".join(str(p) for p in ps)
        for sid, ps in by_source.items()
    ]
    return "; ".join(parts)


def _parts_html(rows: list[_PartRow], names: dict[str, str], links: _Links) -> str:
    if not rows:
        return '<p class="none">No parts found.</p>'
    several = len({r.source_id for r in rows}) > 1
    page_options = "".join(
        f'<option value="{_esc(sid)}:{page}">'
        f"{_esc(names.get(sid, sid) + ', ' if several else '')}PDF p. {page}</option>"
        for sid, page in sorted({(r.source_id, r.page) for r in rows if r.page is not None})
    )
    body = "".join(
        f'<tr data-page="{_esc(r.source_id)}:{r.page or ""}" data-ocr="{int(r.ocr)}" '
        f'data-search="{_esc(f"{r.ref} {r.part_number} {r.description}".lower())}">'
        f"<td>{_esc(r.ref)}</td><td>{_esc(r.part_number)}</td><td>{_esc(r.description)}</td>"
        f'<td class="num">{r.confidence:.1f}</td>'
        f"<td>{links.cite(r.source_id, r.page, r.locator)}{OCR_BADGE if r.ocr else ''}</td>"
        f"<td>{links.callout(r.source_id, r.drawing, r.ref)}</td></tr>"
        for r in rows
    )
    return f"""
<div class="filters">
  <input id="q" type="search" placeholder="Search ref, part # or description">
  <select id="pagefilter"><option value="">All pages</option>{page_options}</select>
  <label class="inline"><input id="ocronly" type="checkbox"> OCR only</label>
  <span id="shown" class="none"></span>
</div>
<table id="parts"><thead><tr><th>Ref</th><th>Part #</th><th>Description</th>
<th>Confidence</th><th>Cited from</th><th>On the drawing</th></tr></thead>
<tbody>{body}</tbody></table>"""


def _issues_html(result: PipelineResult) -> str:
    severities = Counter(i.severity for i in result.issues)
    buttons = f'<button type="button" class="chip on" data-sev="all">all {len(result.issues)}'
    buttons += "</button>" + "".join(
        f'<button type="button" class="chip {_esc(s)}" data-sev="{_esc(s)}">{_esc(s)} {n}</button>'
        for s, n in sorted(severities.items())
    )
    items = "".join(
        f'<li class="{_esc(i.severity)}" data-severity="{_esc(i.severity)}">'
        f"<b>{_esc(i.severity)}</b> {_esc(i.message)}</li>"
        for i in result.issues
    )
    return f'<div class="filters">{buttons}</div><ul class="issues">{items}</ul>'


def _result_html(run_id: str, result: PipelineResult, stats: _Stats | None = None) -> str:
    stats = stats or _Stats()
    names = {s.source_id: s.title or s.uri for s in result.sources}
    rows = _part_rows(result)
    links = _Links(run_id)
    identity = result.identity
    if identity is None:
        machine = '<p class="none">No machine identified.</p>'
    else:
        machine = f"""
<dl class="ident">
  <dt>Manufacturer</dt><dd>{_esc(identity.manufacturer or "not found")}</dd>
  <dt>Model</dt><dd>{_esc(identity.model)}</dd>
  <dt>Confidence</dt><dd>{identity.confidence:.1f}</dd>
  <dt>Cited from</dt><dd>{
            "; ".join(
                links.cite(c.source_id, _page_number(c.locator), c.locator or "")
                for c in identity.citations
            )
        }</dd>
</dl>"""
    cited = sorted(
        {(r.source_id, r.page) for r in rows if r.page is not None}
        | {(r.source_id, r.drawing.page) for r in rows if r.drawing is not None}
    )
    previews = "".join(
        f'<figure><img src="/preview/{run_id}/{_esc(sid)}/{page}.png" alt="PDF page {page}" '
        f'loading="lazy"><figcaption>{links.cite(sid, page, caption)}</figcaption></figure>'
        for sid, page in cited
        for caption in [f"{names.get(sid, sid)}, PDF p. {page}"]
    )
    return f"""
<p><a href="/">&larr; Run another file</a> &nbsp;·&nbsp;
<a href="/result/{run_id}.json">Download result (JSON)</a> &nbsp;·&nbsp;
<a href="/result/{run_id}.csv">Download parts (CSV)</a></p>
<section class="card"><h2>Summary</h2>{_summary_html(result, rows, stats)}</section>
<section class="card"><h2>Machine</h2>{machine}</section>
<section class="card"><h2>Parts <span class="count">{len(rows)}</span></h2>
{_parts_html(rows, names, links)}</section>
{_groups_html(result, rows, links)}
{_components_html(result, links)}
{_dimensions_html(result, links)}
<section class="card"><h2>Issues for the reviewer</h2>{_issues_html(result)}</section>
<section class="card"><h2>Cited pages</h2><div class="previews">{
        previews or '<p class="none">No pages to show.</p>'
    }</div></section>
<p class="foot">{_esc(result.produced_by)} · result {_esc(result.result_id)} ·
needs human review: {_esc(result.needs_human_review)}</p>
<script>{_SCRIPT}</script>"""


def _groups_html(result: PipelineResult, rows: list[_PartRow], links: _Links) -> str:
    """The sub-assemblies drawn in dashed boxes (facts ``assembly_*``), each with its parent's
    name from the parts list, its parts, and a link to the drawing's page."""
    groups = sorted((f for f in result.facts if f.key.startswith("assembly_")), key=_ref_order)
    if not groups:
        return ""
    names = {r.ref: r.description for r in rows}
    items = []
    for fact in groups:
        cite = fact.citations[0]
        locator = cite.locator or ""
        _, joined, parent = locator.partition("its dashed line to callout ")
        members = [m.strip() for m in str(fact.value).split(",")]
        title = f"{_esc(parent)} · {_esc(names.get(parent, ''))}" if joined else "No parent found"
        parts = ", ".join(
            f'<span title="{_esc(names.get(m, ""))}">{_esc(m)}</span>' for m in members
        )
        page = _page_number(locator)
        where = links.cite(cite.source_id, page, f"PDF p. {page}")
        items.append(
            f'<li><b>{title}</b> <span class="count">{len(members)} parts</span> · {where}'
            f'<br><span class="members">{parts}</span></li>'
        )
    return (
        f'<section class="card"><h2>Sub-assemblies <span class="count">{len(groups)}</span></h2>'
        f'<p class="none">Drawn in dashed boxes on the exploded view.</p>'
        f'<ul class="groups">{"".join(items)}</ul></section>'
    )


def _components_html(result: PipelineResult, links: _Links) -> str:
    """The components labelled on the wiring diagram (facts ``electrical_*``), in label order."""
    facts = [f for f in result.facts if f.key.startswith("electrical_")]
    if not facts:
        return ""
    rows = []
    for fact in facts:
        cite = fact.citations[0]
        name, _, specs = str(fact.value).partition(": ")
        page = _page_number(cite.locator)
        shown = _esc(specs) or '<span class="none">none</span>'
        where = links.cite(cite.source_id, page, f"PDF p. {page}")
        rows.append(f"<tr><td>{_esc(name)}</td><td>{shown}</td><td>{where}</td></tr>")
    return (
        f'<section class="card"><h2>Electrical components <span class="count">{len(facts)}</span>'
        '</h2><p class="none">Labelled on the wiring diagram; the wires between them are not read '
        "yet.</p><table><thead><tr><th>Component</th><th>Model and ratings</th><th>Cited from</th>"
        f"</tr></thead><tbody>{''.join(rows)}</tbody></table></section>"
    )


def _dimensions_html(result: PipelineResult, links: _Links) -> str:
    """The named dimensions on layout drawings (facts ``dimension_*``), in the order read."""
    facts = [f for f in result.facts if f.key.startswith("dimension_")]
    if not facts:
        return ""
    rows = []
    for fact in facts:
        cite = fact.citations[0]
        page = _page_number(cite.locator)
        name = (cite.locator or "").partition('"')[2].rpartition('"')[0] or fact.key
        rows.append(
            f'<tr><td>{_esc(name)}</td><td class="num">{float(fact.value):.3f} m</td>'
            f"<td>{_esc(fact.original or '')}</td>"
            f"<td>{links.cite(cite.source_id, page, f'PDF p. {page}')}</td></tr>"
        )
    return (
        f'<section class="card"><h2>Dimensions <span class="count">{len(facts)}</span></h2>'
        '<p class="none">Named on the layout drawing; its millimetres checked against its '
        "inches. Dimensions without a name are not read.</p><table><thead><tr><th>Name</th>"
        "<th>Metres</th><th>As printed</th><th>Cited from</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></section>"
    )


def _ref_order(fact: Fact) -> tuple[int, ...]:
    """Sort ``part_63`` before ``part_70_1`` before ``part_102`` (manuals list two columns)."""
    numbers = fact.key.removeprefix("part_").removeprefix("assembly_").split("_")
    return tuple(int(n) if n.isdigit() else 0 for n in numbers)


def _page_number(locator: str | None) -> int | None:
    """``"PDF p. 49, T33901 Main Parts List"`` and ``"PDF p. 49 (OCR), ..."`` -> 49."""
    if not locator or not locator.startswith("PDF p. "):
        return None
    digits = locator.removeprefix("PDF p. ").split(",")[0].removesuffix("(OCR)").strip()
    return int(digits) if digits.isdigit() else None


# The filters run in the browser: the page holds every part, and hides the rows that do not match.
_SCRIPT = """
(function () {
  const q = document.getElementById('q');
  if (q) {
    const page = document.getElementById('pagefilter');
    const ocr = document.getElementById('ocronly');
    const shown = document.getElementById('shown');
    const rows = Array.from(document.querySelectorAll('#parts tbody tr'));
    const apply = () => {
      const text = q.value.trim().toLowerCase();
      let n = 0;
      for (const row of rows) {
        const ok = (!text || row.dataset.search.includes(text))
          && (!page.value || row.dataset.page === page.value)
          && (!ocr.checked || row.dataset.ocr === '1');
        row.hidden = !ok;
        if (ok) n += 1;
      }
      shown.textContent = 'showing ' + n + ' of ' + rows.length;
    };
    q.addEventListener('input', apply);
    page.addEventListener('change', apply);
    ocr.addEventListener('change', apply);
    apply();
  }
  const chips = Array.from(document.querySelectorAll('[data-sev]'));
  for (const chip of chips) {
    chip.addEventListener('click', () => {
      for (const other of chips) other.classList.toggle('on', other === chip);
      for (const li of document.querySelectorAll('.issues li')) {
        li.hidden = !(chip.dataset.sev === 'all' || li.dataset.severity === chip.dataset.sev);
      }
    });
  }
})();
"""

_CSS = """
body{font-family:system-ui,sans-serif;margin:0;background:#f5f6f8;color:#1d2330}
header{background:#1d2330;color:#fff;padding:14px 24px} header b{color:#7fd1ae}
main{max-width:1100px;margin:0 auto;padding:20px}
.card{background:#fff;border-radius:10px;padding:16px 20px;margin:14px 0;box-shadow:0 1px 3px #0002}
h2{margin:0 0 10px;font-size:18px}
.count{background:#e6ecf5;border-radius:10px;padding:1px 9px;font-size:14px}
label{display:block;margin:10px 0} input,select{display:block;margin-top:4px}
label.inline{display:inline-flex;align-items:center;gap:6px;margin:0}
label.inline input{display:inline;margin:0}
button{background:#2b6cb0;color:#fff;border:0;border-radius:6px;padding:9px 18px;font-size:15px;
cursor:pointer}
table{border-collapse:collapse;width:100%;font-size:14px}
th,td{border-bottom:1px solid #e3e6ea;padding:5px 8px;text-align:left}
thead th{position:sticky;top:0;background:#fff} td.num{font-variant-numeric:tabular-nums}
tr[hidden],li[hidden]{display:none}
.ident{display:grid;grid-template-columns:130px 1fr;gap:4px 10px;margin:0}
.ident dt{color:#5b6475} .issues{padding-left:18px} .issues li{margin:4px 0}
.warning b{color:#b7791f} .error b{color:#c53030} .info b{color:#2b6cb0}
.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(180px,1fr));gap:10px}
.tile{background:#f5f6f8;border-radius:8px;padding:10px 12px}
.tile span{display:block;font-size:12px;color:#5b6475;text-transform:uppercase;letter-spacing:.03em}
.tile b{display:block;margin-top:4px;font-size:16px}
.groups{list-style:none;padding:0;margin:0} .groups li{padding:8px 0;border-top:1px solid #e3e6ea}
.groups .members{color:#5b6475;font-size:14px}
.files{margin:10px 0 0;padding-left:18px;color:#5b6475;font-size:14px}
.filters{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin:0 0 10px}
.filters input,.filters select{margin:0;padding:6px 8px;border:1px solid #cfd5dd;border-radius:6px}
.filters input[type=search]{min-width:260px}
.chip{background:#e6ecf5;color:#1d2330;padding:5px 12px;font-size:13px;border-radius:14px}
.chip.on{background:#2b6cb0;color:#fff}
.badge{background:#fdf0d5;color:#8a5a00;border-radius:6px;padding:0 6px;font-size:12px}
.previews{display:flex;flex-wrap:wrap;gap:12px} figure{margin:0;width:320px}
figure img{width:100%;border:1px solid #d5d9df} figcaption{font-size:13px;color:#5b6475}
.none,.foot{color:#5b6475} .lead{max-width:700px}
a{color:#2b6cb0} code{font-size:12px}
"""


def _page(title: str, body: str) -> str:
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{_esc(title)}</title>
<style>{_CSS}</style></head><body><header><b>MoonWalkers</b> · Pipeline C demo
(layout drawings + schematics)</header><main>{body}</main></body></html>"""


def main() -> None:
    import uvicorn

    engine = EasyOcrEngine()
    app = create_app(
        ocr=easyocr_reader(engine=engine),
        ocr_words=easyocr_words(engine=engine),
        workdir=DEMO_FOLDER,
    )
    print(f"Pipeline C demo: runs are saved in {DEMO_FOLDER}")
    uvicorn.run(app, host="127.0.0.1", port=8001)


if __name__ == "__main__":
    main()
