"""Choosing a video's frames by time and sharpness (decision 0042, 3(a)).

Sharpness is the variance of the Laplacian on a grey copy 960 pixels wide: the measure of the
research note's update of 2026-11-25 (``docs/research/2026-11-18-video-input-options.md``), with
OpenCV's default kernel (0 1 0 / 1 -4 1 / 0 1 0), here in numpy. It is relative: it compares the
frames of one clip, not one clip with another. A frame under half the clip's median is counted as
blurred, the note's rough count [INFERENCE].
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import asdict, dataclass

import numpy as np

BLURRED_BELOW = 0.5  # of the clip's median sharpness [INFERENCE: the research note's rough count]
SHARPEST_WITHIN_S = 0.25  # [INFERENCE] at a walking pace, the view moves little in 0.25 s
MAX_TILES = 80  # [INFERENCE] a sheet that can still be read; a longer clip takes a wider step


@dataclass(frozen=True)
class ScanFrame:
    pts: int
    time_s: float
    sharpness: float


@dataclass(frozen=True)
class FrameScan:
    """Every frame of one video with its sharpness, kept in ``<run>/frames/`` so later calls do
    not decode the video again. ``key`` says what it was made from."""

    video_sha256: str
    ffmpeg_version: str
    width: int
    time_base: str  # "1/90000"
    duration_s: float
    frames: tuple[ScanFrame, ...]

    @property
    def key(self) -> dict[str, object]:
        return {"video_sha256": self.video_sha256, "ffmpeg": self.ffmpeg_version, "w": self.width}

    @property
    def median(self) -> float:
        return float(np.median([f.sharpness for f in self.frames])) if self.frames else 0.0

    def share(self, frame: ScanFrame) -> float:
        """The frame's sharpness as a share of the clip's median."""
        median = self.median
        return frame.sharpness / median if median > 0 else 0.0

    def blurred(self, frame: ScanFrame) -> bool:
        return self.share(frame) < BLURRED_BELOW

    def to_json(self) -> dict[str, object]:
        return {**asdict(self), "frames": [[f.pts, f.time_s, f.sharpness] for f in self.frames]}

    @classmethod
    def from_json(cls, data: dict[str, object]) -> FrameScan:
        rows = data["frames"]
        assert isinstance(rows, list)
        return cls(
            video_sha256=str(data["video_sha256"]),
            ffmpeg_version=str(data["ffmpeg_version"]),
            width=int(data["width"]),  # type: ignore[call-overload]
            time_base=str(data["time_base"]),
            duration_s=float(data["duration_s"]),  # type: ignore[arg-type]
            frames=tuple(ScanFrame(int(p), float(t), float(s)) for p, t, s in rows),
        )


@dataclass(frozen=True)
class Pick:
    """The frame taken for a time asked: the sharpest within ``within_s`` of it."""

    asked_s: float
    frame: ScanFrame
    share: float  # of the clip's median sharpness
    blurred: bool
    nearby: int  # frames within the window
    nearby_blurred: int  # of them, how many are blurred


def laplacian_variance(grey: np.ndarray) -> float:
    """The variance of the 4-neighbour Laplacian of an H x W grey image (OpenCV's default
    kernel), over the pixels with all four neighbours."""
    g = np.asarray(grey, np.float32)
    if g.ndim != 2 or g.shape[0] < 3 or g.shape[1] < 3:
        raise ValueError("a grey image at least 3 x 3 is needed")
    lap = g[1:-1, :-2] + g[1:-1, 2:] + g[:-2, 1:-1] + g[2:, 1:-1] - 4.0 * g[1:-1, 1:-1]
    return float(lap.var())


def pick(scan: FrameScan, time_s: float, within_s: float = SHARPEST_WITHIN_S) -> Pick:
    """The sharpest frame within ``within_s`` of ``time_s`` (the nearest frame when 0)."""
    if not scan.frames:
        raise ValueError("the video has no frames")
    if not 0.0 <= time_s <= scan.duration_s + 1e-6:
        raise ValueError(f"{time_s} s is outside the video (0 to {scan.duration_s:.3f} s)")
    if within_s < 0:
        raise ValueError("sharpest_within_s cannot be negative")
    near = [f for f in scan.frames if abs(f.time_s - time_s) <= within_s + 1e-9]
    if not near:
        near = [min(scan.frames, key=lambda f: abs(f.time_s - time_s))]
    best = max(near, key=lambda f: (f.sharpness, -abs(f.time_s - time_s)))
    return Pick(
        asked_s=time_s,
        frame=best,
        share=scan.share(best),
        blurred=scan.blurred(best),
        nearby=len(near),
        nearby_blurred=sum(scan.blurred(f) for f in near),
    )


def tile_times(
    duration_s: float, every_s: float, start_s: float = 0.0, end_s: float | None = None
) -> list[float]:
    """The times a contact sheet shows: from ``start_s`` to ``end_s`` every ``every_s``."""
    if every_s <= 0:
        raise ValueError("every_s must be above 0")
    end = duration_s if end_s is None else min(end_s, duration_s)
    if not 0 <= start_s < end:
        raise ValueError(f"the span {start_s} to {end} s is empty or outside the video")
    count = math.floor((end - start_s) / every_s + 1e-9) + 1
    if count > MAX_TILES:
        raise ValueError(
            f"{count} frames at every {every_s} s is more than a sheet shows ({MAX_TILES}): "
            f"take every {math.ceil((end - start_s) / (MAX_TILES - 1) * 10) / 10} s or more, or "
            "a shorter span"
        )
    return [round(start_s + i * every_s, 6) for i in range(count)]


def picks_for(scan: FrameScan, times: Sequence[float], within_s: float) -> list[Pick]:
    """One pick per time, a frame shown once (two times that pick the same frame keep the
    first)."""
    picks, seen = [], set()
    for t in times:
        chosen = pick(scan, t, within_s)
        if chosen.frame.pts not in seen:
            seen.add(chosen.frame.pts)
            picks.append(chosen)
    return picks


def frame_name(stem: str, time_s: float) -> str:
    """A frame's file name: the clip's stem and the frame's time to the millisecond."""
    return f"{stem}_t{time_s:07.3f}s.png"
