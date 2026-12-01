"""Picking a video's frames by a SAM 2 track's masks (decision 0043, 6(c)).

A track (``workspace.track``) writes every frame's mask coverage to ``frames.json``: the share of
the frame the machine covers, the frame edges the mask reaches, and the share of the frame's
border (the outer 1%) it covers. A frame whose mask covers none of the border holds the whole
machine; the more border it covers, the more of the machine runs off the frame. The clip's scan
gives each frame's sharpness (decision 0042).

The tracked span is cut into ``count`` equal windows of time, and each window gives one frame:
of its sharp frames, those within ``BORDER_SLACK`` of the window's least border, and of them the
sharpest, then the largest share. A track made before the border was recorded ranks by the
number of edges reached, then the share. On the TM-1's clip (portrait 4K, a machine wider than
the frame) the mask reaches an edge on every frame, so "the whole machine in frame" never
holds and the border is what tells frames apart. It is a coarse measure: of the frames Daniel
chose for v8, those tracked (not prompted) had less border than 55-95% of the frames within
3 s (decision 0043, "Frame picking").

Windows of time stand in for the camera's angle round the machine: the clip has no camera pose,
and a person walking round at an even pace turns about as much in each window [INFERENCE]. A
pick is at least half a window after the one before, so two windows do not give neighbouring
frames. A frame whose share is under ``LOST_BELOW`` is taken for a lost track and never picked.
The picks are proposals: the agent names their views and the person reviews them (decision
0042's update).
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .frames import BLURRED_BELOW, FrameScan

LOST_BELOW = 0.02  # share of the frame [INFERENCE: a cut-out's min_piece; less is a lost track]
DEFAULT_COUNT = 4  # the multi-view model's four views (decision 0022)
BORDER_SLACK = 0.02  # of the border [INFERENCE: frames this close cut off about as much]


@dataclass(frozen=True)
class TrackedFrame:
    """One row of a track's ``frames.json``."""

    pts: int
    time_s: float
    share: float  # of the frame the mask covers
    edges: tuple[str, ...]  # "top", "bottom", "left", "right"
    border: float | None = None  # share of the frame's border covered (tracks made since 6(c))


@dataclass(frozen=True)
class MaskPick:
    """The frame a window gave, or none (``frame`` None, with ``reason``)."""

    window: tuple[float, float]  # seconds
    frame: TrackedFrame | None
    sharpness_share: float  # of the clip's median
    whole: bool  # the mask reaches no edge
    candidates: int  # sharp, tracked frames in the window
    whole_candidates: int  # of them, how many reach no edge
    reason: str = ""


def load_tracked_frames(path: Path) -> list[TrackedFrame]:
    """A track's ``frames.json``, in time order."""
    rows = json.loads(path.read_text(encoding="utf-8"))
    frames = [
        TrackedFrame(
            int(r["pts"]),
            float(r["time_s"]),
            float(r["share"]),
            tuple(r["edges"]),
            float(r["border"]) if r.get("border") is not None else None,
        )
        for r in rows
    ]
    return sorted(frames, key=lambda f: f.time_s)


def pick_by_masks(
    tracked: Sequence[TrackedFrame],
    scan: FrameScan,
    count: int = DEFAULT_COUNT,
    start_s: float | None = None,
    end_s: float | None = None,
) -> list[MaskPick]:
    """One frame per window of the tracked span (see the module's docstring)."""
    if count < 1:
        raise ValueError("count must be at least 1")
    sharpness = {f.pts: scan.share(f) for f in scan.frames}
    rows = [
        f
        for f in tracked
        if (start_s is None or f.time_s >= start_s - 1e-9)
        and (end_s is None or f.time_s <= end_s + 1e-9)
    ]
    if not rows:
        raise ValueError("the track has no frames in the span asked")
    unknown = [f.pts for f in rows if f.pts not in sharpness]
    if unknown:
        raise ValueError(
            f"{len(unknown)} tracked frames are not in the video's scan (first pts {unknown[0]}): "
            "the track and the scan are of different videos"
        )
    first = rows[0].time_s if start_s is None else max(start_s, rows[0].time_s)
    last = rows[-1].time_s if end_s is None else min(end_s, rows[-1].time_s)
    width = (last - first) / count
    picks: list[MaskPick] = []
    previous: float | None = None
    for n in range(count):
        lo = first + n * width
        hi = last if n == count - 1 else first + (n + 1) * width
        inside = [f for f in rows if lo - 1e-9 <= f.time_s <= hi + 1e-9]
        usable = [f for f in inside if f.share >= LOST_BELOW and sharpness[f.pts] >= BLURRED_BELOW]
        whole = [f for f in usable if not f.edges]
        spaced = [f for f in usable if previous is None or f.time_s >= previous + width / 2]
        window = (round(lo, 3), round(hi, 3))
        if not spaced:
            reason = (
                "no frame in the window"
                if not inside
                else "every frame is blurred or the track is lost"
                if not usable
                else "every usable frame is within half a window of the last pick"
            )
            picks.append(MaskPick(window, None, 0.0, False, len(usable), len(whole), reason))
            continue
        best = _best(spaced, sharpness)
        previous = best.time_s
        picks.append(
            MaskPick(
                window,
                best,
                round(sharpness[best.pts], 3),
                not best.edges,
                len(usable),
                len(whole),
            )
        )
    return picks


def _best(frames: Sequence[TrackedFrame], sharpness: dict[int, float]) -> TrackedFrame:
    """The window's pick: the sharpest of the frames within ``BORDER_SLACK`` of its least
    border, then the largest share; by edges and share when the track has no border."""
    if any(f.border is None for f in frames):
        return min(frames, key=lambda f: (len(f.edges), -f.share, -sharpness[f.pts]))
    least = min(f.border for f in frames if f.border is not None)
    close = [f for f in frames if f.border is not None and f.border <= least + BORDER_SLACK]
    return max(close, key=lambda f: (sharpness[f.pts], f.share))
