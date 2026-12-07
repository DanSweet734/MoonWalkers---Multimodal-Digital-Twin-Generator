"""CadQuery templates: which catalog values fill a parametric model, and what stands in for others.

A template here is data, read by ``mapping.py`` in the backend. Its CadQuery code, which draws the
parts from the named numbers, is in ``cad_models.py`` and runs in the CadQuery environment
(decision 0044). Every number the CadQuery code uses is one of the template's parameters, and each
parameter is one of three kinds:

* **cited:** read from a Pipeline D fact whose quoted label matches one of ``labels``;
* **derived:** a formula of cited parameters, with the reasoning labelled [INFERENCE];
* **stand-in:** a made-up size, labelled, for what the catalog does not print.

Twin frame (decision 0012, as in ``usd/primitive_drill_press.py``): metres, +Z up, the front (where
the operator stands) towards +X, the operator's right towards +Y, the origin on the floor under the
spindle.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Literal


@dataclass(frozen=True)
class Label:
    """Where a value is printed: the label before " ... " in a fact's quote (full, any case)."""

    pattern: str
    item: int = 0  # which item of an "a x b x c" list
    end: Literal["low", "high"] | None = None  # which end of a range


@dataclass(frozen=True)
class Cited:
    """A parameter read from the catalog. Several labels must agree (within 0.5%)."""

    name: str
    unit: str  # SI: "m", "rad", or "1" for a count
    meaning: str
    labels: tuple[Label, ...]
    required: bool = True  # if missing and no fallback: required stops the run, else it is left out
    fallback: float | None = None  # a stand-in used when nothing is printed
    fallback_reason: str = ""


@dataclass(frozen=True)
class Derived:
    """A parameter computed from others; the reasoning is an [INFERENCE]."""

    name: str
    unit: str
    meaning: str
    formula: str
    inputs: tuple[str, ...]
    compute: Callable[[Mapping[str, float]], float]
    reason: str


@dataclass(frozen=True)
class StandIn:
    """A made-up value for what the catalog does not print."""

    name: str
    value: float
    unit: str
    meaning: str
    reason: str = ""  # where the number comes from, when not the template's stand_in_reason


@dataclass(frozen=True)
class Check:
    """Two numbers that the sources say should agree (within 0.5%)."""

    description: str
    inputs: tuple[str, ...]
    compute: Callable[[Mapping[str, float]], tuple[float, float]]


@dataclass(frozen=True)
class Template:
    name: str
    title: str
    part_ids: tuple[str, ...]
    cited: tuple[Cited, ...]
    derived: tuple[Derived, ...]
    stand_ins: tuple[StandIn, ...]
    stand_in_reason: str
    checks: tuple[Check, ...] = ()
    overall: tuple[str, str, str] | None = None  # cited extents along x, y, z, for a size check
    notes: tuple[str, ...] = field(default_factory=tuple)


# ------------------------------------------------------------------------------- drill press
_DRILL_PRESS_CITED = (
    Cited(
        "base_length",
        "m",
        "the base, front to back",
        (Label(r"base length"), Label(r"footprint \(length x width\)", item=0)),
    ),
    Cited(
        "base_width",
        "m",
        "the base, side to side",
        (Label(r"base width"), Label(r"footprint \(length x width\)", item=1)),
    ),
    Cited("column_diameter", "m", "the column", (Label(r"column diameter"),)),
    Cited(
        "spindle_to_column",
        "m",
        "the spindle's axis to the column (the throat)",
        (Label(r"max\.? distance from spindle to column"),),
    ),
    Cited(
        "spindle_to_base",
        "m",
        "the spindle's end to the base",
        (Label(r"distance from spindle to base"),),
    ),
    Cited(
        "spindle_to_table_max",
        "m",
        "the spindle's end to the table at its lowest",
        (Label(r"max\.? distance from spindle to table"),),
    ),
    Cited(
        "floor_to_table_low",
        "m",
        "the floor to the table's top, at its lowest",
        (Label(r"floor-to-table height", end="low"),),
    ),
    Cited("quill_diameter", "m", "the quill", (Label(r"quill diameter"),)),
    Cited("table_length", "m", "the table, front to back", (Label(r"table length"),)),
    Cited("table_width", "m", "the table, side to side", (Label(r"table width"),)),
    Cited("table_thickness", "m", "the table's plate", (Label(r"table thickness"),)),
    Cited(
        "t_slot_count",
        "1",
        "slots in the table",
        (Label(r"number of t-slots"),),
        fallback=0,
        fallback_reason="not printed: the table is drawn without slots",
    ),
    Cited(
        "t_slot_width",
        "m",
        "a slot's width",
        (Label(r"t-slot size"),),
        fallback=0,
        fallback_reason="not printed: the table is drawn without slots",
    ),
    Cited(
        "overall_height",
        "m",
        "the machine's height; the head's top is drawn there",
        (Label(r"width.*x depth.*x height.*", item=2),),
    ),
    Cited(
        "overall_width",
        "m",
        "the machine, side to side (size check only)",
        (Label(r"width.*x depth.*x height.*", item=0),),
        required=False,
    ),
    Cited(
        "overall_depth",
        "m",
        "the machine, front to back (size check only)",
        (Label(r"width.*x depth.*x height.*", item=1),),
        required=False,
    ),
    Cited("swing", "m", "twice the throat (check only)", (Label(r"swing"),), required=False),
)

_DRILL_PRESS_DERIVED = (
    Derived(
        "column_x",
        "m",
        "the column's axis, along x",
        "-(spindle_to_column + column_diameter / 2)",
        ("spindle_to_column", "column_diameter"),
        lambda p: -(p["spindle_to_column"] + p["column_diameter"] / 2),
        "[INFERENCE] 'Max. Distance From Spindle to Column' is taken to the column's surface, "
        "since the swing is twice it (primitive_drill_press.py, Phase 1).",
    ),
    Derived(
        "base_top",
        "m",
        "the base's top (its thickness)",
        "floor_to_table_low - (spindle_to_base - spindle_to_table_max)",
        ("floor_to_table_low", "spindle_to_base", "spindle_to_table_max"),
        lambda p: p["floor_to_table_low"] - (p["spindle_to_base"] - p["spindle_to_table_max"]),
        "[INFERENCE] the lowest table is spindle_to_base - spindle_to_table_max above the base, "
        "and floor_to_table_low above the floor (primitive_drill_press.py, Phase 1).",
    ),
    Derived(
        "spindle_nose_z",
        "m",
        "the spindle's end, quill all the way up",
        "base_top + spindle_to_base",
        ("base_top", "spindle_to_base"),
        lambda p: p["base_top"] + p["spindle_to_base"],
        "[INFERENCE] 'Distance From Spindle to Base' is from the spindle's end to the base's top.",
    ),
)

# The Phase 1 box-and-cylinder drill press's made-up sizes (usd/primitive_drill_press.py,
# "made-up sizes"), so that both models agree where neither source prints a size.
_DRILL_PRESS_STAND_INS = (
    StandIn("head_gap", 0.035, "m", "the head's bottom above the spindle's end"),
    StandIn("head_front", 0.10, "m", "the head's front, along x"),
    StandIn("head_back_margin", 0.10, "m", "the head's back, behind the column's axis"),
    StandIn("head_half_width", 0.11, "m", "half the head's width"),
    StandIn("column_above_head", 0.22, "m", "the column's top above the head's bottom"),
    StandIn("column_foot_radius", 0.06, "m", "the column's foot on the base"),
    StandIn("column_foot_height", 0.02, "m", "the column's foot on the base"),
    StandIn("base_back_margin", 0.08, "m", "the base's back edge, behind the column's axis"),
    StandIn("quill_length", 0.20, "m", "the quill"),
    StandIn("chuck_radius", 0.022, "m", "the chuck"),
    StandIn("chuck_length", 0.09, "m", "the chuck"),
    StandIn("hub_x", -0.04, "m", "the downfeed hub, along x"),
    StandIn("hub_side_gap", 0.025, "m", "the hub's centre beyond the head's right side"),
    StandIn("hub_above_head", 0.075, "m", "the hub above the head's bottom"),
    StandIn("hub_radius", 0.03, "m", "the downfeed hub"),
    StandIn("hub_length", 0.05, "m", "the downfeed hub"),
    StandIn(
        "handle_length",
        0.178,
        "m",
        "a handle's stud",
        "the T33901 manual's part 102, 'STUD-DE M12-1.75 X 178' (p. 50), as Phase 1 cites it; "
        "not in this catalog",
    ),
    StandIn("handle_radius", 0.006, "m", "a handle's stud"),
    StandIn("handle_start", 0.02, "m", "where a stud starts, inside the hub"),
    StandIn(
        "knob_radius",
        0.0175,
        "m",
        "a handle's knob",
        "the T33901 manual's part 101, 'KNOB M12-1.75, D35' (p. 50), as Phase 1 cites it; "
        "not in this catalog",
    ),
    StandIn("knob_length", 0.04, "m", "a handle's knob"),
    StandIn("handle_1_angle", math.radians(-30), "rad", "a handle, in the x-z plane"),
    StandIn("handle_2_angle", math.radians(90), "rad", "a handle, in the x-z plane"),
    StandIn("handle_3_angle", math.radians(210), "rad", "a handle, in the x-z plane"),
    StandIn("rack_depth", 0.012, "m", "the column rack, along x"),
    StandIn("rack_width", 0.02, "m", "the column rack, along y"),
    StandIn("rack_gap", 0.01, "m", "the rack beyond the column's surface, and above the base"),
    StandIn("rack_top_gap", 0.02, "m", "the rack's top below the head"),
    StandIn("collar_height", 0.03, "m", "the rack's collar"),
    StandIn("collar_wall", 0.012, "m", "the rack's collar"),
    StandIn("bracket_length", 0.12, "m", "the table bracket"),
    StandIn("bracket_width", 0.11, "m", "the table bracket"),
    StandIn("bracket_height", 0.09, "m", "the table bracket"),
    StandIn("crank_radius", 0.01, "m", "the table height crank's shaft"),
    StandIn("crank_length", 0.06, "m", "the table height crank's shaft"),
    StandIn("crank_y", 0.09, "m", "the crank shaft's centre, along y"),
    StandIn("arm_height", 0.04, "m", "the table arm"),
    StandIn("arm_width", 0.06, "m", "the table arm"),
    StandIn("arm_front", 0.03, "m", "the table arm's front end, along x"),
    StandIn("tilt_offset", 0.065, "m", "where the arm leaves the bracket, from the column's axis"),
    StandIn("tilt_boss_radius", 0.03, "m", "the arm's tilt boss"),
    StandIn("tilt_boss_length", 0.04, "m", "the arm's tilt boss"),
    StandIn("table_hub_radius", 0.02, "m", "the table's hub under its centre"),
    StandIn("table_hub_length", 0.03, "m", "the table's hub under its centre"),
    StandIn(
        "t_slot_depth",
        0.012,
        "m",
        "a slot's depth; slots are drawn parallel, along x",
        "made-up value: the catalog prints the slots' number and size only, and the Phase 1 "
        "model has no slots",
    ),
)

DRILL_PRESS = Template(
    name="drill_press",
    title="Bench drill press",
    part_ids=(
        "frame",
        "quill",
        "spindle",
        "handle_hub",
        "column_rack",
        "table_bracket",
        "table_arm",
        "table",
    ),
    cited=_DRILL_PRESS_CITED,
    derived=_DRILL_PRESS_DERIVED,
    stand_ins=_DRILL_PRESS_STAND_INS,
    stand_in_reason=(
        "made-up value, as in the Phase 1 box-and-cylinder drill press "
        "(usd/primitive_drill_press.py); the catalog does not print it"
    ),
    checks=(
        Check(
            "the swing is twice the throat (spindle to column)",
            ("swing", "spindle_to_column"),
            lambda p: (p["swing"], 2 * p["spindle_to_column"]),
        ),
    ),
    overall=("overall_depth", "overall_width", "overall_height"),
    notes=(
        (
            "Parts and ids are the Phase 1 test model's (usd/primitive_drill_press.py), so a "
            "later joint step can use them; there are no joints here."
        ),
        "The table is drawn at its lowest, square to the column, untilted.",
        "Left out of Phase 1's layout: the crank's handle on the table bracket.",
        "Slots are plain grooves (no undercut), parallel to x and evenly spaced: a stand-in.",
    ),
)

TEMPLATES: dict[str, Template] = {DRILL_PRESS.name: DRILL_PRESS}
