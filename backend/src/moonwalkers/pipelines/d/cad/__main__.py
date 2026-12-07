"""Fill a CadQuery template from a Pipeline D result and open it in Blender (decision 0044).

From ``backend/``::

    uv run python -m moonwalkers.pipelines.d.cad list
    uv run python -m moonwalkers.pipelines.d.cad map <result.json> --template drill_press
    uv run python -m moonwalkers.pipelines.d.cad build <result.json> --template drill_press \\
        --out ../data/machines/<machine>/cad_tries/<date>_<template> [--no-blender]

``map`` shows which value fills each parameter and writes nothing. ``build`` needs
``MOONWALKERS_CAD_PYTHON`` (the CadQuery environment's Python) and, unless ``--no-blender``,
``MOONWALKERS_BLENDER`` (blender.exe); ``--cad-python`` and ``--blender`` override them. Exit codes:
0 built, 1 built with problems or failed (see the folder's RUN.md), 2 nothing built.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from pydantic import ValidationError

from moonwalkers.contracts.pipeline_result import PipelineResult

from .build import (
    BlenderRunner,
    BuildError,
    CadRunner,
    blender_runner,
    build,
    cad_runner,
    show,
)
from .mapping import MappingError, fill
from .templates import TEMPLATES


def main(
    argv: Sequence[str] | None = None,
    run_cad: CadRunner | None = None,
    run_blender: BlenderRunner | None = None,
) -> int:
    """``run_cad`` and ``run_blender`` replace the real runners (the tests' fakes)."""
    args = _parser().parse_args(argv)
    try:
        if args.command == "list":
            print(_listing())
            return 0
        template = TEMPLATES[args.template]
        if args.command == "map":
            try:
                result = PipelineResult.model_validate_json(args.result.read_bytes())
            except (OSError, ValidationError) as exc:
                raise BuildError(f"cannot read {args.result} as a PipelineResult: {exc}") from None
            filled = fill(result, template)
            for p in filled.parameters.values():
                printed = "; ".join(p.printed) or p.formula or p.reason or ""
                print(f"{p.kind:<9} {p.name:<22} {show(p.value, p.unit):<28} {printed}")
            for line in filled.checks + filled.left_out:
                print(line)
            return 0
        report = build(
            args.result,
            template,
            args.out,
            run_cad or cad_runner(args.cad_python),
            None if args.no_blender else (run_blender or blender_runner(args.blender)),
        )
    except (BuildError, MappingError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(f"wrote {report.out_dir} (see its RUN.md)", file=sys.stderr)
    for problem in report.problems:
        print(f"problem: {problem}", file=sys.stderr)
    return 0 if report.ok else 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m moonwalkers.pipelines.d.cad",
        description="Fill a CadQuery template from a Pipeline D result; open it in Blender.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="the templates and the printed labels each one reads")
    for name, text in (
        ("map", "show each parameter's value and source; write nothing"),
        ("build", "build the model into a new folder"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument("result", type=Path, help="a Pipeline D result (JSON)")
        command.add_argument("--template", required=True, choices=sorted(TEMPLATES))
        if name == "build":
            command.add_argument("--out", type=Path, required=True, help="a new folder")
            command.add_argument("--no-blender", action="store_true", help="stop after CadQuery")
            command.add_argument("--cad-python", default=None, help="the CadQuery env's Python")
            command.add_argument("--blender", default=None, help="blender.exe")
    return parser


def _listing() -> str:
    lines = []
    for template in TEMPLATES.values():
        lines.append(f"{template.name}: {template.title}; parts {', '.join(template.part_ids)}")
        for spec in template.cited:
            labels = " | ".join(label.pattern for label in spec.labels)
            need = "required" if spec.required and spec.fallback is None else "optional"
            lines.append(f"  {spec.name:<22} {need:<9} {labels}")
    return "\n".join(lines)


if __name__ == "__main__":
    sys.exit(main())
