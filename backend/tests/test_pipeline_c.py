"""Pipeline C 0.4.0: a machine's parts list, read from its manual. The page texts here are short
stand-ins laid out as pypdfium2 reads the T33901 manual's pages (PDF pp. 1, 49, 50, 52, 54); the
manual itself is never in the tests (CLAUDE.md, rule 5)."""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from moonwalkers.contracts.pipeline_result import InputType, PipelineId, PipelineResult, Source
from moonwalkers.pipelines import c, default_pipelines
from moonwalkers.pipelines.c.parts_list import (
    PartsRow,
    count_part_numbers,
    fact_key,
    find_manufacturer,
    has_untitled_parts_table,
    looks_like_a_picture,
    looks_like_other_parts_table,
    ocr_suspects,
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
BACK_COVER = " \r\n"  # the T33901 manual's p. 56: printed as a picture, no text layer
# A row whose reference was lost: its part number is printed, but the reader joins it to 63.
MISSED_ROW = HEADER + "63 PT33901063 QUILL PT33901064 SPRING\r\n T33901 Main Parts List (Cont.)"
# Another maker's layout, as many manuals print it (a made-up page, not from a real manual).
OTHER_LAYOUT = (
    "EXPLODED VIEW PARTS\r\nITEM PART NO. DESCRIPTION QTY\r\n"
    "1 HA-1023 SPINDLE 1\r\n2 HA-1024 BEARING 2\r\n3 HA-1025 COLLET 1\r\n"
    "4 HA-1026 KEY 1\r\n5 HA-1027 COVER 1\r\n"
)
# The T33901 manual's p. 18 and p. 43: one table word per line, so not a parts table.
INVENTORY = (
    "-16- Model T33901/T33902 (Mfd. Since 07/23)\r\nBox 1 (Figure 9) Qty\r\n"
    "B. Column Assembly (T33902).... 1\r\nC. Column Assembly (T33901).... 1\r\n"
    "Items Needed Qty\r\nReplacement Laser Module (#PT33901097)..... 1\r\nDKLD AN-18 LED-5V700\r\n"
)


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


def test_a_page_with_almost_no_text_looks_like_a_picture() -> None:
    assert looks_like_a_picture(BACK_COVER)
    assert looks_like_a_picture("x" * 39) and not looks_like_a_picture("x" * 40)
    assert looks_like_a_picture(" x " * 39)  # spaces and line breaks are not text
    assert not looks_like_a_picture(COVER)


def test_part_numbers_are_counted_apart_from_the_rows() -> None:
    assert count_part_numbers("1 PT33901001 V-BELT A-565 70-1 PT33901070-1 HEX NUT M4-.7") == 2
    page = read_parts_list_page(T33901_P1)
    assert page.printed_part_numbers == len(page.rows) == 5
    missed = read_parts_list_page(MISSED_ROW)
    assert (missed.printed_part_numbers, len(missed.rows)) == (2, 1)


def test_a_parts_table_in_another_layout_is_recognised() -> None:
    assert looks_like_other_parts_table(OTHER_LAYOUT)
    assert not looks_like_other_parts_table(INVENTORY)
    assert not looks_like_other_parts_table(T33901_P1)  # the layout this reader knows
    assert not looks_like_other_parts_table(LABELS)
    too_few_codes = "ITEM PART NO. DESCRIPTION QTY\r\n1 HA-1023 SPINDLE 1\r\n2 HA-1024 KEY 1\r\n"
    assert not looks_like_other_parts_table(too_few_codes)


# --- the pipeline ----------------------------------------------------------------------------
def test_one_cited_fact_per_row_and_the_identity() -> None:
    result = run([COVER, T33901_P1, T33901_P2])
    assert result.pipeline == PipelineId.C and result.job_id == "job-1"
    assert result.result_id == "res-job-1-c" and result.produced_by == "pipeline-c 0.4.0"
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


def test_pages_with_almost_no_text_are_one_warning_naming_them() -> None:
    result = run([BACK_COVER, COVER, T33901_P1, ""])
    (issue,) = [i for i in result.issues if "OCR" in i.message]
    assert issue.severity == "warning" and issue.ref == "src-manual"
    assert "PDF pp. 1, 4" in issue.message and "scans or pictures" in issue.message
    assert facts(result)["part_63"] == "PT33901063 QUILL"  # the other pages are still read


def test_one_page_with_almost_no_text_is_named_alone() -> None:
    (issue,) = [i for i in run([T33901_P1, BACK_COVER]).issues if "OCR" in i.message]
    assert "PDF p. 2:" in issue.message and "It may be a scan or a picture" in issue.message


def test_a_row_count_that_differs_from_the_part_numbers_warns() -> None:
    result = run([T33901_P1, MISSED_ROW])
    (issue,) = [i for i in result.issues if "rows were read" in i.message]
    assert issue.severity == "warning"
    assert "PDF p. 2 (T33901 Main Parts List (Cont.))" in issue.message
    assert "2 part numbers are printed but 1 rows were read" in issue.message


def test_matching_counts_raise_no_warning() -> None:
    result = run([COVER, T33901_P1, T33901_P2])
    assert not [i for i in result.issues if "rows were read" in i.message or "OCR" in i.message]


def test_a_parts_table_in_another_layout_is_noted_not_read() -> None:
    result = run([T33901_P1, OTHER_LAYOUT, INVENTORY])
    (issue,) = [i for i in result.issues if "another layout" in i.message]
    assert issue.severity == "info" and "PDF p. 2:" in issue.message
    assert not any(f.startswith("part_") and "HA-" in v for f, v in facts(result).items())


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


# --- read modes and OCR (0.2.0) ---------------------------------------------------------------
class FakeOcr:
    """An OCR engine stand-in: gives ``texts[page]`` and records the pages it was asked for."""

    def __init__(self, texts: dict[int, str] | None = None, error: Exception | None = None):
        self.texts = texts or {}
        self.error = error
        self.pages: list[int] = []

    def __call__(self, _path: Path, page: int) -> str:
        self.pages.append(page)
        if self.error is not None:
            raise self.error
        return self.texts.get(page, "")


def run_with(pages: list[str], **settings) -> PipelineResult:
    pipeline = PartsListPipeline(read_pages=lambda _path: pages, data_dir=Path("data"), **settings)
    result = pipeline.run("job-1", [source()])
    return PipelineResult.model_validate(result.model_dump())


def messages(result: PipelineResult, *, severity: str | None = None) -> list[str]:
    return [i.message for i in result.issues if severity in (None, i.severity)]


def test_an_unknown_mode_is_refused() -> None:
    with pytest.raises(ValueError, match="auto, text, ocr"):
        PartsListPipeline(mode="fast")


def test_auto_reads_only_pictures_by_ocr_and_marks_their_facts() -> None:
    ocr = FakeOcr({2: T33901_P2})
    result = run_with([T33901_P1, BACK_COVER, COVER], ocr=ocr)
    assert ocr.pages == [2]  # the pages with a text layer are not sent to OCR
    by_fact = {f.key: f for f in result.facts}
    chuck_key = by_fact["part_69"]
    assert chuck_key.confidence == 0.6
    assert chuck_key.citations[0].locator == "PDF p. 2 (OCR), T33901 Main Parts List (Cont.)"
    assert by_fact["part_63"].confidence == 0.9
    assert "(OCR)" not in by_fact["part_63"].citations[0].locator
    assert any("PDF p. 2: read by OCR" in m for m in messages(result, severity="info"))
    assert not any("almost no text" in m for m in messages(result))


def test_auto_without_an_engine_says_so_and_reads_the_rest() -> None:
    result = run_with([T33901_P1, BACK_COVER])
    (warning,) = [m for m in messages(result) if "almost no text" in m]
    assert "PDF p. 2" in warning and "no OCR engine is installed" in warning
    assert facts(result)["part_63"] == "PT33901063 QUILL"


def test_text_mode_never_uses_ocr() -> None:
    ocr = FakeOcr({2: T33901_P2})
    result = run_with([T33901_P1, BACK_COVER], mode="text", ocr=ocr)
    assert ocr.pages == []
    assert any("mode 'text' does not use OCR" in m for m in messages(result))
    assert "part_69" not in facts(result)


def test_ocr_mode_reads_every_page_by_ocr() -> None:
    ocr = FakeOcr({1: COVER, 2: T33901_P1})
    result = run_with(["layer text that is ignored in this mode", T33901_P1], mode="ocr", ocr=ocr)
    assert ocr.pages == [1, 2]
    assert {f.confidence for f in result.facts} == {0.6}
    assert all("(OCR)" in f.citations[0].locator for f in result.facts)
    identity = result.identity
    assert identity.confidence == 0.7  # the model was read by OCR too
    assert [c.locator for c in identity.citations] == ["PDF p. 2 (OCR)", "PDF p. 1 (OCR)"]


def test_ocr_mode_without_an_engine_falls_back_to_the_text_layer() -> None:
    result = run_with([COVER, T33901_P1], mode="ocr")
    assert any("OCR was asked for every page, but no OCR engine" in m for m in messages(result))
    assert {f.confidence for f in result.facts} == {0.9}


def test_an_engine_that_is_not_installed_is_tried_once_and_reported() -> None:
    ocr = FakeOcr(error=ImportError("No module named 'easyocr'"))
    result = run_with([BACK_COVER, T33901_P1, BACK_COVER], ocr=ocr)
    assert ocr.pages == [1]
    (warning,) = [m for m in messages(result) if "almost no text" in m]
    assert "PDF pp. 1, 3" in warning
    assert "the OCR engine is not installed (No module named 'easyocr')" in warning
    assert facts(result)["part_63"] == "PT33901063 QUILL"


def test_a_page_ocr_cannot_read_is_a_warning_and_the_rest_still_run() -> None:
    ocr = FakeOcr(error=RuntimeError("image too small"))
    result = run_with([BACK_COVER, T33901_P1], ocr=ocr)
    failed = "PDF p. 1: OCR failed (RuntimeError: image too small)"
    assert any(failed in m for m in messages(result))
    assert facts(result)["part_63"] == "PT33901063 QUILL"


def test_a_picture_ocr_finds_no_words_in_is_named() -> None:
    result = run_with([T33901_P1, BACK_COVER], ocr=FakeOcr({2: "  "}))
    (warning,) = [m for m in messages(result) if "almost no text" in m]
    assert "OCR found almost no text either" in warning


def test_the_requested_model_is_used() -> None:
    for requested in ("T33902", " t33902 "):
        result = run_with([COVER, T33901_P1, T33902_P1], model=requested)
        assert result.identity.model == "T33902" and result.identity.confidence == 0.9
        assert facts(result) == {"part_63": "PT33902063 QUILL"}
        assert not messages(result, severity="warning")
        assert any(
            "Used the requested model, T33902" in m and "T33901 (PDF p. 2)" in m
            for m in messages(result, severity="info")
        )


def test_a_requested_model_that_is_not_there_gives_no_parts() -> None:
    result = run_with([COVER, T33901_P1, T33902_P1], model="T33903")
    assert result.identity is None and result.facts == []
    (warning,) = [m for m in messages(result, severity="warning") if "T33903" in m]
    assert "T33901 (PDF p. 2), T33902 (PDF p. 3)" in warning


def test_no_model_set_keeps_the_first_with_a_warning() -> None:
    result = run_with([COVER, T33901_P1, T33902_P1], model="  ")
    assert result.identity.model == "T33901" and result.identity.confidence == 0.7
    assert any("or set the model" in m for m in messages(result, severity="warning"))


def test_a_titled_page_with_no_rows_does_not_crash() -> None:
    assert parse_rows("") == [] and parse_rows("NO ROWS HERE") == []
    empty = HEADER + "\r\n T33901 Main Parts List (Cont.)"
    page = read_parts_list_page(empty)
    assert page is not None and page.rows == [] and page.printed_part_numbers == 0
    result = run([T33901_P1, empty])
    assert any("PDF p. 2" in m and "no rows were read" in m for m in messages(result))
    assert facts(result)["part_63"] == "PT33901063 QUILL"


# How EasyOCR reads the T33901 manual's PDF p. 49 (2026-11-17, worklog of that date): the title
# first, the footer last, and ref 1's number dropped.
OCR_P49 = (
    "T33901 Main Parts List\r\n"
    "REF PART # DESCRIPTION REF PART # DESCRIPTION\r\n"
    "PT33901001 V-BELT A-565 55 PT33901055 DEPTH COLLAR\r\n"
    "2 PT33901002 MOTOR PULLEY 56 PT33901056 HEX NUT M12-1.75\r\n"
    "54 PT33901054 DEPTH STOP BRACKET 91 PT33901091 FLAT WASHER SMM\r\n"
    "Model T33901/T33902 (Mfd. Since 07/23) BUY PARTS ONLINE AT GRIZZLY.COMI -47-\r\n"
    "Scan QR code to visit our Parts Store."
)


def test_a_title_above_the_table_as_ocr_reads_it() -> None:
    page = read_parts_list_page(OCR_P49)
    assert page is not None and page.title == "T33901 Main Parts List"
    assert [r.ref for r in page.rows] == ["55", "2", "56", "54", "91"]
    assert page.rows[-1].description == "FLAT WASHER SMM"  # the footer is not glued on
    assert (page.printed_part_numbers, len(page.rows)) == (6, 5)  # ref 1 lost its number


def test_ocr_rows_with_a_lost_reference_are_counted_and_warned() -> None:
    result = run_with([" ", COVER], mode="auto", ocr=FakeOcr({1: OCR_P49}))
    assert facts(result)["part_91"] == "PT33901091 FLAT WASHER SMM"
    assert any(
        "PDF p. 1 (OCR) (T33901 Main Parts List): 6 part numbers are printed but 5 rows" in m
        for m in messages(result, severity="warning")
    )


def test_ocrs_misread_cont_title_is_still_a_title() -> None:
    page = read_parts_list_page(
        HEADER + "92 PT33901092 PHLP HD SCR\r\n T33901 Main Parts List (Cont:)"
    )
    assert page is not None and page.model == "T33901"
    assert page.title == "T33901 Main Parts List (Cont:)"  # as printed (read), for the citation


def test_a_letter_mixed_into_a_number_is_an_ocr_suspect() -> None:
    # OCR's misreads on the T33901 manual's pp. 49-50 (2026-11-17)
    assert ocr_suspects("HEX BOLT M1o-1.5 X 25") == ["M1o-1.5"]
    assert ocr_suspects("FOLDING HANDLE M1O-1.5 X 28, 70L") == ["M1O-1.5"]
    assert ocr_suspects("LASER MODULE DKLD LDBXQO3B") == ["LDBXQO3B"]
    assert ocr_suspects("KNOB BOLT M5-.8 X 8, D2O, ROUND KD") == ["D2O,"]
    # the same rows as printed, and other real descriptions: nothing
    for printed in (
        "HEX BOLT M10-1.5 X 25",
        "LASER MODULE DKLD LDBXQ03B",
        "BALL BEARING 6202-2RS",
        'DRILL CHUCK KEY 5/16" SE 12T SD-11/16"',
        "FLAT WASHER 5MM",
        "V-BELT A-565",
    ):
        assert ocr_suspects(printed) == []


def test_an_ocr_row_with_a_suspect_number_gets_a_lower_confidence() -> None:
    page = (
        HEADER
        + "115 PT33901115 HEX BOLT M1o-1.5 X 25 63 PT33901063 QUILL\r\n T33901 Main Parts List"
    )
    result = run_with([" ", COVER], ocr=FakeOcr({1: page}))
    by_key = {f.key: f for f in result.facts}
    assert by_key["part_115"].confidence == 0.4 and by_key["part_63"].confidence == 0.6
    (warning,) = [i for i in result.issues if i.ref == "part_115"]
    assert (
        warning.severity == "warning"
        and "'M1o-1.5' mixes a letter into a number" in warning.message
    )


def test_the_text_layer_is_never_marked_suspect() -> None:
    page = HEADER + "115 PT33901115 HEX BOLT M1o-1.5 X 25\r\n T33901 Main Parts List"
    result = run_with([page, COVER], mode="text")
    assert result.facts[0].confidence == 0.9
    assert not [i for i in result.issues if i.ref == "part_115"]
