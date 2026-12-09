"""SAM 2 tracking the machine across a run's video (decision 0043).

One prompt on one frame (a SAM box and points, or a photo's finished mask) and SAM 2 follows the
machine through the clip, forward and backward. The track goes in a folder of its own, by default
``<run>/tracks/<video id>_<NNN>/``, never overwritten:

- ``masks/<name>.png``: the mask, full size and upright, of each frame asked for (each of the
  run's photos taken from this video, by its source id, and any time asked, ``t012.017s``);
- ``frames.json``: every tracked frame's share covered and the edges the mask reaches;
- ``sheet.png``: a tile about every second, the mask over the frame (the prompted one in amber);
- ``track.json``: what made it, so a mask fed as a cut-out is traced to the video and the model.

A tracked mask enters a run as a ``mask`` cut-out (decision 0029), so edits may go on top
(decision 0041) and its SHA-256 enters the generator's reuse key as any drawn mask's does.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from moonwalkers.generators.sam2_track import Sam2Config, run_track
from moonwalkers.orchestrator import Cutout, JobRequest
from moonwalkers.video import (
    SHARPEST_WITHIN_S,
    FFmpeg,
    Tile,
    contact_sheet,
    find_ffmpeg,
    pick,
    probe,
    scan_video,
    thumbnails,
)
from moonwalkers.video.frames import FrameScan, ScanFrame
from moonwalkers.video.mask_picks import (
    DEFAULT_COUNT,
    MaskPick,
    load_tracked_frames,
    pick_by_masks,
)

from .runs import Workspace, WorkspaceError, sha256_of
from .status import current_mask
from .video import FRAMES_PREVIEW_DIR, run_video

TRACKS_DIR = "tracks"
TRACK_RECORD = "track.json"
DECODE_WIDTH = 1024  # [INFERENCE] SAM 2 sees 1024 x 1024; the frame is decoded no wider
DEFAULT_MIN_PIECE = 0.02  # a cut-out's default (decision 0029)
PICK_THUMB_WIDTH = 360  # [INFERENCE] a few portrait 4K frames side by side, still readable
PICKS_SUFFIX = "_picks"  # <run>/frames/<video>_picks.png, .json and <video>_picks/pick_<n>.png
PromptKind = Literal["sam", "mask"]


@dataclass(frozen=True)
class Track:
    folder: Path
    record: dict[str, Any]
    sheet: Path

    @property
    def kept(self) -> dict[str, dict[str, Any]]:
        return self.record["kept"]


def time_name(time_s: float) -> str:
    """A kept frame's name when no photo names it: ``t012.017s``, as filed frames are named."""
    return f"t{time_s:07.3f}s"


def next_track_dir(run_dir: Path, video_id: str) -> Path:
    """``<run>/tracks/<video id>_<NNN>``, the next number not taken."""
    base = run_dir / TRACKS_DIR
    taken = {p.name for p in base.glob(f"{video_id}_*")} if base.is_dir() else set()
    n = 1
    while f"{video_id}_{n:03d}" in taken:
        n += 1
    return base / f"{video_id}_{n:03d}"


def frame_by_pts(scan: FrameScan, pts: int) -> ScanFrame:
    found = next((f for f in scan.frames if f.pts == pts), None)
    if found is None:
        raise WorkspaceError(f"the video has no frame at pts {pts}")
    return found


def track_video(
    ws: Workspace,
    run_dir: Path,
    video_id: str,
    config: Sam2Config,
    *,
    from_photo: str | None = None,
    prompt: PromptKind = "sam",
    at_s: float | None = None,
    box: tuple[float, float, float, float] | None = None,
    points: list[dict[str, Any]] | None = None,
    keep_times: list[float] | None = None,
    start_s: float = 0.0,
    end_s: float | None = None,
    compare: Path | None = None,
    out: Path | None = None,
    ff: FFmpeg | None = None,
) -> Track:
    """Track the machine through the video from one prompt; see the module's docstring.

    The prompt is either a photo of the run taken from this video (``from_photo``), with its SAM
    box and points (``prompt`` "sam"; its edits are not a prompt and are left out) or its mask
    from a current cut-out preview (``prompt`` "mask"); or a time (``at_s``, the frame
    ``add_video_frame`` would take there) with ``box`` and ``points`` in fractions of the
    upright frame (decision 0029)."""
    video, path = run_video(ws, run_dir, video_id)
    request = ws.request(run_dir)
    ff = ff or find_ffmpeg()
    sha = video.sha256 or sha256_of(path)
    scan = scan_video(ff, path, sha, run_dir / FRAMES_PREVIEW_DIR / f"{video_id}.scan.json")

    min_piece = DEFAULT_MIN_PIECE
    given: dict[str, Any]
    if from_photo is not None:
        if at_s is not None or box is not None or points:
            raise WorkspaceError("give from_photo, or a time with a box and points; not both")
        photo = request.photos.get(from_photo)
        if photo is None or photo.frame is None or photo.frame.video != video_id:
            raise WorkspaceError(f"{from_photo!r} is not a photo taken from the video {video_id!r}")
        frame = frame_by_pts(scan, photo.frame.pts)
        cutout = photo.cutout
        if cutout is not None:
            min_piece = float(cutout.min_piece)
        if prompt == "mask":
            mask = current_mask(run_dir, from_photo, cutout)
            if mask is None:
                raise WorkspaceError(
                    f"{from_photo!r} has no current cut-out preview: run preview_cutouts first"
                )
            given = {"mask": str(mask.resolve()), "mask_sha256": sha256_of(mask)}
        else:
            if cutout is None or cutout.method != "sam" or cutout.box is None:
                raise WorkspaceError(
                    f"{from_photo!r} has no SAM box to prompt with; give prompt 'mask', or a "
                    "time with a box"
                )
            given = {
                "box": list(cutout.box),
                "points": [p.model_dump(mode="json") for p in cutout.points],
                "edits_left_out": len(cutout.edits),
            }
    else:
        if at_s is None or box is None:
            raise WorkspaceError("give from_photo, or at_s with a box (and points if wanted)")
        if prompt == "mask":
            raise WorkspaceError("a mask prompt comes from a photo: give from_photo")
        frame = pick(scan, at_s, SHARPEST_WITHIN_S).frame
        given = {"box": list(box), "points": list(points or [])}

    keep: dict[str, int] = {
        sid: p.frame.pts
        for sid, p in request.photos.items()
        if p.frame is not None and p.frame.video == video_id
    }
    for t in keep_times or []:
        chosen = pick(scan, t, 0.0).frame  # the nearest frame
        keep[time_name(chosen.time_s)] = chosen.pts
    last = scan.frames[-1].time_s if end_s is None else end_s
    if not start_s <= frame.time_s <= last:
        raise WorkspaceError(
            f"the prompted frame ({frame.time_s:.3f} s) is outside the span {start_s}-{last} s"
        )
    outside = sorted(
        n for n, p in keep.items() if not start_s <= frame_by_pts(scan, p).time_s <= last
    )
    for name in outside:
        del keep[name]

    folder = (out if out is not None else next_track_dir(run_dir, video_id)).resolve()
    if not folder.is_relative_to(ws.data_dir.resolve()):
        raise WorkspaceError(f"{folder} is not inside the data folder {ws.data_dir}")
    if folder.exists() and any(folder.iterdir()):
        raise WorkspaceError(f"{folder} is not empty: a track is never overwritten")
    folder.mkdir(parents=True, exist_ok=True)
    compared = (
        {n: str((compare / f"{n}.png").resolve()) for n in keep if (compare / f"{n}.png").is_file()}
        if compare is not None
        else {}
    )
    info = probe(ff, path)
    job_prompt = {
        "pts": frame.pts,
        "time_s": frame.time_s,
        **{k: v for k, v in given.items() if k in ("box", "points", "mask")},
    }
    job = {
        "ffmpeg": str(ff.ffmpeg),
        "video": str(path.resolve()),
        "size": [info.width, info.height],
        "decode_width": DECODE_WIDTH,
        "prompt": job_prompt,
        "start_s": start_s,
        "end_s": end_s,
        "keep": keep,
        "compare": compared,
        "min_piece": min_piece,
        "sheet_every_s": 1.0,
    }
    model = config.model_record()  # refuses before ffmpeg runs when the weights are missing
    done = run_track(config, job, folder)
    kept = {
        name: {
            "pts": k["pts"],
            "time_s": k["time_s"],
            "mask": ws.relative(Path(k["mask"])),
            "sha256": sha256_of(Path(k["mask"])),
            "kept_share": k["kept_share"],
            "pieces_dropped": k["pieces_dropped"],
            **(
                {"iou": k["iou"], "compared_with": _where(ws, compared[name])} if "iou" in k else {}
            ),
        }
        for name, k in done["kept"].items()
    }
    record = {
        "decision": "0043",
        "made_at": ws.clock().isoformat(),
        "video": {"source_id": video_id, "uri": video.uri, "sha256": sha},
        "prompt": {
            "kind": prompt,
            "from_photo": from_photo,
            "pts": frame.pts,
            "time_s": frame.time_s,
            "time_base": scan.time_base,
            **{k: v for k, v in given.items() if k != "mask"},
            **({"mask": ws.relative(Path(given["mask"]))} if "mask" in given else {}),
        },
        "span_s": [start_s, end_s],
        "left_out_of_span": outside,
        "min_piece": min_piece,
        "decode_size": done["decode_size"],
        "model": model,
        "ffmpeg": ff.version,
        "versions": done.get("versions"),
        "frames_tracked": done["frames_tracked"],
        "seconds": done["seconds"],
        "timings_s": done.get("timings_s"),
        "peak_vram_allocated_gb": done.get("peak_vram_allocated_gb"),
        "device": done.get("device"),
        "kept": kept,
    }
    (folder / TRACK_RECORD).write_text(json.dumps(record, indent=2), encoding="utf-8", newline="\n")
    return Track(folder, record, Path(done["sheet"]))


def use_tracked_masks(ws: Workspace, run_dir: Path, track: Track, photos: list[str]) -> JobRequest:
    """Give each of these photos its tracked mask as its cut-out (decision 0043, 5(a)): a
    ``mask`` cut-out with the track's ``min_piece``; view, use and frame kept. Its edits, if
    any, are dropped with the cut-out they were drawn on: draw again on the tracked mask."""
    request = ws.request(run_dir)
    missing = [p for p in photos if p not in track.kept]
    if missing:
        raise WorkspaceError(
            f"the track has no mask for {missing} (it keeps the run's frames of its video "
            f"taken before it was made: {sorted(track.kept)})"
        )
    for source_id in photos:
        photo = request.photos[source_id]
        cutout = Cutout(
            method="mask", mask=track.kept[source_id]["mask"], min_piece=track.record["min_piece"]
        )
        request = ws.set_photo(run_dir, source_id, photo.model_copy(update={"cutout": cutout}))
    return request


@dataclass(frozen=True)
class FramePicks:
    track: Path  # the track's folder
    picks: list[MaskPick]
    sheet: Path | None  # None when no window gave a frame
    frames_tracked: int


def find_track(run_dir: Path, video_id: str, track: str | None = None) -> Path:
    """The track's folder: ``<run>/tracks/<track>``, or the video's newest when none is named."""
    base = run_dir / TRACKS_DIR
    if track is not None:
        folder = base / track
        if not (folder / TRACK_RECORD).is_file():
            raise WorkspaceError(f"the run has no track {track!r} (in {base})")
        made_from = json.loads((folder / TRACK_RECORD).read_text(encoding="utf-8"))
        if made_from["video"]["source_id"] != video_id:
            raise WorkspaceError(
                f"the track {track!r} is of the video {made_from['video']['source_id']!r}, "
                f"not {video_id!r}"
            )
        return folder
    found = sorted(
        p
        for p in base.glob(f"{video_id}_*")
        if p.name[len(video_id) + 1 :].isdigit() and (p / TRACK_RECORD).is_file()
    )
    if not found:
        raise WorkspaceError(
            f"the run has no track of the video {video_id!r}: make one with track_video_frames "
            "(a box on the frame where the machine stands clearest is enough)"
        )
    return found[-1]


def pick_track_frames(
    ws: Workspace,
    run_dir: Path,
    video_id: str,
    *,
    track: str | None = None,
    count: int = DEFAULT_COUNT,
    start_s: float | None = None,
    end_s: float | None = None,
    ff: FFmpeg | None = None,
) -> FramePicks:
    """Propose ``count`` frames of the video from a track's masks (decision 0043, 6(c);
    ``video.mask_picks``), with a sheet of them in ``<run>/frames/<video id>_picks.png``
    (overwritten freely, as the frame previews are). Each pick is also written on its own,
    ``<video id>_picks/pick_<n>.png``, with a record of them all in ``<video id>_picks.json``,
    for the job's page to show one by one (decision 0044). Nothing is added to the request:
    the picks are taken with ``add_video_frame`` once their views are named and reviewed."""
    folder = find_track(run_dir, video_id, track)
    video, path = run_video(ws, run_dir, video_id)
    ff = ff or find_ffmpeg()
    sha = video.sha256 or sha256_of(path)
    record = json.loads((folder / TRACK_RECORD).read_text(encoding="utf-8"))
    if record["video"]["sha256"] != sha:
        raise WorkspaceError(f"the track {folder.name!r} was made from another copy of the video")
    out = run_dir / FRAMES_PREVIEW_DIR
    scan = scan_video(ff, path, sha, out / f"{video_id}.scan.json")
    tracked = load_tracked_frames(folder / "frames.json")
    try:
        picks = pick_by_masks(tracked, scan, count, start_s, end_s)
    except ValueError as exc:
        raise WorkspaceError(str(exc)) from exc
    chosen = [p for p in picks if p.frame is not None]
    sheet = None
    singles = out / f"{video_id}{PICKS_SUFFIX}"
    for old in singles.glob("pick_*.png"):
        old.unlink()  # an earlier call's picks
    images: dict[int, Any] = {}
    if chosen:
        info = probe(ff, path)
        images = thumbnails(ff, path, info, [p.frame.pts for p in chosen], PICK_THUMB_WIDTH)  # type: ignore[union-attr]
        tiles = []
        for n, p in enumerate(chosen, start=1):
            f = p.frame
            assert f is not None
            border = "" if f.border is None else f" B{f.border * 100:.0f}%"
            lines = (f"#{n} {f.time_s:.2f}s", f"{f.share * 100:.0f}%{border}")
            tiles.append(Tile(images[f.pts], lines))
        sheet = out / f"{video_id}_picks.png"
        out.mkdir(parents=True, exist_ok=True)
        from moonwalkers.pipelines.b.mesh_tools import write_png  # the backend's PNG writer

        write_png(sheet, contact_sheet(tiles, len(tiles)))
        singles.mkdir(parents=True, exist_ok=True)
        for n, p in enumerate(chosen, start=1):
            write_png(singles / f"pick_{n}.png", images[p.frame.pts])  # type: ignore[union-attr]
    _write_picks_record(ws, out / f"{video_id}{PICKS_SUFFIX}.json", folder, picks, singles)
    return FramePicks(folder, picks, sheet, len(tracked))


def _write_picks_record(
    ws: Workspace, path: Path, track: Path, picks: list[MaskPick], singles: Path
) -> None:
    """The picks for the job's page (decision 0044): each with its number on the sheet, its
    time and frame, and its own image; a window that gave no frame keeps its reason."""
    rows, n = [], 0
    for p in picks:
        f = p.frame
        row: dict[str, Any] = {"window_s": list(p.window), "whole": p.whole, "reason": p.reason}
        if f is not None:
            n += 1
            row |= {
                "number": n,
                "time_s": f.time_s,
                "pts": f.pts,
                "share": f.share,
                "border": f.border,
                "sharpness_share": p.sharpness_share,
                "image": ws.relative(singles / f"pick_{n}.png"),
            }
        rows.append(row)
    record = {
        "decision": "0044",
        "made_at": ws.clock().isoformat(),
        "track": track.name,
        "picks": rows,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def _where(ws: Workspace, path: str) -> str:
    """A path relative to the data folder when inside it, else as given."""
    full = Path(path).resolve()
    return ws.relative(full) if full.is_relative_to(ws.data_dir.resolve()) else full.as_posix()
