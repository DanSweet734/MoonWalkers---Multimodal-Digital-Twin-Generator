"""Import a CadQuery template's glTF into Blender and save it as a .blend; run inside Blender.

    blender --background --factory-startup --python-exit-code 1 --python blender_import.py -- \\
        <model.glb> <model.blend> <part_id,part_id,...>

Blender's glTF importer turns glTF's +Y up back into Blender's +Z up, so the twin frame
(decision 0012: metres, +Z up, the front towards +X) comes through unchanged; this was checked by
round trip on 2026-12-02 (docs/worklog/2026-12-02.md). The script uses only ``bpy`` and the
standard library, and prints one line, ``MOONWALKERS_BLENDER_RESULT {json}``, with Blender's
version and each part object's world bounding box. A part id with no object of its name is an
error: the .blend is not saved.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy  # type: ignore[import-not-found]  # only inside Blender
from mathutils import Vector  # type: ignore[import-not-found]

MARKER = "MOONWALKERS_BLENDER_RESULT "


def main(argv: list[str]) -> int:
    args = argv[argv.index("--") + 1 :] if "--" in argv else []
    if len(args) != 3:
        raise SystemExit("usage: ... -- <model.glb> <model.blend> <part ids, comma separated>")
    glb, blend, part_ids = Path(args[0]), Path(args[1]), [p for p in args[2].split(",") if p]

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"

    objects = {o.name: o for o in scene.objects}
    missing = [p for p in part_ids if p not in objects or objects[p].type != "MESH"]
    if missing:
        raise RuntimeError(f"no mesh object for part(s): {', '.join(missing)}")
    parts = {}
    for part_id in part_ids:
        obj = objects[part_id]
        obj["moonwalkers_part_id"] = part_id
        corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        parts[part_id] = {
            "min": [min(c[i] for c in corners) for i in range(3)],
            "max": [max(c[i] for c in corners) for i in range(3)],
        }
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    print(MARKER + json.dumps({"blender": bpy.app.version_string, "parts": parts}))
    return 0


if __name__ == "__main__":
    main(sys.argv)
