"""Pipeline D's catalog facts fill the drill-press template (decision 0044).

The fixture holds 25 facts of the T33901 data sheet's Pipeline D result (t33901_ds.pdf,
pp. 1-2), including look-alikes that must not be read: the shipping size, two weights and the
"Table Swing"."""

import json
from pathlib import Path

import pytest

from moonwalkers.contracts.pipeline_result import PipelineResult
from moonwalkers.pipelines.d.cad.mapping import MappingError, fill
from moonwalkers.pipelines.d.cad.printed_values import INCH_M
from moonwalkers.pipelines.d.cad.templates import DRILL_PRESS
from moonwalkers.usd import primitive_drill_press as phase1

FIXTURE = Path(__file__).parent / "fixtures" / "pipeline_d_t33901_dimensions.json"


def result(edit=None) -> PipelineResult:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    if edit is not None:
        edit(data)
    return PipelineResult.model_validate(data)


def labelled(data: dict, label: str) -> list[dict]:
    return [f for f in data["facts"] if f["citations"][0]["quote"].startswith(label + " ... ")]


def test_cited_values_in_metres_with_their_pages() -> None:
    filled = fill(result(), DRILL_PRESS)
    p = filled.parameters
    assert p["base_length"].value == pytest.approx(18 * INCH_M)
    assert p["column_diameter"].value == pytest.approx(3.125 * INCH_M)
    assert p["floor_to_table_low"].value == pytest.approx(9.625 * INCH_M)  # the range's low end
    assert p["overall_height"].value == pytest.approx(39 * INCH_M)  # not the shipping box's
    assert p["overall_depth"].value == pytest.approx(25.5 * INCH_M)
    assert p["swing"].value == pytest.approx(14 * INCH_M)  # not "Table Swing ... 360 deg."
    assert p["t_slot_count"].value == 4
    column = p["column_diameter"]
    assert column.kind == "cited"
    assert column.printed == ["Column Diameter ... 3-1/8 in."]
    assert [(c.source_id, c.locator) for c in column.citations] == [("src-t33901-ds", "PDF p. 2")]


def test_a_value_printed_twice_is_cited_twice() -> None:
    base = fill(result(), DRILL_PRESS).parameters["base_width"]
    assert sorted(c.locator for c in base.citations) == ["PDF p. 1", "PDF p. 2"]
    assert len(base.printed) == 2


def test_derived_values_equal_the_phase_1_model() -> None:
    p = fill(result(), DRILL_PRESS).parameters
    assert p["column_x"].value == pytest.approx(phase1.COLUMN_X)
    assert p["base_top"].value == pytest.approx(phase1.BASE_TOP)
    assert p["spindle_nose_z"].value == pytest.approx(phase1.SPINDLE_NOSE)
    for name in ("column_x", "base_top", "spindle_nose_z"):
        assert p[name].kind == "derived"
        assert "[INFERENCE]" in (p[name].reason or "")


def test_stand_ins_are_labelled_and_every_part_number_is_a_parameter() -> None:
    filled = fill(result(), DRILL_PRESS)
    stand_ins = filled.of_kind("stand_in")
    assert len(stand_ins) == len(DRILL_PRESS.stand_ins)
    assert all(s.reason for s in stand_ins)
    head = filled.parameters["head_back_margin"]
    assert head.value == pytest.approx(phase1.COLUMN_X - phase1.HEAD_BACK)  # Phase 1's 0.10 m
    assert "Phase 1" in (head.reason or "")
    assert filled.checks == [
        "agrees: the swing is twice the throat (spindle to column): 0.3556 vs 0.3556"
    ]


def test_parameters_json_is_plain_json() -> None:
    data = fill(result(), DRILL_PRESS).to_json()
    text = json.dumps(data, allow_nan=False)
    assert '"kind": "stand_in"' in text
    assert data["part_ids"] == list(DRILL_PRESS.part_ids)


def test_a_missing_optional_value_falls_back_to_a_labelled_stand_in() -> None:
    def drop_slots(data: dict) -> None:
        for fact in labelled(data, "Number of T-Slots") + labelled(data, "T-Slot Size"):
            data["facts"].remove(fact)

    filled = fill(result(drop_slots), DRILL_PRESS)
    slots = filled.parameters["t_slot_count"]
    assert (slots.kind, slots.value) == ("stand_in", 0)
    assert "without slots" in (slots.reason or "")


def test_a_missing_check_value_is_left_out_and_its_check_skipped() -> None:
    def drop_swing(data: dict) -> None:
        for fact in labelled(data, "Swing"):
            data["facts"].remove(fact)

    filled = fill(result(drop_swing), DRILL_PRESS)
    assert "swing" not in filled.parameters
    assert any(line.startswith("swing: not printed") for line in filled.left_out)
    assert filled.checks[0].startswith("not checked")


def test_a_missing_required_value_stops_the_mapping() -> None:
    def drop_column(data: dict) -> None:
        for fact in labelled(data, "Column Diameter"):
            data["facts"].remove(fact)

    with pytest.raises(MappingError, match="column_diameter: no catalog fact"):
        fill(result(drop_column), DRILL_PRESS)


def test_values_that_disagree_stop_the_mapping_and_name_both() -> None:
    def misprint(data: dict) -> None:
        labelled(data, "Base Length")[0]["value"] = "19 in."

    with pytest.raises(MappingError) as caught:
        fill(result(misprint), DRILL_PRESS)
    message = str(caught.value)
    assert "base_length: the catalog disagrees with itself" in message
    assert "Footprint (Length x Width) ... 18 x 10-1/2 in." in message
    assert "PDF p. 2" in message


def test_unreadable_and_wrong_unit_values_are_named_not_guessed() -> None:
    def garble(data: dict) -> None:
        labelled(data, "Quill Diameter")[0]["value"] = "about two inches"
        labelled(data, "Table Thickness")[0]["value"] = "4"

    with pytest.raises(MappingError) as caught:
        fill(result(garble), DRILL_PRESS)
    lines = str(caught.value).splitlines()
    assert any(line.startswith("quill_diameter: cannot read") for line in lines)
    assert any(line.startswith("table_thickness:") and "in 1, not m" in line for line in lines)
