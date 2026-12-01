"""Pipeline C 0.8.0: the named dimensions on a machine layout drawing. The stand-ins are laid out
as pypdfium2 reads Haas's VF-3/SS layout drawing (2/23/2023): "40in" at (411.0, 287.0), "1016mm"
at (411.4, 297.1) and "X-AXIS TRAVEL" at (411.1, 307.2) on its p. 4; the HA5C's (2013) prints
'4.000±.001"' over "(101.60±0.03 mm)" (worklog 2026-11-30)."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from moonwalkers.contracts.pipeline_result import InputType, PipelineResult, Source
from moonwalkers.pipelines.c.demo import create_app
from moonwalkers.pipelines.c.dimensions import fact_key, is_layout_drawing, read_dimensions
from moonwalkers.pipelines.c.drawings import PageWords, Word

LAYOUT_TEXT = "VF-3/SS\r\nMachine Layout Drawing\r\nAxes Clearance Page 4 / 7"


def stack(x: float, y: float, *lines: str) -> list[Word]:
    """Lines stacked 10 pt apart, as the drawing prints a dimension."""
    return [Word(text, x, y + 10 * i, 6 * len(text), 6) for i, text in enumerate(lines)]


PAGE = PageWords(
    4,
    612,
    792,
    (
        *stack(411, 287, "40in", "1016mm", "X-AXIS TRAVEL"),
        *stack(123, 172, "20in", "508mm", "Y-AXIS TRAVEL"),
        *stack(264, 400, "4in", "101mm"),  # no name
        *stack(500, 600, "4'-3\"", "1278mm"),  # disagrees: 4'-3" is 1295 mm (TM-1 p. 3)
        *stack(75, 616, "29.1in", "740mm", "Spindle Nose to Table (~ max)"),
        *stack(300, 700, '3.0000±.0003"', "(76.200±0.008 mm)", "Side View"),  # a caption
    ),
)


# --- reading a page ----------------------------------------------------------------------------
def test_each_value_is_paired_with_its_millimetres_and_name() -> None:
    by_name = {d.name: d for d in read_dimensions(PAGE)}
    travel = by_name["X-AXIS TRAVEL"]
    assert (travel.inches, travel.mm, travel.metres, travel.agrees) == (
        "40in",
        "1016mm",
        1.016,
        True,
    )
    assert by_name["Spindle Nose to Table (~ max)"].metres == 0.74
    assert None in by_name  # the 4in, and the HA5C-style value whose only text is a caption
    assert len(read_dimensions(PAGE)) == 6


def test_millimetres_that_disagree_with_the_inches_are_found() -> None:
    (odd,) = [d for d in read_dimensions(PAGE) if not d.agrees]
    assert odd.inches == "4'-3\""


def test_a_value_and_its_millimetres_in_one_text_box() -> None:
    one = PageWords(1, 612, 792, (Word('7.93" (201.4 mm)', 100, 100, 60, 12),))
    (d,) = read_dimensions(one)
    assert (d.inches, d.mm, d.metres, d.agrees) == ('7.93"', "(201.4 mm)", 0.2014, True)


def test_two_values_in_one_stack_keep_their_own_names() -> None:
    page = PageWords(
        1, 612, 792, tuple(stack(100, 100, "110.8in", "2815mm", "50-SMTC", "94.1in", "2389mm"))
    )
    assert [(d.inches, d.name) for d in read_dimensions(page)] == [
        ("110.8in", "50-SMTC"),
        ("94.1in", None),
    ]


def test_layout_pages_and_keys() -> None:
    assert is_layout_drawing(LAYOUT_TEXT) and is_layout_drawing("HA5C Layout Drawing")
    assert not is_layout_drawing("T33901 Main Parts List")
    taken: set[str] = set()
    assert fact_key("X-AXIS TRAVEL", taken) == "dimension_x_axis_travel"
    assert fact_key("AIR", taken) == "dimension_air"
    assert fact_key("AIR", taken) == "dimension_air_2"


# --- the pipeline ------------------------------------------------------------------------------
def run() -> PipelineResult:
    from moonwalkers.pipelines.c.pipeline import PartsListPipeline

    source = Source(
        source_id="src-mld",
        kind="file",
        input_type=InputType.LAYOUT_DRAWING,
        uri="vf-3_mld.pdf",
        retrieved_at=datetime(2026, 11, 30, tzinfo=UTC),
    )
    pipeline = PartsListPipeline(
        read_pages=lambda _path: ["", "", "", LAYOUT_TEXT],
        data_dir=Path("data"),
        read_words=lambda _path: [PageWords(p, 612, 792, ()) for p in (1, 2, 3)] + [PAGE],
        read_lines=lambda _path, _page: [],
        read_dashed=lambda _path, _page: [],
    )
    result = pipeline.run("job-1", [source])
    return PipelineResult.model_validate(result.model_dump())  # the contract still applies


def test_each_named_dimension_is_a_fact_in_metres() -> None:
    result = run()
    travel = next(f for f in result.facts if f.key == "dimension_x_axis_travel")
    assert (travel.value, travel.unit, travel.original) == (1.016, "m", "40in / 1016mm")
    assert (
        travel.citations[0].locator == 'PDF p. 4, layout drawing, "X-AXIS TRAVEL" at (411, 297) pt'
    )
    assert travel.citations[0].quote == "40in 1016mm X-AXIS TRAVEL"
    assert {f.key for f in result.facts} == {
        "dimension_x_axis_travel",
        "dimension_y_axis_travel",
        "dimension_spindle_nose_to_table_max",
    }


def test_the_counts_and_a_disagreement_are_issues() -> None:
    messages = {i.message: i.severity for i in run().issues}
    (warning,) = [m for m, s in messages.items() if s == "warning" and "disagree" in m]
    assert "4'-3\" and 1278mm" in warning and "4'-3\" is 1295 mm" in warning
    assert any(
        "6 dimensions read, 3 with a name" in m and "The 2 without a name" in m for m in messages
    )


def test_the_demo_lists_the_dimensions() -> None:
    c = TestClient(
        create_app(
            read_pages=lambda _path: ["", "", "", LAYOUT_TEXT],
            read_words=lambda _path: [PageWords(p, 612, 792, ()) for p in (1, 2, 3)] + [PAGE],
            read_lines=lambda _path, _page: [],
            read_dashed=lambda _path, _page: [],
        )
    )
    page = c.post(
        "/run", files=[("files", ("mld.pdf", b"%PDF-1.4 stand-in", "application/pdf"))]
    ).text
    assert 'Dimensions <span class="count">3</span>' in page
    assert '<td>X-AXIS TRAVEL</td><td class="num">1.016 m</td><td>40in / 1016mm</td>' in page


@pytest.mark.parametrize("text", ["3ft", "4'-3\"", "R34.9in", "121.9in", '.750±.002"'])
def test_inch_forms_on_the_drawings(text: str) -> None:
    from moonwalkers.pipelines.c.dimensions import parse_inches

    assert parse_inches(text) is not None


# --- the machine a layout drawing is of (0.9.0) -------------------------------------------------
def test_the_model_from_a_title_or_from_every_page() -> None:
    from moonwalkers.pipelines.c.dimensions import find_model

    ha5c = [(1, "HA5C Haas Technical Publications\r\nHA5C Layout Drawing\r\n2 -10 NS-2A")]
    assert find_model(ha5c) == ("HA5C", 1, "HA5C Layout Drawing")
    vf3 = [(1, "VF-3/SS Machine Layout Drawing"), (2, "VF-3/SS"), (3, "VF-3/SS 1/2-13 UNC-2B")]
    assert find_model(vf3) == ("VF-3/SS", 1, "VF-3/SS")  # UNC-2B is printed once
    assert find_model([(1, "Machine Layout Drawing"), (2, "UNC-2B")]) is None  # on one page of two


def test_a_copyright_sign_names_the_maker() -> None:
    from moonwalkers.pipelines.c.parts_list import find_manufacturer

    assert find_manufacturer("\ufffd 2013 Haas Automation, Inc.") == (
        "Haas Automation, Inc.",
        "\ufffd 2013 Haas Automation, Inc.",
    )


def test_a_layout_drawing_alone_names_the_machine() -> None:
    result = run()  # LAYOUT_TEXT: "VF-3/SS" on its one layout page, no copyright
    assert result.identity is not None
    assert (result.identity.manufacturer, result.identity.model) == (None, "VF-3/SS")
    assert result.identity.confidence == 0.7
    assert result.identity.citations[0].locator == "PDF p. 4, layout drawing's title"
    assert any("names no manufacturer" in i.message for i in result.issues)
