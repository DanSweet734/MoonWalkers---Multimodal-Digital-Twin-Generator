"""ffmpeg, called as a program found on the PATH (decision 0042, 5(a)), as the generator is called.

No Python package reads the video: ``ffmpeg`` and ``ffprobe`` run as subprocesses, from
``MOONWALKERS_FFMPEG`` (the ffmpeg executable; ffprobe beside it) when set, else from the PATH.
Every call keeps or sets what matters here:

- ``-autorotate`` is on by default ("automatically insert correct rotate filters",
  ``ffmpeg -h full``), so a portrait phone clip's frames come out upright;
- ``-copyts`` keeps each frame's own timestamp (``pts``, in the stream's time base), so a frame
  found by a scan is taken again exactly by ``select=eq(pts,N)``, seeking or not (measured on
  2026-11-30: the same bytes three times, decision 0042);
- ``-fps_mode passthrough`` passes every decoded frame once: phone clips have a variable rate.
"""

from __future__ import annotations

import collections
import json
import os
import re
import shutil
import subprocess
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

import numpy as np

FFMPEG_ENV = "MOONWALKERS_FFMPEG"
INSTALL_HINT = (
    "ffmpeg reads videos (decision 0042) and is not part of the backend: install it and put it "
    "on the PATH (Windows: winget install Gyan.FFmpeg; macOS: brew install ffmpeg), or set "
    f"{FFMPEG_ENV} to the ffmpeg executable"
)
SCAN_WIDTH = 960  # the research note's sharpness copy (its update of 2026-11-25)
SHOWINFO = re.compile(r"\bn:\s*(\d+)\s+pts:\s*(-?\d+)\s+pts_time:(\S+)")
# [INFERENCE] Generous: a 30 s 4K clip decodes in about 5 s on Daniel's machine (2026-11-30).
TIMEOUT_S = 900.0
SEEK_BEFORE_S = 1.0  # seek this far before a frame, then select it by its timestamp


class FFmpegError(RuntimeError):
    """ffmpeg is missing, or could not read the video."""


@dataclass(frozen=True)
class FFmpeg:
    ffmpeg: Path
    ffprobe: Path
    version: str  # the first line of ``ffmpeg -version``, recorded with every frame


@dataclass(frozen=True)
class VideoInfo:
    width: int  # upright, after the display rotation
    height: int
    duration_s: float
    time_base: Fraction  # of the video stream: a frame's time is pts * time_base
    rotation: int  # the display rotation in degrees (0 when none)
    codec: str
    frames: int | None  # the container's count, when it gives one


@dataclass(frozen=True)
class Stamp:
    pts: int
    time_s: float


def find_ffmpeg(env: Mapping[str, str] | None = None) -> FFmpeg:
    """ffmpeg and ffprobe, from ``MOONWALKERS_FFMPEG`` or the PATH, with ffmpeg's version line."""
    env = os.environ if env is None else env
    given = env.get(FFMPEG_ENV)
    ffprobe: Path | None
    if given:
        ffmpeg = Path(given)
        if not ffmpeg.is_file():
            raise FFmpegError(f"{FFMPEG_ENV} is {given!r}, which is not a file. {INSTALL_HINT}")
        probes = [ffmpeg.with_name("ffprobe" + ffmpeg.suffix), ffmpeg.with_name("ffprobe")]
        ffprobe = next((p for p in probes if p.is_file()), None)
    else:
        found = shutil.which("ffmpeg")
        if found is None:
            raise FFmpegError(f"ffmpeg was not found on the PATH. {INSTALL_HINT}")
        ffmpeg = Path(found)
        probe_path = shutil.which("ffprobe")
        ffprobe = Path(probe_path) if probe_path else None
    if ffprobe is None:
        raise FFmpegError(f"ffprobe was not found beside ffmpeg ({ffmpeg}). {INSTALL_HINT}")
    out = _run([str(ffmpeg), "-hide_banner", "-version"], timeout=60).stdout
    lines = out.decode("utf-8", "replace").splitlines()
    version = lines[0].split(" Copyright")[0].strip() if lines else "unknown"
    return FFmpeg(ffmpeg, ffprobe, version or "unknown")


def probe(ff: FFmpeg, video: Path) -> VideoInfo:
    """The video stream's size (upright), length, time base and rotation."""
    out = _run(
        [
            str(ff.ffprobe),
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            (
                "stream=codec_name,width,height,time_base,duration,nb_frames:"
                "stream_side_data=rotation:format=duration"
            ),
            "-of",
            "json",
            str(video),
        ],
        timeout=120,
    ).stdout
    return parse_probe(json.loads(out or b"{}"), Path(video).name)


def parse_probe(data: Mapping[str, object], name: str = "the video") -> VideoInfo:
    """``probe``'s reading of ffprobe's JSON."""
    streams = data.get("streams") or []
    if not isinstance(streams, list) or not streams:
        raise FFmpegError(f"{name} has no video stream")
    stream = streams[0]
    rotation = 0
    for side in stream.get("side_data_list") or []:
        if "rotation" in side:
            rotation = round(float(side["rotation"]))
    width, height = int(stream["width"]), int(stream["height"])
    if rotation % 180:
        width, height = height, width
    form = data.get("format") or {}
    duration = stream.get("duration") or (form.get("duration") if isinstance(form, dict) else None)
    frames = str(stream.get("nb_frames") or "")
    return VideoInfo(
        width=width,
        height=height,
        duration_s=float(duration) if duration else 0.0,
        time_base=Fraction(str(stream["time_base"])),
        rotation=rotation,
        codec=str(stream.get("codec_name", "unknown")),
        frames=int(frames) if frames.isdigit() else None,
    )


def scaled_size(info: VideoInfo, width: int) -> tuple[int, int]:
    """The upright frame scaled to ``width`` (never up), both sides even, as ffmpeg needs."""
    w = min(width, info.width)
    w -= w % 2
    h = max(2, round(w * info.height / info.width / 2) * 2)
    return w, h


def scan[T](
    ff: FFmpeg,
    video: Path,
    info: VideoInfo,
    measure: Callable[[np.ndarray], T],
    width: int = SCAN_WIDTH,
) -> list[tuple[Stamp, T]]:
    """Every frame of the video in order, with its timestamp and ``measure`` of its grey copy
    ``width`` pixels wide (an H x W uint8 array). Frames are read one at a time."""
    w, h = scaled_size(info, width)
    args = [
        *_head(ff),
        "-copyts",
        "-i",
        str(video),
        "-vf",
        f"scale={w}:{h},format=gray,showinfo",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    return _decode(args, (h, w), lambda frame: measure(frame))


def thumbnails(
    ff: FFmpeg, video: Path, info: VideoInfo, pts: Sequence[int], width: int
) -> dict[int, np.ndarray]:
    """The frames with these timestamps, in colour (H x W x 3), ``width`` pixels wide."""
    if not pts:
        return {}
    w, h = scaled_size(info, width)
    chosen = "+".join(f"eq(pts\\,{p})" for p in sorted(set(pts)))
    args = [
        *_head(ff),
        "-copyts",
        "-i",
        str(video),
        "-vf",
        f"select={chosen},scale={w}:{h},showinfo",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
    got = _decode(args, (h, w, 3), lambda frame: frame.copy())
    return {stamp.pts: image for stamp, image in got}


def extract_png(ff: FFmpeg, video: Path, stamp: Stamp, out: Path) -> None:
    """Write the frame with this timestamp, full size and upright, as a PNG. It seeks a second
    before the frame and selects it by its own timestamp, so the bytes match a frame taken
    without seeking (measured, decision 0042)."""
    seek = max(0.0, stamp.time_s - SEEK_BEFORE_S)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    _run(
        [
            str(ff.ffmpeg),
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-copyts",
            "-ss",
            f"{seek:.6f}",
            "-i",
            str(video),
            "-vf",
            f"select=eq(pts\\,{stamp.pts})",
            "-fps_mode",
            "passthrough",
            "-frames:v",
            "1",
            "-y",
            str(out),
        ],
        timeout=TIMEOUT_S,
    )
    if not out.is_file():
        raise FFmpegError(f"{video.name} has no frame at pts {stamp.pts} ({stamp.time_s:.3f} s)")


def _head(ff: FFmpeg) -> list[str]:
    # showinfo logs at the info level, on stderr
    return [str(ff.ffmpeg), "-nostdin", "-hide_banner", "-nostats", "-loglevel", "info"]


def _decode[T](
    args: Sequence[str], shape: tuple[int, ...], on_frame: Callable[[np.ndarray], T]
) -> list[tuple[Stamp, T]]:
    """Run ffmpeg writing raw frames of ``shape`` to stdout, with ``showinfo`` last in its
    filters; pair each frame with the timestamp showinfo logged for it."""
    size = int(np.prod(shape))
    try:
        proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    except FileNotFoundError as exc:
        raise FFmpegError(f"{args[0]} could not be started. {INSTALL_HINT}") from exc
    stamps: list[Stamp] = []
    tail: collections.deque[str] = collections.deque(maxlen=5)

    def read_log() -> None:
        assert proc.stderr is not None
        for raw in proc.stderr:
            line = raw.decode("utf-8", "replace")
            found = SHOWINFO.search(line) if "showinfo" in line else None
            if found:
                stamps.append(Stamp(int(found[2]), float(found[3])))
            elif line.strip():
                tail.append(line.strip())

    reader = threading.Thread(target=read_log, daemon=True)
    reader.start()
    timer = threading.Timer(TIMEOUT_S, proc.kill)
    timer.start()
    values: list[T] = []
    try:
        assert proc.stdout is not None
        while True:
            buffer = proc.stdout.read(size)
            if len(buffer) < size:
                break
            values.append(on_frame(np.frombuffer(buffer, np.uint8).reshape(shape)))
        proc.wait()
    finally:
        timer.cancel()
        if proc.poll() is None:
            proc.kill()
            proc.wait()
        reader.join(timeout=10)
    if proc.returncode != 0:
        raise FFmpegError(f"ffmpeg failed ({proc.returncode}): {' / '.join(tail)}")
    if len(stamps) != len(values):
        raise FFmpegError(f"ffmpeg gave {len(values)} frames but logged {len(stamps)} timestamps")
    return list(zip(stamps, values, strict=True))


def _run(args: Sequence[str], timeout: float) -> subprocess.CompletedProcess[bytes]:
    try:
        done = subprocess.run(args, capture_output=True, timeout=timeout, check=False)
    except FileNotFoundError as exc:
        raise FFmpegError(f"{args[0]} could not be started. {INSTALL_HINT}") from exc
    except subprocess.TimeoutExpired as exc:
        raise FFmpegError(f"{Path(args[0]).name} took over {timeout:.0f} s") from exc
    if done.returncode != 0:
        tail = done.stderr.decode("utf-8", "replace").strip().splitlines()[-3:]
        raise FFmpegError(f"{Path(args[0]).name} failed: {' / '.join(tail)}")
    return done
