"""One JSON request on stdin, one JSON response on stdout; run in the CadQuery environment.

Request: ``{"template": "drill_press", "parameters": {name: number}, "out_dir": "<folder>",
"mesh": {"tolerance_m": 0.0005, "angular_rad": 0.1}}``. The folder must exist. The worker writes
``model.step`` (in metres) and ``model.glb`` there (glTF is metres and +Y up; CadQuery turns its
+Z up into it), and answers ``{"status": "built", "cadquery": "<version>", "files": [...],
"parts": {part_id: {"min": [x, y, z], "max": [x, y, z]}}}``, or ``{"status": "error",
"message": ...}``.

This file runs directly, without importing the backend or Pydantic (decision 0044), like
``catalog_worker.py``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

MAX_REQUEST = 1_000_000
FILES = ("model.step", "model.glb")


def build(request: dict[str, Any]) -> dict[str, Any]:
    """Build the template's assembly and write its files."""
    import cadquery as cq

    if __package__:
        from .cad_models import BUILDERS, assemble, bounds
    else:
        from cad_models import BUILDERS, assemble, bounds

    template = str(request["template"])
    if template not in BUILDERS:
        return {"status": "error", "message": f"No CadQuery template named {template!r}."}
    parameters = {str(k): float(v) for k, v in dict(request["parameters"]).items()}
    out_dir = Path(request["out_dir"])
    if not out_dir.is_dir():
        return {"status": "error", "message": "The output folder does not exist."}
    mesh = dict(request.get("mesh") or {})
    tolerance = float(mesh.get("tolerance_m", 0.0005))
    angular = float(mesh.get("angular_rad", 0.1))

    parts = BUILDERS[template](parameters)
    assembly = assemble(template, parts)
    assembly.export(str(out_dir / "model.step"), unit="M")
    assembly.export(str(out_dir / "model.glb"), tolerance=tolerance, angularTolerance=angular)
    return {
        "status": "built",
        "cadquery": cq.__version__,
        "files": [name for name in FILES if (out_dir / name).is_file()],
        "parts": {part_id: bounds(shape) for part_id, shape in parts.items()},
    }


def main() -> int:
    try:
        request = json.loads(sys.stdin.read(MAX_REQUEST))
        result = build(request)
    except ImportError:
        result = {"status": "error", "message": "The CadQuery environment needs cadquery."}
    except KeyError as error:
        result = {"status": "error", "message": f"Missing value in the request: {error}."}
    except Exception as error:  # noqa: BLE001 - any CadQuery failure becomes one message, not a crash
        text = str(error)[:200]
        result = {"status": "error", "message": f"CadQuery failed ({type(error).__name__}: {text})"}
    # ASCII only, so the console's encoding on Windows cannot break the response.
    print(json.dumps(result, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
