"""The images and output files in a run folder that a person may want to open (decision 0014).

Paths are relative to the data folder, the form the contract uses, so the API can serve them and
the dashboard can link to them. Only the rendered sheets are listed, not every single view.

``run_review`` lists what the agent asks the person to review before it generates (decision
0044): each video's contact sheet, its proposed frames and its tracks, and the cut-out sheet,
each with when it was last written, since the agent overwrites them as it works.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from moonwalkers.contracts.pipeline_result import Source
from moonwalkers.orchestrator import PhotoView
from moonwalkers.pipelines.b.build import CHECKS_DIR
from moonwalkers.pipelines.b.pipeline import (
    CUTOUTS_DIR,
    GENERATOR_DIR,
    INSPECT_DIR,
    MESHES_DIR,
    PARTS_PREVIEW_DIR,
)

from .runs import Workspace
from .status import JobPhoto
from .track import PICKS_SUFFIX, TRACK_RECORD, TRACKS_DIR
from .video import FRAMES_PREVIEW_DIR

IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".webp"})
# Rendered sheets (six views each), in the order the steps make them.
SHEETS = (
    (f"{INSPECT_DIR}/views.png", "Generated mesh, generator axes"),
    ("inspect_oriented/views.png", "Generated mesh, twin axes"),
    ("preview/assembled/views.png", "Preview: assembled"),
    ("preview/body/views.png", "Preview: body"),
    ("preview/spindle/views.png", "Preview: spindle"),
    (f"{PARTS_PREVIEW_DIR}/parts.png", "Preview: the parts"),
    (f"{PARTS_PREVIEW_DIR}/cuts.png", "Preview: the cut list on the generated mesh"),
)
ISAAC_SIM_DIR = "isaac-sim"  # screenshots from the hand check, when someone saved them

FileKind = Literal["image", "usd", "check", "notes", "record", "mesh", "log"]


class RunFile(BaseModel):
    label: str
    path: str = Field(description="relative to the data folder")
    kind: FileKind


def run_images(ws: Workspace, run_dir: Path) -> list[RunFile]:
    """The photo as the generator prepared it, the rendered sheets, and Isaac Sim screenshots."""
    run_dir = Path(run_dir)
    images = [
        RunFile(label=f"Generator input ({png.stem})", path=ws.relative(png), kind="image")
        for png in sorted((run_dir / GENERATOR_DIR / "prepared").glob("*.png"))
    ]
    images += [
        RunFile(label=label, path=ws.relative(run_dir / sheet), kind="image")
        for sheet, label in SHEETS
        if (run_dir / sheet).is_file()
    ]
    images += [
        RunFile(
            label=f"Preview: the parts over the {_slot(png)} photo",
            path=ws.relative(png),
            kind="image",
        )
        for png in sorted((run_dir / PARTS_PREVIEW_DIR).glob("on_*.png"))
    ]
    images += [
        RunFile(label=f"Isaac Sim check: {shot.name}", path=ws.relative(shot), kind="image")
        for shot in sorted((run_dir / ISAAC_SIM_DIR).glob("*"))
        if shot.suffix.lower() in IMAGE_SUFFIXES and shot.is_file()
    ]
    return images


def run_outputs(ws: Workspace, run_dir: Path) -> list[RunFile]:
    """The twin and its check files, the run notes, the JSON records, meshes and the log."""
    run_dir = Path(run_dir)

    def files(pattern: str, label: str, kind: FileKind) -> list[RunFile]:
        return [
            RunFile(label=label.format(name=p.name), path=ws.relative(p), kind=kind)
            for p in sorted(run_dir.glob(pattern))
            if p.is_file() and not p.name.startswith(".")
        ]

    return [
        *files("twin.usd*", "Twin ({name})", "usd"),
        *files(f"{CHECKS_DIR}/*.usd*", "Isaac Sim check file ({name})", "check"),
        *files("RUN.md", "Run notes (RUN.md)", "notes"),
        *files("*.json", "{name}", "record"),
        *files(f"{MESHES_DIR}/*.glb", "Part mesh ({name})", "mesh"),
        *files(f"{GENERATOR_DIR}/*.glb", "Generated mesh ({name})", "mesh"),
        *files(f"{GENERATOR_DIR}/*.log", "Generator log ({name})", "log"),
    ]


ReviewKind = Literal["frames", "picks", "track", "cutouts"]


API_PORT = 8000  # moonwalkers.api's default (``--port``)


def job_page(run_dir: Path, port: int = API_PORT) -> str:
    """The dashboard's page of the job in this run folder, where the person reviews what the
    agent made (decision 0044)."""
    run_dir = Path(run_dir)
    return f"http://127.0.0.1:{port}/#/jobs/{run_dir.parent.parent.name}/{run_dir.name}"


class ReviewSheet(BaseModel):
    """A sheet the agent made for the person to review (decision 0044)."""

    kind: ReviewKind = Field(
        description="frames: a video's contact sheet; picks: the frames proposed from a track; "
        "track: a mask carried through a video; cutouts: each photo as the generator gets it"
    )
    label: str
    path: str = Field(description="relative to the data folder")
    video: str | None = Field(default=None, description="the video's source id, when one")
    detail: str | None = Field(default=None, description="how it was made, when recorded")
    made_at: datetime = Field(description="when the file was last written")


def run_review(ws: Workspace, run_dir: Path, videos: Sequence[Source]) -> list[ReviewSheet]:
    """For each video in its order, its contact sheet, its proposed frames and its tracks (the
    newest first); then the cut-out sheet. Only sheets that exist are listed."""
    run_dir = Path(run_dir)
    sheets: list[ReviewSheet] = []

    def add(kind: ReviewKind, path: Path, label: str, video: str | None, detail: str | None):
        if path.is_file():
            when = datetime.fromtimestamp(path.stat().st_mtime, UTC)
            sheets.append(
                ReviewSheet(
                    kind=kind,
                    label=label,
                    path=ws.relative(path),
                    video=video,
                    detail=detail,
                    made_at=when,
                )
            )

    frames = run_dir / FRAMES_PREVIEW_DIR
    for video in videos:
        vid, name = video.source_id, video.uri.rsplit("/", 1)[-1]
        add("frames", frames / f"{vid}.png", f"Frames of {name}", vid, None)
        if not (frames / f"{vid}{PICKS_SUFFIX}.json").is_file():  # else shown one by one
            add(
                "picks",
                frames / f"{vid}{PICKS_SUFFIX}.png",
                f"Frames proposed from {name}",
                vid,
                None,
            )
        tracks = sorted((run_dir / TRACKS_DIR).glob(f"{vid}_*"), reverse=True)
        for folder in tracks:
            number = folder.name.removeprefix(f"{vid}_")  # <video>_<NNN> (decision 0043)
            label = f"Track {int(number)}" if number.isdigit() else f"Track {folder.name}"
            add("track", folder / "sheet.png", label, vid, _track_text(folder))
    add("cutouts", run_dir / CUTOUTS_DIR / "sheet.png", "Cut-outs", None, None)
    return sheets


def _track_text(folder: Path) -> str | None:
    """How a track was prompted, from its record (decision 0043), in a line."""
    try:
        record = json.loads((folder / TRACK_RECORD).read_text(encoding="utf-8"))
        prompt = record["prompt"]
        at = f"{float(prompt['time_s']):.2f} s"
        frames = record.get("frames_tracked")
    except (OSError, ValueError, KeyError, TypeError):
        return None
    source = prompt.get("from_photo")
    start = (
        f"from the cut-out of {source} ({at})"
        if prompt.get("kind") == "mask"
        else f"from a SAM box at {at}" + (f" on {source}" if source else "")
    )
    return start + (f"; {frames} frames tracked" if frames else "")


def _slot(png: Path) -> str:
    """The generator slot in a part preview's ``on_<slot>_photo.png``."""
    return png.stem.removeprefix("on_").removesuffix("_photo")


class ProposedFrame(BaseModel):
    """A frame ``pick_video_frames`` proposed (decisions 0043, 0044), and whether a photo was
    taken from it."""

    video: str = Field(description="the video's source id")
    number: int | None = Field(description="its number on the picks sheet; None: no frame")
    window_s: list[float] = Field(description="the window of time it was picked from")
    time_s: float | None = None
    share: float | None = Field(default=None, description="share of the frame the mask covers")
    border: float | None = Field(
        default=None,
        description="share of the frame's border the mask covers: above 0, part "
        "of the machine runs off the frame",
    )
    whole: bool = Field(description="the whole machine is in frame")
    reason: str = Field(default="", description="why the window gave no frame")
    image: str | None = Field(default=None, description="the frame, relative to the data folder")
    made_at: datetime
    taken_as: str | None = Field(
        default=None, description="the source id of the photo taken from this frame, if any"
    )
    taken_view: PhotoView | None = Field(default=None, description="that photo's view")


def run_picks(
    ws: Workspace, run_dir: Path, videos: Sequence[Source], photos: Sequence[JobPhoto]
) -> list[ProposedFrame]:
    """Each video's last proposed frames, in the videos' order, each matched to the photo taken
    from the same frame (its ``pts``), if one was."""
    run_dir = Path(run_dir)
    proposed: list[ProposedFrame] = []
    for video in videos:
        path = run_dir / FRAMES_PREVIEW_DIR / f"{video.source_id}{PICKS_SUFFIX}.json"
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
            made_at = datetime.fromisoformat(record["made_at"])
            rows = list(record["picks"])
        except (OSError, ValueError, KeyError, TypeError):
            continue
        for row in rows:
            taken = next(
                (
                    p
                    for p in photos
                    if p.frame is not None
                    and p.frame.video == video.source_id
                    and row.get("pts") is not None
                    and p.frame.pts == row["pts"]
                ),
                None,
            )
            proposed.append(
                ProposedFrame(
                    video=video.source_id,
                    number=row.get("number"),
                    window_s=row["window_s"],
                    time_s=row.get("time_s"),
                    share=row.get("share"),
                    border=row.get("border"),
                    whole=row.get("whole", False),
                    reason=row.get("reason", ""),
                    image=row.get("image"),
                    made_at=made_at,
                    taken_as=taken.source.source_id if taken else None,
                    taken_view=taken.view if taken else None,
                )
            )
    return proposed
