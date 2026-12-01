"""Pipeline C 0.5.0: sub-assemblies drawn in dashed boxes on the exploded view. The stand-ins are
laid out as on the T33901 manual's PDF p. 48: a dashed box around 70-1 to 70-14 at (51, 563)-(173,
696) pt, and a dashed line from its right side, at y = 598, to callout 70; the box around 99-1
and 99-2 is joined to 99 by short solid dashes instead (worklog 2026-11-30)."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from moonwalkers.contracts.pipeline_result import InputType, PipelineResult, Source
from moonwalkers.pipelines.c.demo import create_app
from moonwalkers.pipelines.c.drawings import (
    Drawing,
    Group,
    Line,
    PageWords,
    Word,
    find_groups,
    read_pdf_dashed_lines,
    read_pdf_lines,
)
from moonwalkers.pipelines.c.pipeline import PartsListPipeline

HEADER = "REF PART # DESCRIPTION REF PART # DESCRIPTION\r\n"
COVER = "COPYRIGHT © SEPTEMBER, 2023 BY GRIZZLY INDUSTRIAL, INC., REVISED DECEMBER, 2023\r\n"
PARTS = (
    HEADER + "63 PT33901063 QUILL 70 PT33901070 BELT GUARD ASSEMBLY\r\n"
    "70-1 PT33901070-1 KNOB 70-2 PT33901070-2 HEX BOLT\r\n T33901 Main Parts List"
)
CALLOUTS = {
    "70": Word("70", 195, 598, 12, 10),
    "70-1": Word("70-1", 100, 600, 20, 10),
    "70-2": Word("70-2", 120, 650, 20, 10),
    "63": Word("63", 300, 300, 12, 10),
}
GUARD_BOX: Line = ((51, 563), (173, 563), (173, 696), (51, 696), (51, 563))
TO_70: Line = ((173, 598), (187, 598))  # ends 2 pt left of the "70" box
DASHES_TO_70: list[Line] = [
    ((173, 598), (176, 598)),
    ((178.5, 598), (181.5, 598)),
    ((184, 598), (187, 598)),
]


def drawing(**callouts: Word) -> Drawing:
    return Drawing(3, 612, 792, "T33901 Main", callouts or dict(CALLOUTS), (), ())


# --- find_groups -------------------------------------------------------------------------------
def test_a_dashed_box_is_a_sub_assembly_joined_to_its_parent() -> None:
    (group,) = find_groups(drawing(), [GUARD_BOX, TO_70])
    assert group == Group(3, ("70-1", "70-2"), (51, 563, 173, 696), "70")


def test_a_line_drawn_as_short_solid_dashes_also_joins_the_parent() -> None:
    (group,) = find_groups(drawing(), [GUARD_BOX], solid=DASHES_TO_70)
    assert group.parent == "70"


def test_a_line_that_starts_too_far_from_the_box_joins_nothing() -> None:
    far = ((182.0, 598.0), (187.0, 598.0))  # 9 pt from the box's side
    (group,) = find_groups(drawing(), [GUARD_BOX, far])
    assert group.parent is None


def test_a_box_around_one_callout_and_short_dashes_are_not_groups() -> None:
    one = ((280, 290), (320, 290), (320, 310), (280, 310), (280, 290))  # around 63 only
    assert find_groups(drawing(), [one, TO_70]) == []
    assert find_groups(drawing(), []) == []


def test_the_pdf_readers_tell_dashed_lines_from_solid_ones(tmp_path: Path) -> None:
    pdfium = pytest.importorskip("pypdfium2")
    import ctypes

    raw = pdfium.raw
    pdf = pdfium.PdfDocument.new()
    page = pdf.new_page(612, 792)
    for y, dashes in ((100.0, (6.0, 4.0)), (200.0, ())):
        path_obj = raw.FPDFPageObj_CreateNewPath(50.0, 792 - y)
        raw.FPDFPath_LineTo(path_obj, 150.0, 792 - y)
        raw.FPDFPath_SetDrawMode(path_obj, raw.FPDF_FILLMODE_NONE, True)
        if dashes:
            array = (ctypes.c_float * len(dashes))(*dashes)
            raw.FPDFPageObj_SetDashArray(path_obj, array, len(dashes), 0.0)
        raw.FPDFPage_InsertObject(page.raw, path_obj)
    raw.FPDFPage_GenerateContent(page.raw)
    path = tmp_path / "dashes.pdf"
    pdf.save(path)
    pdf.close()
    ((dashed_start, _),) = read_pdf_dashed_lines(path, 1)
    ((solid_start, _),) = read_pdf_lines(path, 1)
    assert dashed_start == pytest.approx((50.0, 100.0), abs=0.01)
    assert solid_start == pytest.approx((50.0, 200.0), abs=0.01)


# --- the pipeline ------------------------------------------------------------------------------
def run(
    dashed: list[Line] | Exception, solid: list[Line] = (), callouts: dict[str, Word] = CALLOUTS
) -> PipelineResult:
    def read_dashed(_path: Path, _page: int) -> list[Line]:
        if isinstance(dashed, Exception):
            raise dashed
        return list(dashed)

    view = PageWords(3, 612, 792, (Word("T33901 Main", 60, 40, 60), *callouts.values()))
    blank = [PageWords(1, 612, 792, ()), PageWords(2, 612, 792, ())]
    source = Source(
        source_id="src-manual",
        kind="file",
        input_type=InputType.LAYOUT_DRAWING,
        uri="manual.pdf",
        retrieved_at=datetime(2026, 11, 30, tzinfo=UTC),
    )
    pipeline = PartsListPipeline(
        read_pages=lambda _path: [COVER, PARTS],
        data_dir=Path("data"),
        read_words=lambda _path: [*blank, view],
        read_lines=lambda _path, _page: list(solid),
        read_dashed=read_dashed,
    )
    result = pipeline.run("job-1", [source])
    return PipelineResult.model_validate(result.model_dump())  # the contract still applies


def test_each_sub_assembly_is_a_cited_fact() -> None:
    result = run([GUARD_BOX, TO_70])
    (guard,) = [f for f in result.facts if f.key.startswith("assembly_")]
    assert guard.key == "assembly_70" and guard.value == "70-1, 70-2"
    assert guard.confidence == 0.9
    assert guard.citations[0].locator == (
        "PDF p. 3, exploded view, dashed box around callouts 70-1 to 70-2 at (51, 563)-(173, 696)"
        " pt, its dashed line to callout 70"
    )
    assert sum(f.key.startswith("part_") for f in result.facts) == 4  # the parts are unchanged
    assert any(
        "1 dashed boxes draw sub-assemblies: 70 (2 parts)" in i.message for i in result.issues
    )


def test_a_box_holding_another_assemblys_part_is_noted() -> None:
    inside = {**CALLOUTS, "63": Word("63", 150, 620, 12, 10)}  # 63 drawn inside 70's box
    result = run([GUARD_BOX, TO_70], callouts=inside)
    assert any("but 63 are not numbered 70-n" in i.message for i in result.issues)


def test_a_box_without_a_parent_gets_its_own_key_and_a_note() -> None:
    result = run([GUARD_BOX])
    (guard,) = [f for f in result.facts if f.key.startswith("assembly_")]
    assert guard.key == "assembly_p3_70_1" and "dashed line" not in guard.citations[0].locator
    assert any("has no line to a parent callout" in i.message for i in result.issues)


def test_dashed_lines_that_cannot_be_read_lose_only_the_sub_assemblies() -> None:
    result = run(RuntimeError("broken page"), solid=[((185.0, 598.0), (178.0, 610.0))])
    assert not any(f.key.startswith("assembly_") for f in result.facts)
    (note,) = [i for i in result.issues if "dashed lines were not read" in i.message]
    assert note.severity == "info" and "no sub-assembly is read" in note.message
    seventy = next(f for f in result.facts if f.key == "part_70")
    assert "pointing to" in seventy.citations[1].locator  # its leader is still followed


# --- the demo page -----------------------------------------------------------------------------
def test_the_demo_lists_sub_assemblies_apart_from_the_parts() -> None:
    view = PageWords(3, 612, 792, (Word("T33901 Main", 60, 40, 60), *CALLOUTS.values()))
    c = TestClient(
        create_app(
            read_pages=lambda _path: [COVER, PARTS, ""],
            read_words=lambda _path: [view],
            read_lines=lambda _path, _page: [],
            read_dashed=lambda _path, _page: [GUARD_BOX, TO_70],
        )
    )
    page = c.post(
        "/run", files=[("files", ("manual.pdf", b"%PDF-1.4 stand-in", "application/pdf"))]
    ).text
    assert 'Sub-assemblies <span class="count">1</span>' in page
    assert "<b>70 · BELT GUARD ASSEMBLY</b>" in page and "2 parts" in page
    assert 'Parts <span class="count">4</span>' in page  # the assembly is not a part row
