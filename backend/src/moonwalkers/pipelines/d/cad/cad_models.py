"""CadQuery templates' geometry; run in the CadQuery environment, never imported by the backend.

Each builder takes a template's named numbers (SI: m, rad), as ``mapping.py`` filled them from
catalog facts, and returns one ``cadquery.Assembly`` with one child per part, named by part id.
Every number used here is a parameter in ``parameters.json``, where its source is recorded; the
code only lays the parts out (decision 0044). Twin frame (decision 0012): metres, +Z up, the front
towards +X, the operator's right towards +Y, the origin on the floor under the spindle.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence

import cadquery as cq

Vec = Sequence[float]

# Display colours only (red, green, blue in 0..1): not facts about the machine.
COLOURS: dict[str, tuple[float, float, float]] = {
    "frame": (0.42, 0.45, 0.50),
    "quill": (0.75, 0.76, 0.78),
    "spindle": (0.20, 0.20, 0.22),
    "handle_hub": (0.15, 0.15, 0.15),
    "column_rack": (0.55, 0.50, 0.40),
    "table_bracket": (0.35, 0.38, 0.42),
    "table_arm": (0.30, 0.33, 0.37),
    "table": (0.60, 0.62, 0.65),
}


def box(size: Vec, center: Vec) -> cq.Workplane:
    """A box of ``size`` (x, y, z) centred on ``center``."""
    return cq.Workplane("XY").box(*size).translate(tuple(center))


def cylinder(radius: float, length: float, axis: Vec, center: Vec) -> cq.Workplane:
    """A cylinder along ``axis``, centred on ``center``."""
    direction = cq.Vector(*axis).normalized()
    start = cq.Vector(*center) - direction * (length / 2)
    return cq.Workplane("XY").add(cq.Solid.makeCylinder(radius, length, start, direction))


def joined(*pieces: cq.Workplane) -> cq.Workplane:
    """The pieces of one rigid part, fused into one shape."""
    shape = pieces[0]
    for piece in pieces[1:]:
        shape = shape.union(piece)
    return shape


def drill_press(p: Mapping[str, float]) -> dict[str, cq.Workplane]:
    """The bench drill press, laid out as the Phase 1 test model (primitive_drill_press.py)."""
    column_r = p["column_diameter"] / 2
    head_bottom = p["spindle_nose_z"] + p["head_gap"]
    head_back = p["column_x"] - p["head_back_margin"]
    base_back = p["column_x"] - p["base_back_margin"]
    column_top = head_bottom + p["column_above_head"]
    head_height = p["overall_height"] - head_bottom

    frame = joined(
        box(
            (p["base_length"], p["base_width"], p["base_top"]),
            (base_back + p["base_length"] / 2, 0, p["base_top"] / 2),
        ),
        cylinder(
            p["column_foot_radius"],
            p["column_foot_height"],
            (0, 0, 1),
            (p["column_x"], 0, p["base_top"] + p["column_foot_height"] / 2),
        ),
        cylinder(
            column_r,
            column_top - p["base_top"],
            (0, 0, 1),
            (p["column_x"], 0, (p["base_top"] + column_top) / 2),
        ),
        box(
            (p["head_front"] - head_back, 2 * p["head_half_width"], head_height),
            ((p["head_front"] + head_back) / 2, 0, head_bottom + head_height / 2),
        ),
    )

    quill = cylinder(
        p["quill_diameter"] / 2,
        p["quill_length"],
        (0, 0, 1),
        (0, 0, p["spindle_nose_z"] + p["quill_length"] / 2),
    )
    spindle = cylinder(
        p["chuck_radius"],
        p["chuck_length"],
        (0, 0, 1),
        (0, 0, p["spindle_nose_z"] - p["chuck_length"] / 2),
    )

    hub = (
        p["hub_x"],
        p["head_half_width"] + p["hub_side_gap"],
        head_bottom + p["hub_above_head"],
    )
    handle_pieces = [cylinder(p["hub_radius"], p["hub_length"], (0, 1, 0), hub)]
    for key in ("handle_1_angle", "handle_2_angle", "handle_3_angle"):
        d = (math.cos(p[key]), 0.0, math.sin(p[key]))
        stud = [h + di * (p["handle_start"] + p["handle_length"] / 2) for h, di in zip(hub, d)]
        knob = [
            h + di * (p["handle_start"] + p["handle_length"] - p["knob_length"] / 2)
            for h, di in zip(hub, d)
        ]
        handle_pieces += [
            cylinder(p["handle_radius"], p["handle_length"], d, stud),
            cylinder(p["knob_radius"], p["knob_length"], d, knob),
        ]
    handle_hub = joined(*handle_pieces)

    rack_bottom = p["base_top"] + p["rack_gap"]
    rack_top = head_bottom - p["rack_top_gap"]
    column_rack = joined(
        box(
            (p["rack_depth"], p["rack_width"], rack_top - rack_bottom),
            (p["column_x"], column_r + p["rack_gap"], (rack_bottom + rack_top) / 2),
        ),
        cylinder(
            column_r + p["collar_wall"],
            p["collar_height"],
            (0, 0, 1),
            (p["column_x"], 0, rack_top),
        ),
    )

    table_top = p["floor_to_table_low"]
    arm_z = table_top - p["table_thickness"] - p["arm_height"] / 2
    table_bracket = joined(
        box(
            (p["bracket_length"], p["bracket_width"], p["bracket_height"]),
            (p["column_x"], 0, arm_z),
        ),
        cylinder(
            p["crank_radius"], p["crank_length"], (0, 1, 0), (p["column_x"], p["crank_y"], arm_z)
        ),
    )

    tilt_x = p["column_x"] + p["tilt_offset"]
    table_arm = joined(
        box(
            (p["arm_front"] - tilt_x, p["arm_width"], p["arm_height"]),
            ((tilt_x + p["arm_front"]) / 2, 0, arm_z),
        ),
        cylinder(
            p["tilt_boss_radius"],
            p["tilt_boss_length"],
            (1, 0, 0),
            (tilt_x + p["tilt_boss_length"] / 2, 0, arm_z),
        ),
    )

    plate = box(
        (p["table_length"], p["table_width"], p["table_thickness"]),
        (0, 0, table_top - p["table_thickness"] / 2),
    )
    slots = round(p["t_slot_count"])
    if slots > 0 and p["t_slot_width"] > 0:
        pitch = p["table_width"] / slots
        for i in range(slots):
            y = -p["table_width"] / 2 + pitch * (i + 0.5)
            plate = plate.cut(
                box(
                    (p["table_length"] * 1.01, p["t_slot_width"], 2 * p["t_slot_depth"]),
                    (0, y, table_top),
                )
            )
    table = joined(
        plate,
        cylinder(
            p["table_hub_radius"],
            p["table_hub_length"],
            (0, 0, 1),
            (0, 0, table_top - p["table_thickness"] - p["table_hub_length"] / 2),
        ),
    )

    return {
        "frame": frame,
        "quill": quill,
        "spindle": spindle,
        "handle_hub": handle_hub,
        "column_rack": column_rack,
        "table_bracket": table_bracket,
        "table_arm": table_arm,
        "table": table,
    }


BUILDERS: dict[str, Callable[[Mapping[str, float]], dict[str, cq.Workplane]]] = {
    "drill_press": drill_press,
}


def assemble(template: str, parts: Mapping[str, cq.Workplane]) -> cq.Assembly:
    """The template's parts as one assembly, each child named by its part id."""
    assembly = cq.Assembly(name=template)
    for part_id, shape in parts.items():
        colour = COLOURS.get(part_id, (0.5, 0.5, 0.5))
        assembly.add(shape, name=part_id, color=cq.Color(*colour))
    return assembly


def bounds(shape: cq.Workplane) -> dict[str, list[float]]:
    box_ = shape.val().BoundingBox()
    return {"min": [box_.xmin, box_.ymin, box_.zmin], "max": [box_.xmax, box_.ymax, box_.zmax]}
