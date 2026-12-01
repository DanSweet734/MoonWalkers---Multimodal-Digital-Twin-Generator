"""A video as a source of photos (decision 0042): sharpness, picking frames, the contact sheet,
and ffmpeg on a tiny clip (skipped without ffmpeg)."""

from __future__ import annotations

import hashlib
import json
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

from moonwalkers.pipelines.b.mesh_tools import read_png, write_png
from moonwalkers.video import (
    FFMPEG_ENV,
    FFmpegError,
    FrameScan,
    ScanFrame,
    find_ffmpeg,
    frame_name,
    laplacian_variance,
    pick,
    preview_frames,
    probe,
    scan_video,
    take_frame,
    tile_times,
)
from moonwalkers.video.ffmpeg import parse_probe, scaled_size
from moonwalkers.video.frames import MAX_TILES, picks_for
from moonwalkers.video.sheet import GLYPH_H, SCALE, Tile, contact_sheet, draw_text, text_width


def a_scan(sharpness: list[float], step: float = 0.1) -> FrameScan:
    return FrameScan(
        video_sha256="a" * 64,
        ffmpeg_version="ffmpeg version test",
        width=48,
        time_base="1/90000",
        duration_s=step * (len(sharpness) - 1),
        frames=tuple(
            ScanFrame(round(i * step * 90000), round(i * step, 6), s)
            for i, s in enumerate(sharpness)
        ),
    )


# ------------------------------------------------------------------------------- sharpness
def test_a_flat_image_has_no_sharpness_and_edges_have_some() -> None:
    flat = np.full((20, 30), 128, np.uint8)
    checks = np.indices((20, 30)).sum(axis=0) % 2 * 255
    assert laplacian_variance(flat) == 0.0
    assert laplacian_variance(checks.astype(np.uint8)) > 1000
    with pytest.raises(ValueError, match="3 x 3"):
        laplacian_variance(np.zeros((2, 5), np.uint8))


def test_blurring_lowers_the_sharpness() -> None:
    rng = np.random.default_rng(0)
    sharp = rng.integers(0, 256, (40, 40)).astype(np.float32)
    blurred = (sharp + np.roll(sharp, 1, 0) + np.roll(sharp, 1, 1) + np.roll(sharp, 1, (0, 1))) / 4
    assert (
        laplacian_variance(blurred.astype(np.uint8))
        < laplacian_variance(sharp.astype(np.uint8)) / 2
    )


# ------------------------------------------------------------------------------- picking
def test_the_sharpest_frame_near_the_time_is_taken() -> None:
    scan = a_scan([10, 10, 50, 10, 30, 10, 10, 2, 10, 10, 10])
    chosen = pick(scan, 0.4, within_s=0.25)  # frames at 0.2 to 0.6 s
    assert chosen.frame.time_s == pytest.approx(0.2)
    assert chosen.nearby == 5
    assert chosen.share == pytest.approx(5.0)  # the median is 10
    assert not chosen.blurred
    near_blur = pick(scan, 0.7, within_s=0.0)
    assert near_blur.frame.time_s == pytest.approx(0.7)
    assert near_blur.blurred and near_blur.nearby_blurred == 1


def test_a_time_outside_the_video_or_a_negative_window_is_refused() -> None:
    scan = a_scan([1, 2, 3])
    with pytest.raises(ValueError, match="outside the video"):
        pick(scan, 5.0)
    with pytest.raises(ValueError, match="negative"):
        pick(scan, 0.1, within_s=-1)


def test_a_sheet_shows_a_frame_every_step_and_each_frame_once() -> None:
    assert tile_times(2.0, 0.5) == [0.0, 0.5, 1.0, 1.5, 2.0]
    assert tile_times(10.0, 1.0, start_s=2.0, end_s=4.5) == [2.0, 3.0, 4.0]
    with pytest.raises(ValueError, match="more than a sheet shows"):
        tile_times(1000.0, 1.0)
    with pytest.raises(ValueError, match="empty"):
        tile_times(10.0, 1.0, start_s=11.0)
    scan = a_scan([1, 1, 9, 1, 1])  # 0 to 0.4 s; the frame at 0.2 s is the sharpest
    assert [p.frame.time_s for p in picks_for(scan, [0.1, 0.2, 0.3], 0.15)] == [0.2]
    assert MAX_TILES >= 30  # a 30 s circle at a frame a second fits


def test_a_scan_is_kept_as_json_and_read_back() -> None:
    scan = a_scan([3.5, 4.25, 5.0])
    again = FrameScan.from_json(json.loads(json.dumps(scan.to_json())))
    assert again == scan
    assert again.key == {"video_sha256": "a" * 64, "ffmpeg": "ffmpeg version test", "w": 48}


def test_a_frame_is_named_by_its_clip_and_time() -> None:
    assert frame_name("20261119_133809", 12.0167) == "20261119_133809_t012.017s.png"


# ------------------------------------------------------------------------------- sheet
def test_labels_are_drawn_and_unknown_characters_refused() -> None:
    image = np.full((30, 200, 3), 255, np.uint8)
    draw_text(image, "#12 3.45s 84% BLUR", 2, 2)
    assert (image == 0).any()
    assert text_width("12") == 2 * 6 * SCALE
    with pytest.raises(ValueError, match="no 'x'"):
        draw_text(image, "x", 0, 0)


def test_a_contact_sheet_lays_out_tiles_and_frames_a_blurred_one() -> None:
    tiles = [Tile(np.full((10, 8, 3), 100, np.uint8), ("#1 0.00s", "100%"))] * 3
    tiles.append(Tile(np.full((10, 8, 3), 100, np.uint8), ("#4 3.00s", "20% BLUR"), True))
    sheet = contact_sheet(tiles, columns=2)
    label_h = 2 * (GLYPH_H + 2) * SCALE + 6
    assert sheet.shape == (2 * (10 + label_h) + 3 * 2, 2 * 8 + 3 * 2, 3)
    red = (sheet == [200, 30, 30]).all(axis=2)
    assert red.any()
    with pytest.raises(ValueError, match="same size"):
        contact_sheet([tiles[0], Tile(np.zeros((5, 5, 3), np.uint8), ())], 2)


def test_the_png_writer_writes_colour(tmp_path: Path) -> None:
    image = np.zeros((3, 4, 3), np.uint8)
    image[1, 2] = [10, 200, 30]
    write_png(tmp_path / "c.png", image)
    assert np.array_equal(read_png(tmp_path / "c.png"), image)


# ------------------------------------------------------------------------------- ffmpeg
def test_a_probe_turns_a_portrait_clip_upright() -> None:
    data = {
        "streams": [
            {
                "codec_name": "h264",
                "width": 3840,
                "height": 2160,
                "time_base": "1/90000",
                "duration": "27.731656",
                "nb_frames": "1661",
                "side_data_list": [{"rotation": -90}],
            }
        ]
    }
    info = parse_probe(data)
    assert (info.width, info.height, info.rotation) == (2160, 3840, -90)
    assert info.time_base == Fraction(1, 90000) and info.frames == 1661
    assert scaled_size(info, 960) == (960, 1706)
    with pytest.raises(FFmpegError, match="no video stream"):
        parse_probe({"streams": []})


def test_a_missing_ffmpeg_says_how_to_get_it(tmp_path: Path) -> None:
    with pytest.raises(FFmpegError, match="winget install Gyan.FFmpeg"):
        find_ffmpeg({FFMPEG_ENV: str(tmp_path / "no-ffmpeg.exe")})


def test_a_clip_is_scanned_and_a_frame_taken_upright_and_the_same_each_time(
    tiny_video: Path, tmp_path: Path
) -> None:
    ff = find_ffmpeg()
    info = probe(ff, tiny_video)
    assert (info.width, info.height) == (48, 64)  # stored 64 x 48, rotated 90 degrees
    sha = hashlib.sha256(tiny_video.read_bytes()).hexdigest()
    cache = tmp_path / "frames" / "clip.scan.json"
    scan = scan_video(ff, tiny_video, sha, cache)
    assert len(scan.frames) == 10
    assert [f.time_s for f in scan.frames] == sorted(f.time_s for f in scan.frames)
    assert cache.is_file() and scan_video(ff, tiny_video, sha, cache) == scan  # kept
    frame = scan.frames[5]
    take_frame(ff, tiny_video, frame, tmp_path / "a.png")
    take_frame(ff, tiny_video, frame, tmp_path / "b.png")
    assert (tmp_path / "a.png").read_bytes() == (tmp_path / "b.png").read_bytes()
    assert read_png(tmp_path / "a.png").shape[:2] == (64, 48)


def test_a_preview_writes_a_labelled_sheet(tiny_video: Path, tmp_path: Path) -> None:
    ff = find_ffmpeg()
    sha = hashlib.sha256(tiny_video.read_bytes()).hexdigest()
    done = preview_frames(ff, tiny_video, sha, tmp_path, "clip", every_s=0.3)
    assert done.sheet.is_file() and len(done.picks) >= 3
    sheet = read_png(done.sheet)
    assert sheet.shape[2] == 3 and sheet.shape[1] > 48 * 3
