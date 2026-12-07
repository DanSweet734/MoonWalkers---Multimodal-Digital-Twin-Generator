"""Build a CadQuery template from a Pipeline D result, then open it in Blender (decision 0044).

A new output folder (never replaced) gets:

* ``parameters.json``: every number the model uses, with its kind (cited, derived, stand-in) and
  its source;
* ``model.step`` (metres) and ``model.glb``: CadQuery's model, from the CadQuery environment;
* ``model.blend``: Blender's file, one object per part, named by part id;
* ``build.json``: versions, each part's bounds, the checks;
* ``RUN.md``: what was built from what, with every stand-in listed as an inaccuracy.

Nothing is stored in the knowledge base, and the model is not a twin: it has no joints, and a
Pipeline D result never carries parts (decision 0021's one-geometry rule).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from moonwalkers.clock import Clock, utc_now
from moonwalkers.contracts.pipeline_result import PipelineResult

from ..pipeline import run_worker
from .mapping import Filled, Parameter, fill
from .templates import Template

CAD_PYTHON_VARIABLE = "MOONWALKERS_CAD_PYTHON"
BLENDER_VARIABLE = "MOONWALKERS_BLENDER"
SETUP = "docs/setup/pipeline-d-cad.md"
WORKER = Path(__file__).with_name("cad_worker.py")
BLENDER_SCRIPT = Path(__file__).with_name("blender_import.py")
BLENDER_MARKER = "MOONWALKERS_BLENDER_RESULT "
# glTF tessellation: at most 0.5 mm from the true surface, 0.1 rad between facets. A setting of
# this build, not a fact about the machine.
MESH = {"tolerance_m": 0.0005, "angular_rad": 0.1}
BOUNDS_MATCH_M = 0.002  # Blender's part bounds must match CadQuery's within 2 mm

CadRunner = Callable[[dict[str, Any]], dict[str, Any]]
BlenderRunner = Callable[[Path, Path, Sequence[str]], dict[str, Any]]


class BuildError(Exception):
    """The build cannot start; nothing was written."""


@dataclass
class BuildReport:
    out_dir: Path
    problems: list[str]

    @property
    def ok(self) -> bool:
        return not self.problems


def cad_runner(python: str | None = None, timeout: float = 600) -> CadRunner:
    """Run ``cad_worker.py`` in the CadQuery environment (``MOONWALKERS_CAD_PYTHON``)."""

    def run(request: dict[str, Any]) -> dict[str, Any]:
        return run_worker(
            python,
            WORKER,
            request,
            timeout,
            "CadQuery",
            1_000_000,
            variable=CAD_PYTHON_VARIABLE,
            environment="the CadQuery environment",
            setup=SETUP,
        )

    return run


def blender_runner(blender: str | None = None, timeout: float = 600) -> BlenderRunner:
    """Run ``blender_import.py`` in Blender, without its window (``MOONWALKERS_BLENDER``)."""

    def run(glb: Path, blend: Path, part_ids: Sequence[str]) -> dict[str, Any]:
        executable = blender or os.environ.get(BLENDER_VARIABLE)
        if not executable:
            return {
                "status": "error",
                "message": f"Set {BLENDER_VARIABLE} to Blender's blender.exe. See {SETUP}.",
            }
        command = [
            executable,
            "--background",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "--python",
            str(BLENDER_SCRIPT),
            "--",
            str(glb),
            str(blend),
            ",".join(part_ids),
        ]
        try:
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return {"status": "error", "message": "Blender timed out."}
        except OSError:
            return {"status": "error", "message": "Could not start Blender."}
        for line in completed.stdout.splitlines():
            if line.startswith(BLENDER_MARKER):
                try:
                    data = json.loads(line[len(BLENDER_MARKER) :])
                except ValueError:
                    break
                if isinstance(data, dict):
                    return {"status": "imported", **data}
        tail = [line for line in completed.stderr.splitlines() if line.strip()][-3:]
        return {
            "status": "error",
            "message": f"Blender exited with {completed.returncode}: " + " | ".join(tail),
        }

    return run


def build(
    result_path: Path,
    template: Template,
    out_dir: Path,
    run_cad: CadRunner,
    run_blender: BlenderRunner | None,
    clock: Clock = utc_now,
) -> BuildReport:
    """Fill ``template`` from the result, build it, open it in Blender; ``MappingError`` and
    ``BuildError`` stop before anything is written."""
    if out_dir.exists():
        raise BuildError(f"{out_dir} exists; pick a new folder (builds are never replaced)")
    try:
        data = result_path.read_bytes()
        result = PipelineResult.model_validate_json(data)
    except OSError as exc:
        raise BuildError(f"cannot read {result_path}: {exc.strerror}") from None
    except ValidationError as exc:
        raise BuildError(f"{result_path} is not a valid PipelineResult:\n{exc}") from None
    filled = fill(result, template)

    out_dir.mkdir(parents=True)
    _write_json(out_dir / "parameters.json", filled.to_json())
    record: dict[str, Any] = {
        "template": template.name,
        "built_at": clock().isoformat(),
        "input": {
            "file": result_path.as_posix(),
            "sha256": hashlib.sha256(data).hexdigest(),
            "result_id": result.result_id,
            "produced_by": result.produced_by,
            "sources": [s.model_dump(mode="json", exclude_none=True) for s in result.sources],
        },
        "mesh": MESH,
    }
    problems: list[str] = []
    cad = run_cad(
        {
            "template": template.name,
            "parameters": filled.values(),
            "out_dir": str(out_dir.resolve()),
            "mesh": MESH,
        }
    )
    record["cad"] = cad
    parts: dict[str, Any] = {}
    if cad.get("status") != "built":
        problems.append(f"CadQuery: {cad.get('message', 'no answer')}")
    else:
        parts = dict(cad.get("parts") or {})
        if sorted(parts) != sorted(template.part_ids):
            problems.append(
                f"CadQuery built parts {sorted(parts)}, not the template's "
                f"{sorted(template.part_ids)}"
            )
        record["size_check"] = size_check(filled, parts)
        if run_blender is not None:
            blender = run_blender(
                out_dir.resolve() / "model.glb",
                out_dir.resolve() / "model.blend",
                template.part_ids,
            )
            record["blender"] = blender
            if blender.get("status") != "imported":
                problems.append(f"Blender: {blender.get('message', 'no answer')}")
            else:
                problems += _compare_bounds(parts, dict(blender.get("parts") or {}))
    record["problems"] = problems
    _write_json(out_dir / "build.json", record)
    (out_dir / "RUN.md").write_text(
        run_md(filled, record, out_dir.name, with_blender=run_blender is not None),
        encoding="utf-8",
        newline="\n",
    )
    return BuildReport(out_dir, problems)


def size_check(filled: Filled, parts: dict[str, Any]) -> list[dict[str, Any]]:
    """The model's overall extent along x, y and z against the catalog's printed size."""
    overall = filled.template.overall
    if overall is None or not parts:
        return []
    low = [min(b["min"][i] for b in parts.values()) for i in range(3)]
    high = [max(b["max"][i] for b in parts.values()) for i in range(3)]
    rows = []
    for i, (axis, name) in enumerate(zip("xyz", overall, strict=True)):
        model = high[i] - low[i]
        row: dict[str, Any] = {"axis": axis, "parameter": name, "model_m": model}
        printed = filled.parameters.get(name)
        if printed is not None:
            row["printed_m"] = printed.value
            row["difference"] = (model - printed.value) / printed.value
        rows.append(row)
    return rows


def _compare_bounds(cad: dict[str, Any], blender: dict[str, Any]) -> list[str]:
    problems = []
    for part_id, box in cad.items():
        other = blender.get(part_id)
        if other is None:
            problems.append(f"Blender has no object {part_id!r}")
            continue
        worst = max(
            abs(a - b) for key in ("min", "max") for a, b in zip(box[key], other[key], strict=True)
        )
        if worst > BOUNDS_MATCH_M:
            problems.append(
                f"{part_id}: Blender's bounds differ from CadQuery's by {worst:.4f} m (axes or "
                "units changed on the way)"
            )
    return problems


def _write_json(path: Path, data: Any) -> None:
    text = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------------- RUN.md
def _cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def show(value: float, unit: str) -> str:
    """A value for a reader: metres with inches, radians with degrees, counts as whole numbers."""
    if unit == "m":
        return f"{value:.4f} m ({value / 0.0254:.3f} in)"
    if unit == "rad":
        return f"{value:.4f} rad ({math.degrees(value):.1f} deg)"
    if unit == "1":
        return f"{value:g}"
    return f"{value:g} {unit}"


def _where(parameter: Parameter) -> str:
    return "; ".join(f"{c.source_id}, {c.locator}" for c in parameter.citations)


def run_md(filled: Filled, record: dict[str, Any], name: str, with_blender: bool) -> str:
    template = filled.template
    problems: list[str] = record.get("problems", [])
    cad = record.get("cad") or {}
    blender = record.get("blender") or {}
    built = cad.get("status") == "built"
    state = "failed" if not built else "built with problems" if problems else "built"
    source = record["input"]

    lines = [
        f"# CadQuery {template.title.lower()} from catalog facts: {name}",
        "",
        (
            f"Built {record['built_at'][:16].replace('T', ' ')} UTC by "
            "`python -m moonwalkers.pipelines.d.cad build`, "
            f"template `{template.name}` (decision 0044). This is a model to look at in Blender, "
            "**not a twin**: it has no joints, and nothing was stored in the knowledge base. "
            "Every number it uses is in `parameters.json`, with its source."
        ),
        "",
        f"## Result: {state}",
        "",
    ]
    lines += [f"- {p}" for p in problems] or ["- No problems."]
    lines += [
        "",
        "## Inputs",
        "",
        (
            f"- Pipeline D result `{source['file']}` (SHA-256 `{source['sha256']}`), "
            f"`{source['produced_by']}`."
        ),
    ]
    for s in source["sources"]:
        sha = f", SHA-256 `{s['sha256']}`" if s.get("sha256") else ""
        title = s.get("title") or s["uri"]
        lines.append(f"- Source `{s['source_id']}`: {title} (`{s['uri']}`{sha}).")
    mesh = record["mesh"]
    lines += [
        "",
        "## Tools and files",
        "",
        f"- CadQuery {cad.get('cadquery', 'not run')}; glTF tessellation "
        + f"{mesh['tolerance_m'] * 1000:g} mm, {mesh['angular_rad']} rad.",
    ]
    if with_blender:
        lines.append(f"- Blender {blender.get('blender', 'not run')}.")
    lines += [
        "- `parameters.json`: every number, its kind and its source.",
        "- `model.step`: CadQuery's solids, in metres.",
        "- `model.glb`: the same parts as meshes (glTF: metres, +Y up).",
    ]
    if with_blender:
        lines.append(
            "- `model.blend`: open it in Blender. One object per part, named by part id, "
            "under an empty named after the template; +Z up, the front towards +X."
        )
    lines += ["- `build.json`: versions, each part's bounds, the checks.", ""]

    cited = filled.of_kind("cited")
    lines += [
        f"## Cited values ({len(cited)})",
        "",
        "| Parameter | Value | As printed | Where |",
        "|---|---|---|---|",
    ]
    lines += [
        f"| `{p.name}` | {show(p.value, p.unit)} | {_cell('; '.join(p.printed))} | "
        f"{_cell(_where(p))} |"
        for p in cited
    ]
    derived = filled.of_kind("derived")
    lines += [
        "",
        f"## Derived values ({len(derived)})",
        "",
        "| Parameter | Value | Formula | Why |",
        "|---|---|---|---|",
    ]
    lines += [
        f"| `{p.name}` | {show(p.value, p.unit)} | `{p.formula}` | {_cell(p.reason or '')} |"
        for p in derived
    ]

    stand_ins = filled.of_kind("stand_in")
    lines += [
        "",
        "## Inaccuracies",
        "",
        f"### Stand-ins ({len(stand_ins)})",
        "",
        "Labelled stand-ins, not the machine's sizes. Each is a known inaccuracy.",
        "",
        "| Parameter | Value | What | Why |",
        "|---|---|---|---|",
    ]
    lines += [
        f"| `{p.name}` | {show(p.value, p.unit)} | {_cell(p.meaning)} | {_cell(p.reason or '')} |"
        for p in stand_ins
    ]
    rows = record.get("size_check") or []
    if rows:
        lines += [
            "",
            "### Size check (the whole model against the printed size)",
            "",
            "| Axis | Model | Printed | Difference |",
            "|---|---|---|---|",
        ]
        for row in rows:
            printed = show(row["printed_m"], "m") if "printed_m" in row else "not printed"
            difference = f"{row['difference'] * 100:+.1f}%" if "difference" in row else ""
            lines.append(
                f"| {row['axis']} (`{row['parameter']}`) | {show(row['model_m'], 'm')} | "
                f"{printed} | {difference} |"
            )
    lines += ["", "### Checks", ""]
    lines += [f"- {c}" for c in filled.checks] or ["- None."]
    if filled.left_out:
        lines += ["", "### Left out", ""] + [f"- {item}" for item in filled.left_out]
    if template.notes:
        lines += ["", "### Template notes", ""] + [f"- {note}" for note in template.notes]
    return "\n".join(lines) + "\n"
