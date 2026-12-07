"""The CadQuery worker and the drill-press template, run for real (decision 0044).

CadQuery is not in the backend's environment, so these tests skip themselves there. Run them
from ``backend/`` with the CadQuery environment's Python (docs/setup/pipeline-d-cad.md)::

    C:\\mw-cad\\Scripts\\python.exe -m unittest discover -s tests -p test_cad_worker.py -v

They use only the standard library, since that environment has no pytest or Pydantic. The
parameters come from ``fixtures/cad_drill_press_parameters.json``; ``FixtureTests``, which runs
under the backend's pytest, keeps it equal to what the mapping fills from the T33901 fixture.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
WORKER = HERE.parent / "src" / "moonwalkers" / "pipelines" / "d" / "cad" / "cad_worker.py"
PARAMETERS = HERE / "fixtures" / "cad_drill_press_parameters.json"
RESULT = HERE / "fixtures" / "pipeline_d_t33901_dimensions.json"
PART_IDS = [
    "frame",
    "quill",
    "spindle",
    "handle_hub",
    "column_rack",
    "table_bracket",
    "table_arm",
    "table",
]
HAS_CADQUERY = importlib.util.find_spec("cadquery") is not None
HAS_BACKEND = importlib.util.find_spec("pydantic") is not None


def run_worker(request: dict) -> dict:
    completed = subprocess.run(
        [sys.executable, str(WORKER)],
        input=json.dumps(request),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=300,
        check=True,
    )
    return json.loads(completed.stdout)


@unittest.skipUnless(HAS_CADQUERY, "needs the CadQuery environment (docs/setup/pipeline-d-cad.md)")
class DrillPressTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = tempfile.TemporaryDirectory()
        cls.out = Path(cls.folder.name)
        cls.p = json.loads(PARAMETERS.read_text(encoding="utf-8"))
        cls.answer = run_worker(
            {
                "template": "drill_press",
                "parameters": cls.p,
                "out_dir": str(cls.out),
                "mesh": {"tolerance_m": 0.0005, "angular_rad": 0.1},
            }
        )

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def bounds(self, part_id: str) -> tuple[list[float], list[float]]:
        box = self.answer["parts"][part_id]
        return box["min"], box["max"]

    def test_it_builds_every_part_and_both_files(self) -> None:
        self.assertEqual(self.answer["status"], "built", self.answer.get("message"))
        self.assertEqual(sorted(self.answer["parts"]), sorted(PART_IDS))
        self.assertEqual(self.answer["files"], ["model.step", "model.glb"])
        self.assertTrue(self.answer["cadquery"])

    def test_the_step_file_is_in_metres(self) -> None:
        step = (self.out / "model.step").read_text(encoding="utf-8", errors="replace")
        self.assertIn("SI_UNIT($,.METRE.)", step)

    def test_the_glb_is_binary_gltf(self) -> None:
        self.assertEqual((self.out / "model.glb").read_bytes()[:4], b"glTF")

    def test_the_cited_sizes_are_drawn(self) -> None:
        p = self.p
        low = [min(self.answer["parts"][k]["min"][i] for k in PART_IDS) for i in range(3)]
        high = [max(self.answer["parts"][k]["max"][i] for k in PART_IDS) for i in range(3)]
        self.assertAlmostEqual(low[2], 0.0, places=6)  # on the floor
        self.assertAlmostEqual(high[2], p["overall_height"], places=6)
        table_min, table_max = self.bounds("table")
        self.assertAlmostEqual(table_max[0] - table_min[0], p["table_length"], places=6)
        self.assertAlmostEqual(table_max[1] - table_min[1], p["table_width"], places=6)
        self.assertAlmostEqual(table_max[2], p["floor_to_table_low"], places=6)
        quill_min, quill_max = self.bounds("quill")
        # A cylinder's bounding box is a little loose (up to 1.5e-5 m seen on 2026-12-02).
        self.assertAlmostEqual(quill_max[0] - quill_min[0], p["quill_diameter"], delta=1e-4)
        self.assertAlmostEqual(quill_min[2], p["spindle_nose_z"], delta=1e-4)
        frame_min, _ = self.bounds("frame")
        # The head's back reaches past the base's, as in Phase 1 (0.10 m against 0.08 m).
        self.assertAlmostEqual(frame_min[0], p["column_x"] - p["head_back_margin"], places=6)
        self.assertAlmostEqual(frame_min[1], -p["base_width"] / 2, places=6)  # wider than the head

    def test_a_missing_parameter_is_named(self) -> None:
        p = dict(self.p)
        del p["head_gap"]
        with tempfile.TemporaryDirectory() as folder:
            answer = run_worker({"template": "drill_press", "parameters": p, "out_dir": folder})
        self.assertEqual(answer["status"], "error")
        self.assertIn("head_gap", answer["message"])

    def test_an_unknown_template_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            answer = run_worker({"template": "lathe", "parameters": {}, "out_dir": folder})
        self.assertEqual(answer["status"], "error")
        self.assertIn("lathe", answer["message"])


@unittest.skipUnless(HAS_BACKEND, "needs the backend's environment")
class FixtureTests(unittest.TestCase):
    def test_the_parameter_fixture_is_what_the_mapping_fills(self) -> None:
        from moonwalkers.contracts.pipeline_result import PipelineResult
        from moonwalkers.pipelines.d.cad.mapping import fill
        from moonwalkers.pipelines.d.cad.templates import DRILL_PRESS

        result = PipelineResult.model_validate_json(RESULT.read_bytes())
        expected = json.loads(PARAMETERS.read_text(encoding="utf-8"))
        self.assertEqual(fill(result, DRILL_PRESS).values(), expected)
        self.assertEqual(list(DRILL_PRESS.part_ids), PART_IDS)


if __name__ == "__main__":
    unittest.main()
