"""A video as a source of photos (decision 0042): its frames scanned for sharpness, shown on a
contact sheet, and chosen frames taken out as PNG files, each traced to the video's SHA-256 and
the frame's own timestamp. ffmpeg runs as a program (``ffmpeg.py``); the rest is numpy."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

from .ffmpeg import (
    FFMPEG_ENV,
    INSTALL_HINT,
    FFmpeg,
    FFmpegError,
    Stamp,
    VideoInfo,
    extract_png,
    find_ffmpeg,
    probe,
    scan,
    thumbnails,
)
from .frames import (
    BLURRED_BELOW,
    SHARPEST_WITHIN_S,
    FrameScan,
    Pick,
    ScanFrame,
    frame_name,
    laplacian_variance,
    pick,
    picks_for,
    tile_times,
)
from .sheet import Tile, contact_sheet

__all__ = [
    "BLURRED_BELOW",
    "FFMPEG_ENV",
    "INSTALL_HINT",
    "SHARPEST_WITHIN_S",
    "FFmpeg",
    "FFmpegError",
    "FramePreview",
    "FrameScan",
    "Pick",
    "ScanFrame",
    "Stamp",
    "Tile",
    "VideoInfo",
    "contact_sheet",
    "extract_png",
    "find_ffmpeg",
    "frame_name",
    "laplacian_variance",
    "load_scan",
    "pick",
    "preview_frames",
    "probe",
    "scan_video",
    "take_frame",
    "thumbnails",
    "tile_times",
]

SHEET_COLUMNS = 10
THUMB_WIDTH = 240


@dataclass(frozen=True)
class FramePreview:
    sheet: Path
    picks: tuple[Pick, ...]  # in the sheet's order: tile n is picks[n - 1]
    scan: FrameScan
    blurred_share: float  # of every frame in the clip
    seconds: float


def scan_video(ff: FFmpeg, video: Path, video_sha256: str, cache: Path | None) -> FrameScan:
    """Every frame's timestamp and sharpness, from ``cache`` when it was made from the same
    video and ffmpeg, else decoded now (seconds for a phone clip) and written there."""
    if cache is not None and cache.is_file():
        try:
            kept = FrameScan.from_json(json.loads(cache.read_text(encoding="utf-8")))
        except (ValueError, KeyError, TypeError, AssertionError):
            kept = None
        if (
            kept is not None
            and kept.video_sha256 == video_sha256
            and kept.ffmpeg_version == ff.version
        ):
            return kept
    info = probe(ff, video)
    found = scan(ff, video, info, laplacian_variance)
    if not found:
        raise FFmpegError(f"{video.name} gave no frames")
    result = FrameScan(
        video_sha256=video_sha256,
        ffmpeg_version=ff.version,
        width=info.width,
        time_base=f"{info.time_base.numerator}/{info.time_base.denominator}",
        duration_s=max(info.duration_s, found[-1][0].time_s),
        frames=tuple(ScanFrame(s.pts, s.time_s, round(v, 3)) for s, v in found),
    )
    if cache is not None:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(result.to_json()), encoding="utf-8", newline="\n")
    return result


def load_scan(cache: Path) -> FrameScan | None:
    try:
        return FrameScan.from_json(json.loads(cache.read_text(encoding="utf-8")))
    except (OSError, ValueError, KeyError, TypeError, AssertionError):
        return None


def preview_frames(
    ff: FFmpeg,
    video: Path,
    video_sha256: str,
    out_dir: Path,
    name: str,
    every_s: float = 1.0,
    start_s: float = 0.0,
    end_s: float | None = None,
    within_s: float = SHARPEST_WITHIN_S,
) -> FramePreview:
    """``<out_dir>/<name>.png``: a frame every ``every_s`` from ``start_s`` to ``end_s``, each
    the sharpest within ``within_s`` of its time (the frame ``take_frame`` would take), labelled
    "#n time s" and its sharpness as a share of the clip's median; blurred frames framed in red.
    The scan is kept as ``<out_dir>/<name>.scan.json``."""
    began = time.monotonic()
    found = scan_video(ff, video, video_sha256, out_dir / f"{name}.scan.json")
    chosen = picks_for(found, tile_times(found.duration_s, every_s, start_s, end_s), within_s)
    info = probe(ff, video)
    images = thumbnails(ff, video, info, [p.frame.pts for p in chosen], THUMB_WIDTH)
    tiles = []
    for n, p in enumerate(chosen, start=1):
        lines = (
            f"#{n} {p.frame.time_s:.2f}s",
            f"{p.share * 100:.0f}%" + (" BLUR" if p.blurred else ""),
        )
        tiles.append(Tile(images[p.frame.pts], lines, flagged=p.blurred))
    sheet = out_dir / f"{name}.png"
    out_dir.mkdir(parents=True, exist_ok=True)
    from moonwalkers.pipelines.b.mesh_tools import write_png  # the backend's PNG writer

    write_png(sheet, contact_sheet(tiles, SHEET_COLUMNS))
    blurred = sum(found.blurred(f) for f in found.frames) / len(found.frames)
    return FramePreview(sheet, tuple(chosen), found, blurred, round(time.monotonic() - began, 1))


def take_frame(ff: FFmpeg, video: Path, frame: ScanFrame, out: Path) -> None:
    """Write the frame, full size and upright, as a PNG at ``out``."""
    extract_png(ff, video, Stamp(frame.pts, frame.time_s), out)
