"""SAM 2 tracking across a video's frames (decision 0043), run in the generator's environment.

transformers 4.57.1, already there for Hunyuan3D-2, holds SAM 2's video model
(``transformers.models.sam2_video``); only its weights were added (2026-11-30, on Daniel's word)::

    <root>/models/facebook/sam2.1-hiera-large/   model.safetensors, four JSON files, DOWNLOAD.json

``DOWNLOAD.json`` records the Hugging Face repository, its revision and each file's SHA-256; a
track's record carries them. The job (``scripts/sam2_track_job.py``) is a subprocess, as the
generator's is, with the same runner.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .base import GeneratorError
from .hunyuan3d import Hunyuan3DConfig
from .subprocess_job import run_job

SAM2_REPO = "facebook/sam2.1-hiera-large"
DEFAULT_SCRIPT = Path(__file__).with_name("scripts") / "sam2_track_job.py"
DOWNLOAD_RECORD = "DOWNLOAD.json"
WEIGHTS = "model.safetensors"


@dataclass(frozen=True)
class Sam2Config:
    """The generator environment's Python and the SAM 2 weights' folder."""

    python: Path
    model_dir: Path
    timeout_s: float = 1800.0

    @classmethod
    def under(cls, root: Path) -> Sam2Config:
        """The standard layout under the generator folder (``C:\\mw-gen``)."""
        python = Hunyuan3DConfig.under(root).python
        return cls(python=python, model_dir=Path(root) / "models" / Path(*SAM2_REPO.split("/")))

    def model_record(self) -> dict[str, Any]:
        """The weights' repository, revision and SHA-256, from the download's record."""
        weights = self.model_dir / WEIGHTS
        if not weights.is_file():
            raise GeneratorError(
                f"SAM 2's weights are not at {weights} (decision 0043; docs/setup/generators.md)"
            )
        record = self.model_dir / DOWNLOAD_RECORD
        if not record.is_file():
            return {"repo": SAM2_REPO, "revision": None, "weights_sha256": None}
        data = json.loads(record.read_text(encoding="utf-8"))
        return {
            "repo": data.get("repo", SAM2_REPO),
            "revision": data.get("revision"),
            "weights_sha256": (data.get("files", {}).get(WEIGHTS) or {}).get("sha256"),
        }


def run_track(
    config: Sam2Config, job: dict[str, Any], out_dir: Path, script: Path = DEFAULT_SCRIPT
) -> dict[str, Any]:
    """Run one track job into ``out_dir``; the job's ``model_dir`` and ``out_dir`` are set here."""
    full = {**job, "model_dir": str(config.model_dir.resolve()), "out_dir": str(out_dir.resolve())}
    return run_job(config.python, script, full, out_dir, config.timeout_s)
