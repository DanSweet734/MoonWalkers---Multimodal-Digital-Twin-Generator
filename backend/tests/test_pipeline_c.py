"""Pipeline C 0.1.0: a machine's parts list, read from its manual. The page texts here are short
stand-ins laid out as pypdfium2 reads the T33901 manual's pages (PDF pp. 1, 49, 50, 52, 54); the
manual itself is never in the tests (CLAUDE.md, rule 5)."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from moonwalkers.contracts.pipeline_result import InputType, PipelineId, PipelineResult, Source
from moonwalkers.pipelines import c, default_pipelines
from moonwalkers.pipelines.c.parts_list import (
    PartsRow,
    fact_key,
    find_manufacturer,
    has_untitled_parts_table,
    parse_rows,
    read_parts_list_page,
)
from moonwalkers.pipelines.c.pipeline import PartsListPipeline, read_pdf_pages

HEADER = (
    "-47- BUY PARTS ONLINE AT GRIZZLY.COM!\r\nREF PART # DESCRIPTION REF PART # DESCRIPTION\r\n"
)
COVER = (
    "COPYRIGHT © SEPTEMBER, 2023 BY GRIZZLY INDUSTRIAL, INC., REVISED DECEMBER, 2023 (CS)\r\n"
    "MODEL T33901/T33902\r\n"
)
T33901_P1 = (
    HEADER + "1 PT33901001 V-BELT A-565 55 PT33901055 DEPTH COLLAR\r\n"
    "61 PT33901061 SPACER 47 X 59 X 2.5MM RUBBER\r\n"
    "63 PT33901063 QUILL 70-1 PT33901070-1 HEX NUT M4-.7\r\n"
    " T33901 Main Parts List"
)
T33901_P2 = (
    HEADER + '69 PT33901069 DRILL CHUCK KEY 5/16" SE 12T SD-11/16"\r\n'
    "102 PT33901102 STUD-DE M12-1.75 X 178, 15\r\n"
    " T33901 Main Parts List (Cont.)"
)
T33902_P1 = HEADER + "63 PT33902063 QUILL\r\n T33902 Main Parts List"
LABELS = HEADER + "201 PT33901201 GRIZZLY LOGO LABEL\r\n"


def source(uri: str = "machines/m/inputs/documents/manual.pdf", **kw) -> Source:
    fields = {
        "source_id": "src-manual",
        "kind": "file",
        "input_type": InputType.LAYOUT_DRAWING,
        "uri": uri,
        "title": Path(uri).name,
        "retrieved_at": datetime(2026, 10, 26, tzinfo=UTC),
    }
    return Source(**(fields | kw))


def run(pages: list[str], sources: list[Source] | None = None) -> PipelineResult:
    pipeline = PartsListPipeline(read_pages=lambda _path: pages, data_dir=Path("data"))
    result = pipeline.run("job-1", sources or [source()])
    return PipelineResult.model_validate(result.model_dump())  # the contract still applies


def facts(result: PipelineResult) -> dict[str, str]:
    return {f.key: f.value for f in result.facts}


# --- parts_list.py ---------------------------------------------------------------------------
def test_rows_side_by_side_on_one_line_are_split() -> None:
    rows = parse_rows("1 PT33901001 V-BELT A-565 55 PT33901055 DEPTH COLLAR")
    assert rows == [
        PartsRow("1", "PT33901001", "V-BELT A-565"),
        PartsRow("55", "PT33901055", "DEPTH COLLAR"),
    ]


def test_numbers_inside_a_description_do_not_start_a_row() -> None:
    rows = parse_rows(
        "61 PT33901061 SPACER 47 X 59 X 2.5MM RUBBER\r\n102 PT33901102 STUD-DE M12-1.75 X 178, 15"
    )
    assert [r.description for r in rows] == [
        "SPACER 47 X 59 X 2.5MM RUBBER",
        "STUD-DE M12-1.75 X 178, 15",
    ]


def test_sub_references_keep_their_dash() -> None:
    (row,) = parse_rows("70-1 PT33901070-1 HEX NUT M4-.7")
    assert (row.ref, row.part_number, row.text) == (
        "70-1",
        "PT33901070-1",
        "70-1 PT33901070-1 HEX NUT M4-.7",
    )
    assert fact_key(row.ref) == "part_70_1"


def test_a_titled_page_gives_its_model_title_and_rows() -> None:
    page = read_parts_list_page(T33901_P2)
    assert page is not None
    assert (page.model, page.title) == ("T33901", "T33901 Main Parts List (Cont.)")
    assert [r.ref for r in page.rows] == ["69", "102"]


def test_pages_without_a_parts_table_or_title_are_not_parts_lists() -> None:
    assert read_parts_list_page(COVER) is None
    assert read_parts_list_page(LABELS) is None
    assert has_untitled_parts_table(LABELS)
    assert not has_untitled_parts_table(COVER)
    assert not has_untitled_parts_table(T33901_P1)


def test_the_manufacturer_is_the_copyright_holder() -> None:
    name, line = find_manufacturer(COVER)
    assert name == "GRIZZLY INDUSTRIAL, INC."
    assert line.startswith("COPYRIGHT") and "REVISED DECEMBER, 2023" in line
    assert find_manufacturer(T33901_P1) is None


# --- the pipeline ----------------------------------------------------------------------------
def test_one_cited_fact_per_row_and_the_identity() -> None:
    result = run([COVER, T33901_P1, T33901_P2])
    assert result.pipeline == PipelineId.C and result.job_id == "job-1"
    assert result.result_id == "res-job-1-c" and result.produced_by == "pipeline-c 0.1.0"
    assert result.input_types == [InputType.LAYOUT_DRAWING]
    assert facts(result) == {
        "part_1": "PT33901001 V-BELT A-565",
        "part_55": "PT33901055 DEPTH COLLAR",
        "part_61": "PT33901061 SPACER 47 X 59 X 2.5MM RUBBER",
        "part_63": "PT33901063 QUILL",
        "part_70_1": "PT33901070-1 HEX NUT M4-.7",
        "part_69": 'PT33901069 DRILL CHUCK KEY 5/16" SE 12T SD-11/16"',
        "part_102": "PT33901102 STUD-DE M12-1.75 X 178, 15",
    }
    quill = next(f for f in result.facts if f.key == "part_63")
    (cite,) = quill.citations
    assert (cite.source_id, cite.locator, cite.quote) == (
        "src-manual",
        "PDF p. 2, T33901 Main Parts List",
        "63 PT33901063 QUILL",
    )
    identity = result.identity
    assert (identity.manufacturer, identity.model, identity.confidence) == (
        "Grizzly Industrial, Inc.",
        "T33901",
        0.9,
    )
    assert [c.locator for c in identity.citations] == ["PDF p. 2", "PDF p. 1"]
    assert result.parts == [] and result.joints == []  # geometry is Pipeline B's (decision 0021)
    assert result.needs_human_review


def test_several_models_give_the_first_and_a_warning() -> None:
    result = run([COVER, T33901_P1, T33902_P1])
    assert result.identity.model == "T33901" and result.identity.confidence == 0.7
    assert facts(result)["part_63"] == "PT33901063 QUILL"
    (warning,) = [i for i in result.issues if i.severity == "warning"]
    assert "T33902 (PDF p. 3)" in warning.message


def test_an_untitled_parts_table_is_noted_not_read() -> None:
    result = run([T33901_P1, LABELS])
    assert "part_201" not in facts(result)
    assert any("PDF p. 2" in i.message and "not read" in i.message for i in result.issues)


def test_no_manufacturer_keeps_the_model_and_warns() -> None:
    result = run([T33901_P1])
    assert result.identity.manufacturer is None and result.identity.confidence == 0.7
    assert any("No manufacturer" in i.message for i in result.issues)


def test_a_repeated_reference_keeps_the_first_and_warns() -> None:
    again = HEADER + "63 PT33901999 SOMETHING ELSE\r\n T33901 Main Parts List (Cont.)"
    result = run([T33901_P1, again])
    assert facts(result)["part_63"] == "PT33901063 QUILL"
    assert any(i.ref == "part_63" and i.severity == "warning" for i in result.issues)


def test_nothing_found_gives_no_identity_and_a_warning() -> None:
    result = run([COVER])
    assert result.identity is None and result.facts == []
    assert any(i.message == "No titled parts list was found." for i in result.issues)


def test_urls_and_non_pdf_files_are_not_read() -> None:
    sources = [
        source("machines/m/inputs/drawings/layout.png", source_id="src-png"),
        source("https://example.com/m.pdf", source_id="src-url", kind="url"),
    ]
    read = []
    pipeline = PartsListPipeline(read_pages=lambda p: read.append(p) or [], data_dir=Path("data"))
    result = pipeline.run("job-1", sources)
    assert read == []
    assert {i.ref for i in result.issues if "was not read" in i.message} == {"src-png", "src-url"}


def test_an_unreadable_pdf_is_an_issue_and_the_others_are_still_read() -> None:
    def read_pages(path: Path) -> list[str]:
        if path.name == "missing.pdf":
            raise FileNotFoundError(f"no such file: {path}")
        return [COVER, T33901_P1]

    sources = [
        source("machines/m/inputs/documents/missing.pdf", source_id="src-missing"),
        source(),
    ]
    result = PartsListPipeline(read_pages=read_pages, data_dir=Path("data")).run("job-1", sources)
    (issue,) = [i for i in result.issues if i.ref == "src-missing"]
    assert issue.severity == "warning" and "FileNotFoundError" in issue.message
    assert facts(result)["part_63"] == "PT33901063 QUILL"


def test_a_missing_file_with_the_real_reader_is_an_issue(tmp_path: Path) -> None:
    pytest.importorskip("pypdfium2")
    pipeline = PartsListPipeline(data_dir=tmp_path)
    result = pipeline.run("job-1", [source("nowhere/missing.pdf")])
    assert result.identity is None
    assert any(i.ref == "src-manual" and "was not read" in i.message for i in result.issues)


def test_a_broken_pdf_with_the_real_reader_is_an_issue(tmp_path: Path) -> None:
    pytest.importorskip("pypdfium2")
    (tmp_path / "broken.pdf").write_bytes(b"not a pdf")
    result = PartsListPipeline(data_dir=tmp_path).run("job-1", [source("broken.pdf")])
    assert any(i.ref == "src-manual" and "PdfiumError" in i.message for i in result.issues)


def test_the_pdf_reader_reads_each_page(tmp_path: Path) -> None:
    pdfium = pytest.importorskip("pypdfium2")
    pdf = pdfium.PdfDocument.new()
    pdf.new_page(612, 792)
    pdf.new_page(612, 792)
    path = tmp_path / "blank.pdf"
    pdf.save(path)
    pdf.close()
    assert read_pdf_pages(path) == ["", ""]


def test_pipeline_c_is_in() -> None:
    assert isinstance(c.create_pipeline(), PartsListPipeline)
    assert not c.create_pipeline().stub
    assert PipelineId.C in default_pipelines()
