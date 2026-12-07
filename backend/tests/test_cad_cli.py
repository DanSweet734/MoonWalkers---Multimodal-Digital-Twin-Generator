"""``python -m moonwalkers.pipelines.d.cad``: a CadQuery template from a Pipeline D result, then
Blender (decision 0044). CadQuery and Blender are faked here; ``test_cad_worker.py`` runs the real
CadQuery template in its own environment."""

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

import pytest

from moonwalkers.pipelines.d.cad.__main__ import main
from moonwalkers.pipelines.d.cad.build import (
    BLENDER_MARKER,
    BLENDER_SCRIPT,
    WORKER,
    blender_runner,
    cad_runner,
)
from moonwalkers.pipelines.d.cad.templates import DRILL_PRESS

FIXTURE = Path(__file__).parent / "fixtures" / "pipeline_d_t33901_dimensions.json"
PARTS = {
    part_id: {"min": [-0.1 * i, -0.1, 0.0], "max": [0.1 * i, 0.1, 0.99]}
    for i, part_id in enumerate(DRILL_PRESS.part_ids, start=1)
}


class FakeCad:
    def __init__(self, answer: dict[str, Any] | None = None) -> None:
        self.answer = answer or {"status": "built", "cadquery": "2.8.0", "parts": PARTS}
        self.requests: list[dict[str, Any]] = []

    def __call__(self, request: dict[str, Any]) -> dict[str, Any]:
        self.requests.append(request)
        return self.answer


class FakeBlender:
    def __init__(self, parts: dict[str, Any] | None = None) -> None:
        self.parts = PARTS if parts is None else parts
        self.calls: list[tuple[Path, Path, list[str]]] = []

    def __call__(self, glb: Path, blend: Path, part_ids: Any) -> dict[str, Any]:
        self.calls.append((glb, blend, list(part_ids)))
        return {"status": "imported", "blender": "5.3.0", "parts": self.parts}


def build(out: Path, *extra: str, cad: Any = None, blender: Any = None) -> int:
    argv = ["build", str(FIXTURE), "--template", "drill_press", "--out", str(out), *extra]
    return main(argv, run_cad=cad or FakeCad(), run_blender=blender or FakeBlender())


def test_build_writes_the_folder(tmp_path: Path) -> None:
    out = tmp_path / "cad_tries" / "2026-12-02_drill-press"
    cad, blender = FakeCad(), FakeBlender()
    assert build(out, cad=cad, blender=blender) == 0
    assert sorted(p.name for p in out.iterdir()) == ["RUN.md", "build.json", "parameters.json"]

    request = cad.requests[0]
    assert request["template"] == "drill_press"
    assert request["out_dir"] == str(out.resolve())
    assert request["parameters"]["column_diameter"] == pytest.approx(3.125 * 0.0254)
    assert request["mesh"] == {"tolerance_m": 0.0005, "angular_rad": 0.1}
    assert blender.calls == [
        (out.resolve() / "model.glb", out.resolve() / "model.blend", list(DRILL_PRESS.part_ids))
    ]

    parameters = json.loads((out / "parameters.json").read_text(encoding="utf-8"))
    assert {p["kind"] for p in parameters["parameters"]} == {"cited", "derived", "stand_in"}
    record = json.loads((out / "build.json").read_text(encoding="utf-8"))
    assert record["problems"] == []
    assert record["input"]["sources"][0]["source_id"] == "src-t33901-ds"
    assert [row["axis"] for row in record["size_check"]] == ["x", "y", "z"]

    run = (out / "RUN.md").read_text(encoding="utf-8")
    assert "## Result: built" in run
    assert "**not a twin**" in run
    assert f"### Stand-ins ({len(DRILL_PRESS.stand_ins)})" in run
    assert "| `column_diameter` | 0.0794 m (3.125 in) | Column Diameter ... 3-1/8 in." in run
    assert "Blender 5.3.0" in run
    assert "agrees: the swing is twice the throat" in run


def test_an_existing_folder_is_never_replaced(tmp_path: Path, capsys) -> None:
    out = tmp_path / "try"
    out.mkdir()
    cad = FakeCad()
    assert build(out, cad=cad) == 2
    assert "exists" in capsys.readouterr().err
    assert cad.requests == []
    assert list(out.iterdir()) == []


def test_a_mapping_problem_writes_nothing(tmp_path: Path, capsys) -> None:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    data["facts"] = [
        f for f in data["facts"] if "Column Diameter" not in f["citations"][0]["quote"]
    ]
    result = tmp_path / "result.json"
    result.write_text(json.dumps(data), encoding="utf-8")
    out = tmp_path / "try"
    code = main(
        ["build", str(result), "--template", "drill_press", "--out", str(out)],
        run_cad=FakeCad(),
        run_blender=FakeBlender(),
    )
    assert code == 2
    assert "column_diameter" in capsys.readouterr().err
    assert not out.exists()


def test_a_cadquery_failure_is_reported_and_blender_not_run(tmp_path: Path) -> None:
    out = tmp_path / "try"
    blender = FakeBlender()
    cad = FakeCad({"status": "error", "message": "CadQuery failed (StdFail_NotDone: )"})
    assert build(out, cad=cad, blender=blender) == 1
    assert blender.calls == []
    run = (out / "RUN.md").read_text(encoding="utf-8")
    assert "## Result: failed" in run
    assert "- CadQuery: CadQuery failed (StdFail_NotDone: )" in run


def test_blender_bounds_must_match_cadquery_s(tmp_path: Path) -> None:
    moved = {
        k: {"min": v["min"], "max": [v["max"][0], v["max"][2], v["max"][1]]}
        for k, v in PARTS.items()
    }
    out = tmp_path / "try"
    assert build(out, blender=FakeBlender(moved)) == 1
    record = json.loads((out / "build.json").read_text(encoding="utf-8"))
    assert any("axes or units changed" in p for p in record["problems"])


def test_missing_parts_are_a_problem(tmp_path: Path) -> None:
    some = {k: v for k, v in PARTS.items() if k != "table"}
    out = tmp_path / "try"
    assert (
        build(out, cad=FakeCad({"status": "built", "parts": some}), blender=FakeBlender(some)) == 1
    )
    record = json.loads((out / "build.json").read_text(encoding="utf-8"))
    assert "not the template's" in record["problems"][0]


def test_no_blender_stops_after_cadquery(tmp_path: Path) -> None:
    out = tmp_path / "try"
    blender = FakeBlender()
    assert build(out, "--no-blender", blender=blender) == 0
    assert blender.calls == []
    assert "model.blend" not in (out / "RUN.md").read_text(encoding="utf-8")


def test_map_shows_the_parameters_and_writes_nothing(tmp_path: Path, capsys) -> None:
    assert main(["map", str(FIXTURE), "--template", "drill_press"]) == 0
    printed = capsys.readouterr().out
    assert "cited     base_length" in printed
    assert "derived   base_top" in printed
    assert "stand_in  head_gap" in printed


def test_list_names_the_template_and_its_labels(capsys) -> None:
    assert main(["list"]) == 0
    printed = capsys.readouterr().out
    assert printed.startswith("drill_press: Bench drill press")
    assert "column_diameter" in printed


# ------------------------------------------------------------------------------- the runners
def test_the_cad_runner_needs_its_python_and_starts_the_worker(tmp_path: Path) -> None:
    with patch.dict("os.environ", {}, clear=True), patch("subprocess.run") as run:
        answer = cad_runner()({"template": "drill_press"})
        run.assert_not_called()
    assert "MOONWALKERS_CAD_PYTHON" in answer["message"]
    assert "docs/setup/pipeline-d-cad.md" in answer["message"]

    with patch("subprocess.run") as run:
        run.return_value = SimpleNamespace(returncode=0, stdout='{"status": "built"}')
        assert cad_runner("C:/mw-cad/python.exe", timeout=5)({"x": 1}) == {"status": "built"}
        args, kwargs = run.call_args
    assert args[0] == ["C:/mw-cad/python.exe", str(WORKER)]
    assert json.loads(kwargs["input"]) == {"x": 1}
    assert kwargs["timeout"] == 5


def test_the_blender_runner_reads_its_marker_line() -> None:
    line = BLENDER_MARKER + json.dumps({"blender": "5.3.0", "parts": PARTS})
    with patch("subprocess.run") as run:
        run.return_value = SimpleNamespace(
            returncode=0, stdout=f"Blender 5.3.0\n{line}\nBlender quit\n", stderr=""
        )
        answer = blender_runner("blender.exe")(Path("m.glb"), Path("m.blend"), ["frame", "table"])
        command = run.call_args.args[0]
    assert answer["status"] == "imported"
    assert answer["parts"] == PARTS
    assert command[:6] == [
        "blender.exe",
        "--background",
        "--factory-startup",
        "--python-exit-code",
        "1",
        "--python",
    ]
    assert command[6:] == [str(BLENDER_SCRIPT), "--", "m.glb", "m.blend", "frame,table"]


def test_the_blender_runner_reports_a_failed_script() -> None:
    with patch("subprocess.run") as run:
        run.return_value = SimpleNamespace(
            returncode=1,
            stdout="",
            stderr="Traceback\nRuntimeError: no mesh object for part(s): x\n",
        )
        answer = blender_runner("blender.exe")(Path("m.glb"), Path("m.blend"), ["x"])
    assert answer["status"] == "error"
    assert "exited with 1" in answer["message"]
    assert "no mesh object" in answer["message"]
    with patch.dict("os.environ", {}, clear=True), patch("subprocess.run") as run:
        answer = blender_runner()(Path("m.glb"), Path("m.blend"), ["x"])
        run.assert_not_called()
    assert "MOONWALKERS_BLENDER" in answer["message"]
