"""Unit testing practice: PartsListPipeline.run() and PartsListPipeline._facts() (Pipeline C).

Test cases are grouped by input partition (valid manual, wrong file types, unreadable files,
no parts list, several models; and for _facts, normal rows, repeated refs, empty input and
the same row repeated many times). Page texts are short stand-ins for the T33901 manual pages.
"""

from datetime import UTC, datetime
from pathlib import Path

import pytest

from moonwalkers.contracts.pipeline_result import InputType, Source
from moonwalkers.pipelines.c.parts_list import PartsListPage, PartsRow
from moonwalkers.pipelines.c.pipeline import PartsListPipeline, _Found

HEADER = "REF PART # DESCRIPTION REF PART # DESCRIPTION\r\n"
COVER = "COPYRIGHT © SEPTEMBER, 2023 BY GRIZZLY INDUSTRIAL, INC., REVISED DECEMBER, 2023\r\n"
T33901_PAGE = (
    HEADER + "63 PT33901063 QUILL 55 PT33901055 DEPTH COLLAR\r\n T33901 Main Parts List"
)
T33902_PAGE = HEADER + "63 PT33902063 QUILL\r\n T33902 Main Parts List"
LABELS_PAGE = HEADER + "201 PT33901201 GRIZZLY LOGO LABEL\r\n"


def make_source(uri="manual.pdf", source_id="src-1", kind="file") -> Source:
    return Source(
        source_id=source_id,
        kind=kind,
        input_type=InputType.LAYOUT_DRAWING,
        uri=uri,
        title=Path(uri).name,
        retrieved_at=datetime(2026, 11, 11, tzinfo=UTC),
    )


def make_pipeline(pages):
    return PartsListPipeline(read_pages=lambda _path: pages, data_dir=Path("data"))


def warnings_of(result):
    return [i.message for i in result.issues if i.severity == "warning"]


# ===================================== run() =====================================

# Test case 1: a valid manual gives the machine identity and one fact per part
def test_run_valid_manual():
    result = make_pipeline([COVER, T33901_PAGE]).run("job-1", [make_source()])
    assert result.identity.model == "T33901"
    assert result.identity.manufacturer == "Grizzly Industrial, Inc."
    assert result.identity.confidence == 0.9
    assert {f.key: f.value for f in result.facts} == {
        "part_63": "PT33901063 QUILL",
        "part_55": "PT33901055 DEPTH COLLAR",
    }


# Test case 2: sources that are not PDF files are skipped with a warning
@pytest.mark.parametrize("uri, kind", [
    ("layout.png", "file"),
    ("schematic.docx", "file"),
    ("https://example.com/manual.pdf", "url"),
], ids=["png-image", "word-file", "web-link"])
def test_run_non_pdf_source(uri, kind):
    read = []
    pipeline = PartsListPipeline(read_pages=lambda p: read.append(p) or [], data_dir=Path("data"))
    result = pipeline.run("job-1", [make_source(uri, kind=kind)])
    assert read == []                      # the file is never opened
    assert result.identity is None
    assert any("Pipeline C reads PDF files only" in w for w in warnings_of(result))


# Test case 3: a PDF that cannot be read becomes a warning, and other sources still run
@pytest.mark.parametrize("error", [
    FileNotFoundError("no such file"),
    RuntimeError("broken PDF"),
    ImportError("pypdfium2 not installed"),
], ids=["missing-file", "broken-pdf", "reader-not-installed"])
def test_run_unreadable_pdf(error):
    def read_pages(path):
        if path.name == "bad.pdf":
            raise error
        return [COVER, T33901_PAGE]

    sources = [make_source("bad.pdf", "src-bad"), make_source("manual.pdf", "src-good")]
    result = PartsListPipeline(read_pages=read_pages, data_dir=Path("data")).run("job-1", sources)
    assert any(type(error).__name__ in w and "bad.pdf" in w for w in warnings_of(result))
    assert result.identity.model == "T33901"   # the good manual was still read


# Test case 4: a PDF with no titled parts list gives no identity and a warning
@pytest.mark.parametrize("pages", [
    [COVER],
    [LABELS_PAGE],
    [""],
    [],
], ids=["cover-only", "untitled-labels-table", "blank-page", "no-pages"])
def test_run_no_parts_list(pages):
    result = make_pipeline(pages).run("job-1", [make_source()])
    assert result.identity is None
    assert result.facts == []
    assert "No titled parts list was found." in warnings_of(result)


# Test case 5: parts lists for several models keep the first model and warn
def test_run_several_models():
    result = make_pipeline([COVER, T33901_PAGE, T33902_PAGE]).run("job-1", [make_source()])
    assert result.identity.model == "T33901"
    assert result.identity.confidence == 0.7    # lower confidence when it is unsure
    assert any("several models" in w and "T33902" in w for w in warnings_of(result))


# ==================================== _facts() ====================================

def found(rows, page=2, title="T33901 Main Parts List"):
    return _Found(make_source(), page, PartsListPage("T33901", title, rows))


# Test case 6: each row becomes one fact with a citation to its page
def test_facts_one_per_row():
    issues = []
    rows = [PartsRow("63", "PT33901063", "QUILL"), PartsRow("70-1", "PT33901070-1", "HEX NUT")]
    facts = PartsListPipeline()._facts([found(rows)], issues)
    assert [(f.key, f.value) for f in facts] == [
        ("part_63", "PT33901063 QUILL"),
        ("part_70_1", "PT33901070-1 HEX NUT"),
    ]
    assert facts[0].citations[0].locator == "PDF p. 2, T33901 Main Parts List"
    assert issues == []


# Test case 7: a reference that appears twice keeps the first and adds a warning
def test_facts_duplicate_reference():
    issues = []
    first = found([PartsRow("63", "PT33901063", "QUILL")], page=2)
    again = found([PartsRow("63", "PT33901999", "SOMETHING ELSE")], page=3)
    facts = PartsListPipeline()._facts([first, again], issues)
    assert [f.value for f in facts] == ["PT33901063 QUILL"]
    assert len(issues) == 1 and issues[0].severity == "warning" and issues[0].ref == "part_63"


# Test case 8: no pages, or pages with no rows, give no facts and no warnings
@pytest.mark.parametrize("pages", [[], "one-empty-page"], ids=["no-pages", "page-with-no-rows"])
def test_facts_empty_input(pages):
    issues = []
    pages = [found([])] if pages == "one-empty-page" else pages
    assert PartsListPipeline()._facts(pages, issues) == []
    assert issues == []


# Test case 9: the same row repeated many times gives one fact and a warning for each repeat
def test_facts_same_row_repeated_many_times():
    issues = []
    pages = [found([PartsRow("63", "PT33901063", "QUILL")], page=n) for n in range(1, 501)]
    facts = PartsListPipeline()._facts(pages, issues)
    assert len(facts) == 1
    assert len(issues) == 499
