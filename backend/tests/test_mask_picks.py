"""Picking a video's frames by a SAM 2 track's masks (decision 0043, 6(c)): one frame per window
of time, by the least border, then the sharpest; lost and blurred frames never picked."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from moonwalkers.video.frames import FrameScan, ScanFrame
from moonwalkers.video.mask_picks import (
    BORDER_SLACK,
    TrackedFrame,
    load_tracked_frames,
    pick_by_masks,
)


def scan_of(sharpness: list[float]) -> FrameScan:
    """A clip of one frame a second (pts = the second), with these sharpness values."""
    return FrameScan(
        video_sha256="v",
        ffmpeg_version="test",
        width=960,
        time_base="1/1",
        duration_s=float(len(sharpness) - 1),
        frames=tuple(ScanFrame(i, float(i), s) for i, s in enumerate(sharpness)),
    )


def frame(t: int, share: float = 0.4, border: float | None = 0.1, *edges: str) -> TrackedFrame:
    return TrackedFrame(t, float(t), share, tuple(edges or (("right",) if border else ())), border)


def test_each_window_gives_its_frame_with_the_least_border() -> None:
    scan = scan_of([1.0] * 8)
    rows = [frame(0, border=0.3), frame(1, border=0.1), frame(2, border=0.2), frame(3, border=0.5)]
    rows += [frame(4, border=0.4), frame(5, border=0.2), frame(6, border=0.0), frame(7, border=0.3)]
    picks = pick_by_masks(rows, scan, count=2)
    assert [p.window for p in picks] == [(0.0, 3.5), (3.5, 7.0)]
    assert [p.frame.time_s for p in picks] == [1.0, 6.0]  # type: ignore[union-attr]
    assert [p.whole for p in picks] == [False, True]
    assert picks[0].candidates == 4 and picks[1].whole_candidates == 1


def test_of_frames_about_as_cut_off_the_sharpest_is_taken() -> None:
    scan = scan_of([1.0, 2.0, 3.0, 1.0])
    near = BORDER_SLACK / 2
    rows = [frame(0, border=0.10), frame(1, border=0.10 + near), frame(2, border=0.2), frame(3)]
    picks = pick_by_masks(rows, scan, count=1)
    # 1 s is within the slack of the least border and sharper; 2 s is sharper still but cut off
    assert picks[0].frame.time_s == 1.0  # type: ignore[union-attr]
    assert picks[0].sharpness_share == pytest.approx(2.0 / 1.5, abs=1e-3)  # of the median


def test_lost_and_blurred_frames_are_never_picked() -> None:
    scan = scan_of([1.0, 0.1, 1.0, 1.0, 1.0, 1.0])
    rows = [frame(0, share=0.01, border=0.0), frame(1, border=0.0), frame(2, border=0.2)]
    rows += [frame(3, share=0.0, border=0.0), frame(4, share=0.01), frame(5, share=0.0)]
    picks = pick_by_masks(rows, scan, count=2)
    assert picks[0].frame.time_s == 2.0  # type: ignore[union-attr]  # 0 s lost, 1 s blurred
    assert picks[1].frame is None
    assert picks[1].reason == "every frame is blurred or the track is lost"


def test_two_windows_do_not_give_neighbouring_frames() -> None:
    scan = scan_of([1.0] * 9)
    rows = [frame(t, border=0.3) for t in range(9)]
    rows[3] = frame(3, border=0.0)  # the end of the first window
    rows[4] = frame(4, border=0.0)  # the start of the second
    picks = pick_by_masks(rows, scan, count=2)  # windows 0-4 and 4-8 s, 4 s wide
    assert picks[0].frame.time_s in (3.0, 4.0)  # type: ignore[union-attr]
    # the second pick is at least half a window (2 s) later than the first
    assert picks[1].frame.time_s >= picks[0].frame.time_s + 2.0  # type: ignore[union-attr]


def test_a_window_with_only_frames_too_near_the_last_pick_says_so() -> None:
    scan = scan_of([1.0, 1.0, 1.0, 1.0, 0.1])
    rows = [frame(0, border=0.3), frame(1, border=0.0), frame(2), frame(3), frame(4)]
    picks = pick_by_masks(rows, scan, count=2, end_s=3.0)  # windows 0-1.5 and 1.5-3 s
    assert picks[0].frame.time_s == 1.0  # type: ignore[union-attr]
    assert picks[1].frame is not None and picks[1].frame.time_s >= 1.75
    # windows 0-1 and 1-2 s: the second holds the first pick (1 s) and a lost frame (2 s)
    rows = [frame(0, border=0.3), frame(1, border=0.0), frame(2, share=0.0), frame(3)]
    picks = pick_by_masks(rows, scan_of([1.0] * 4), count=2, end_s=2.0)
    assert picks[1].frame is None and "half a window" in picks[1].reason


def test_a_track_without_the_border_ranks_by_edges_then_share() -> None:
    scan = scan_of([1.0] * 3)
    rows = [
        TrackedFrame(0, 0.0, 0.6, ("left", "right")),
        TrackedFrame(1, 1.0, 0.3, ("right",)),
        TrackedFrame(2, 2.0, 0.5, ("top",)),
    ]
    assert pick_by_masks(rows, scan, count=1)[0].frame.time_s == 2.0  # type: ignore[union-attr]


def test_the_span_limits_the_windows_and_bad_asks_are_refused() -> None:
    scan = scan_of([1.0] * 6)
    rows = [frame(t, border=0.1 * t) for t in range(6)]
    picks = pick_by_masks(rows, scan, count=1, start_s=2.0, end_s=4.0)
    assert picks[0].window == (2.0, 4.0) and picks[0].frame.time_s == 2.0  # type: ignore[union-attr]
    with pytest.raises(ValueError, match="at least 1"):
        pick_by_masks(rows, scan, count=0)
    with pytest.raises(ValueError, match="no frames in the span"):
        pick_by_masks(rows, scan, start_s=10.0)
    with pytest.raises(ValueError, match="different videos"):
        pick_by_masks([TrackedFrame(99, 1.0, 0.4, ())], scan)


def test_a_tracks_frames_are_read_in_time_order_with_or_without_the_border(tmp_path: Path) -> None:
    path = tmp_path / "frames.json"
    path.write_text(
        json.dumps(
            [
                {"pts": 2, "time_s": 2.0, "share": 0.5, "edges": ["top"], "border": 0.25},
                {"pts": 1, "time_s": 1.0, "share": 0.4, "edges": []},
            ]
        )
    )
    rows = load_tracked_frames(path)
    assert rows == [
        TrackedFrame(1, 1.0, 0.4, (), None),
        TrackedFrame(2, 2.0, 0.5, ("top",), 0.25),
    ]
