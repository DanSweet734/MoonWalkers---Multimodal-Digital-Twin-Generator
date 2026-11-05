"""Pipeline C 0.1.0: a machine's parts list, read from its manual (owner: Shankar Kiran Ragavender).

It reads PDF documents given as layout drawings or schematics, finds the titled parts lists
(``parts_list.py``), and returns the machine's identity and one cited fact per part. It carries no
parts or joints: one result per twin carries geometry, Pipeline B's (decision 0021). Anything it
cannot read becomes an issue for the reviewer, never a guess.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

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
from .parts_list import (
    PartsListPage,
    fact_key,
    find_manufacturer,
    has_untitled_parts_table,
    read_parts_list_page,
)

VERSION = "0.1.0"
PageReader = Callable[[Path], list[str]]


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


class PartsListPipeline(Pipeline):
    pipeline_id = PipelineId.C

    def __init__(self, read_pages: PageReader = read_pdf_pages, data_dir: Path | None = None):
        self._read_pages = read_pages
        self._data_dir = data_dir

    def run(self, job_id: str, sources: list[Source]) -> PipelineResult:
        # Imported here: moonwalkers.workspace imports the pipelines package, which imports this.
        from moonwalkers.workspace import default_data_dir

        data_dir = self._data_dir or default_data_dir()
        issues: list[Issue] = [
            Issue(
                severity="info",
                message=f"Pipeline C {VERSION} reads a manual's parts lists only: the exploded "
                "view's drawing, facility layouts and schematics are not read yet, and a parts "
                "list gives no sizes or positions.",
            )
        ]
        found: list[_Found] = []
        manufacturer: tuple[str, Citation] | None = None

        for source in sources:
            if source.kind != "file" or not source.uri.lower().endswith(".pdf"):
                issues.append(_not_read(source, "Pipeline C reads PDF files only"))
                continue
            try:
                texts = self._read_pages(data_dir / source.uri)
            # Missing (OSError), broken (pypdfium2's PdfiumError is a RuntimeError), or pypdfium2
            # not installed (a dev dependency only): an issue, and the other sources still run.
            except (OSError, RuntimeError, ImportError) as exc:
                issues.append(_not_read(source, f"{type(exc).__name__}: {exc}"))
                continue
            for page, text in enumerate(texts, start=1):
                parts = read_parts_list_page(text)
                if parts is not None:
                    found.append(_Found(source, page, parts))
                elif has_untitled_parts_table(text):
                    issues.append(
                        Issue(
                            severity="info",
                            message=f"{source.title or source.uri}, PDF p. {page}: a parts table "
                            "without a 'Parts List' title (labels, for example) was not read.",
                            ref=source.source_id,
                        )
                    )
                if manufacturer is None and (named := find_manufacturer(text)):
                    name, line = named
                    manufacturer = (name, _cite(source, page, line))

        models = list(dict.fromkeys(f.parts.model for f in found))
        if not models:
            issues.append(Issue(severity="warning", message="No titled parts list was found."))
            return self._result(job_id, sources, None, [], issues)

        model = models[0]
        if len(models) > 1:
            others = ", ".join(
                f"{m} (PDF p. {', '.join(str(f.page) for f in found if f.parts.model == m)})"
                for m in models[1:]
            )
            issues.append(
                Issue(
                    severity="warning",
                    message=f"The document has parts lists for several models; this result is "
                    f"{model}'s, the first. Not used: {others}. Check that {model} is the "
                    "machine requested.",
                )
            )
        pages = [f for f in found if f.parts.model == model]
        identity = self._identity(
            model, pages[0], manufacturer, several=len(models) > 1, issues=issues
        )
        return self._result(job_id, sources, identity, self._facts(pages, issues), issues)

    def _identity(
        self,
        model: str,
        first: _Found,
        manufacturer: tuple[str, Citation] | None,
        *,
        several: bool,
        issues: list[Issue],
    ) -> MachineIdentity:
        citations = [_cite(first.source, first.page, first.parts.title)]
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
            confidence=0.7 if several or name is None else 0.9,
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
                facts[key] = Fact(
                    key=key,
                    value=f"{row.part_number} {row.description}",
                    confidence=0.9,
                    citations=[_cite(f.source, f.page, row.text, f.parts.title)],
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


def _cite(source: Source, page: int, quote: str, where: str | None = None) -> Citation:
    locator = f"PDF p. {page}" + (f", {where}" if where else "")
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
