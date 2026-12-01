"""Saving a photo someone uploads as a machine input, as data/README.md asks (decision 0014).

The photo goes to ``machines/<machine>/inputs/photos/`` and gets a line in that machine's
``inputs/SOURCES.md``: file, where it came from, when it arrived, SHA-256 and license note. A file
is never overwritten. The same photo uploaded again is the file already there, in any folder under
``photos/`` (``photos/manual/`` holds the manual's figures, and photos filed by hand may sit in
folders of their own; the lab's machines plan, tool gap 6); a different photo whose name is taken
gets a number.

A video (decision 0042) is saved the same way under ``inputs/videos/``, streamed to disk rather
than read into memory. A frame taken from a video is saved under ``inputs/frames/<clip>/`` and
listed in its own section of ``SOURCES.md``, with the video, its SHA-256 and the frame's time.
"""

from __future__ import annotations

import hashlib
import itertools
import os
import re
import shutil
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import BinaryIO

# The image types the generator's preparation step reads (Pillow, in the generator environment).
PHOTO_SIGNATURES = ((b"\xff\xd8\xff", ".jpg"), (b"\x89PNG\r\n\x1a\n", ".png"))
INPUTS_DIR = "inputs"
PHOTOS_DIR = "photos"
VIDEOS_DIR = "videos"
FRAMES_DIR = "frames"
# An MP4 or a QuickTime file starts with a box whose type, at bytes 4-8, is "ftyp"; a QuickTime
# brand ("qt  ") is a .mov (ISO/IEC 14496-12's file type box; Apple's QuickTime format).
VIDEO_BRAND_MOV = b"qt  "
FRAMES_HEADING = "## Frames taken from videos (decision 0042)"
FRAMES_TABLE = """

{heading}

| File | Taken from | Taken | SHA-256 | License note |
|---|---|---|---|---|
"""
SOURCES_FILE = "SOURCES.md"
SOURCES_HEADER = """\
# Sources for {machine} inputs

One line per file (data/README.md). These files may be copyrighted by their owners: `data/` is
gitignored and must not be redistributed.

| File | Source URL | Retrieved | SHA-256 | License note |
|---|---|---|---|---|
"""


class UnsupportedPhotoError(ValueError):
    """The upload is not a JPEG or PNG image."""


class UnsupportedVideoError(ValueError):
    """The upload is not an MP4 or MOV video."""


class VideoTooLargeError(UnsupportedVideoError):
    """The upload is larger than the API takes."""


@dataclass(frozen=True)
class SavedPhoto:
    path: Path
    sha256: str
    already_saved: bool  # the same bytes were already in the photos folder (and SOURCES.md)


def photo_suffix(data: bytes) -> str:
    """``.jpg`` or ``.png``, from the file's first bytes rather than its name."""
    for signature, suffix in PHOTO_SIGNATURES:
        if data.startswith(signature):
            return suffix
    raise UnsupportedPhotoError("the photo must be a JPEG or PNG image")


def save_photo(
    machine_dir: Path,
    data: bytes,
    filename: str,
    origin: str,
    license_note: str | None,
    received_at: datetime,
) -> SavedPhoto:
    """Save an uploaded photo under ``machine_dir/inputs/photos/`` and list it in SOURCES.md.

    ``origin`` says where the photo came from (a URL, or who took it and where); ``received_at``
    is when the platform received it.
    """
    suffix = photo_suffix(data)
    sha256 = hashlib.sha256(data).hexdigest()
    photos = Path(machine_dir) / INPUTS_DIR / PHOTOS_DIR
    photos.mkdir(parents=True, exist_ok=True)
    for existing in sorted(photos.rglob("*")):  # every photo folder of the machine
        same_size = existing.is_file() and existing.stat().st_size == len(data)
        if same_size and _sha256(existing) == sha256:
            return SavedPhoto(existing, sha256, already_saved=True)

    # The local date, as in run folder names; it also keeps names like "con" from being devices.
    stem = f"{received_at.astimezone().date().isoformat()}_{safe_stem(filename)}"
    for n in itertools.count(1):
        path = photos / (f"{stem}{suffix}" if n == 1 else f"{stem}-{n}{suffix}")
        try:
            with path.open("xb") as file:  # "x": fails rather than overwrite
                file.write(data)
            break
        except FileExistsError:
            continue
    _add_source_line(
        Path(machine_dir),
        path.relative_to(Path(machine_dir) / INPUTS_DIR).as_posix(),
        origin,
        received_at,
        sha256,
        license_note,
    )
    return SavedPhoto(path, sha256, already_saved=False)


def video_suffix(head: bytes) -> str:
    """``.mp4`` or ``.mov``, from the file's first bytes (its ``ftyp`` box) rather than its name."""
    if len(head) < 12 or head[4:8] != b"ftyp":
        raise UnsupportedVideoError("the video must be an MP4 or MOV file")
    return ".mov" if head[8:12] == VIDEO_BRAND_MOV else ".mp4"


def save_video(
    machine_dir: Path,
    stream: BinaryIO,
    filename: str,
    origin: str,
    license_note: str | None,
    received_at: datetime,
    max_bytes: int,
) -> SavedPhoto:
    """Save an uploaded video under ``machine_dir/inputs/videos/``, streamed to disk in pieces
    and hashed on the way, and list it in SOURCES.md. The same video again is the file already
    there. Larger than ``max_bytes``: refused, and nothing kept."""
    videos = Path(machine_dir) / INPUTS_DIR / VIDEOS_DIR
    videos.mkdir(parents=True, exist_ok=True)
    part = videos / f".upload-{uuid.uuid4().hex}.part"
    digest, size, head = hashlib.sha256(), 0, b""
    try:
        with part.open("xb") as out:
            while chunk := stream.read(1024 * 1024):
                if len(head) < 12:
                    head += chunk[: 12 - len(head)]
                size += len(chunk)
                if size > max_bytes:
                    raise VideoTooLargeError(
                        f"{filename or 'a video'} is larger than {max_bytes} bytes"
                    )
                digest.update(chunk)
                out.write(chunk)
        suffix = video_suffix(head)
        sha256 = digest.hexdigest()
        for existing in sorted(videos.rglob("*")):
            if existing == part or not existing.is_file() or existing.stat().st_size != size:
                continue
            if _sha256(existing) == sha256:
                return SavedPhoto(existing, sha256, already_saved=True)
        stem = f"{received_at.astimezone().date().isoformat()}_{safe_stem(filename)}"
        for n in itertools.count(1):
            path = videos / (f"{stem}{suffix}" if n == 1 else f"{stem}-{n}{suffix}")
            if not path.exists():
                os.replace(part, path)
                break
    finally:
        part.unlink(missing_ok=True)
    _add_source_line(
        Path(machine_dir),
        path.relative_to(Path(machine_dir) / INPUTS_DIR).as_posix(),
        origin,
        received_at,
        sha256,
        license_note,
    )
    return SavedPhoto(path, sha256, already_saved=False)


def save_frame(
    machine_dir: Path,
    frame_png: Path,
    clip: str,
    name: str,
    taken_from: str,
    license_note: str | None,
    taken_at: datetime,
) -> SavedPhoto:
    """File a frame taken from a video (``frame_png``, moved) as
    ``machine_dir/inputs/frames/<clip>/<name>`` and list it in SOURCES.md's frames section:
    ``taken_from`` names the video, its SHA-256, the frame's time and the ffmpeg build. The same
    frame again is the file already there."""
    sha256 = _sha256(frame_png)
    folder = Path(machine_dir) / INPUTS_DIR / FRAMES_DIR / safe_stem(clip)
    folder.mkdir(parents=True, exist_ok=True)
    stem, suffix = Path(name).stem, Path(name).suffix or ".png"
    for n in itertools.count(1):
        path = folder / (f"{stem}{suffix}" if n == 1 else f"{stem}-{n}{suffix}")
        if path.is_file() and _sha256(path) == sha256:
            Path(frame_png).unlink(missing_ok=True)
            return SavedPhoto(path, sha256, already_saved=True)
        if not path.exists():
            shutil.move(str(frame_png), path)
            break
    _add_frame_line(
        Path(machine_dir),
        path.relative_to(Path(machine_dir) / INPUTS_DIR).as_posix(),
        taken_from,
        taken_at,
        sha256,
        license_note,
    )
    return SavedPhoto(path, sha256, already_saved=False)


def safe_stem(filename: str) -> str:
    """The upload's name without folders or extension, in letters, digits, ``.``, ``_``, ``-``."""
    stem = PurePosixPath(filename.replace("\\", "/")).stem
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-._")[:80]
    return cleaned or "photo"


def _add_source_line(
    machine_dir: Path,
    file: str,
    origin: str,
    received_at: datetime,
    sha256: str,
    license_note: str | None,
) -> None:
    when = received_at.astimezone(UTC).strftime("%Y-%m-%d (%H:%M:%S UTC)")
    cells = [
        file,
        origin,
        f"{when}, uploaded through the dashboard",
        sha256,
        license_note or "not given",
    ]
    _write_row(machine_dir, cells, frames=False)


def _add_frame_line(
    machine_dir: Path,
    file: str,
    taken_from: str,
    taken_at: datetime,
    sha256: str,
    license_note: str | None,
) -> None:
    when = taken_at.astimezone(UTC).strftime("%Y-%m-%d (%H:%M:%S UTC)")
    _write_row(machine_dir, [file, taken_from, when, sha256, license_note or "not given"], True)


def _write_row(machine_dir: Path, cells: list[str], frames: bool) -> None:
    sources = machine_dir / INPUTS_DIR / SOURCES_FILE
    text = sources.read_text(encoding="utf-8") if sources.is_file() else ""
    line = "| " + " | ".join(_cell(c) for c in cells) + " |"
    updated = with_row(text, line, machine_dir.name, frames)
    sources.write_text(updated, encoding="utf-8", newline="\n")


def with_row(text: str, line: str, machine: str, frames: bool) -> str:
    """``SOURCES.md``'s text with ``line`` added: an upload's row at the end of the file, or
    before the frames section when there is one; a frame's row at the end of the frames table,
    which is started at the end of the file when missing (decision 0042)."""
    if not text.strip():
        text = SOURCES_HEADER.format(machine=machine)
    lines = text.rstrip("\n").split("\n")
    heading = next((i for i, x in enumerate(lines) if x.strip() == FRAMES_HEADING), None)
    if frames and heading is None:
        lines += FRAMES_TABLE.format(heading=FRAMES_HEADING).rstrip("\n").split("\n")
        heading = next(i for i, x in enumerate(lines) if x.strip() == FRAMES_HEADING)
    if frames:
        assert heading is not None
        at = heading + 1
        while at < len(lines) and not lines[at].startswith("|"):
            at += 1
        while at < len(lines) and lines[at].startswith("|"):
            at += 1
    elif heading is not None:
        at = heading
        while at > 0 and not lines[at - 1].strip():
            at -= 1
    else:
        at = len(lines)
    lines.insert(at, line)
    return "\n".join(lines) + "\n"


def _cell(text: str) -> str:
    """Text that stays inside one Markdown table cell."""
    return " ".join(text.split()).replace("|", "\\|")


def _sha256(path: Path) -> str:
    with Path(path).open("rb") as file:  # streamed: a video is hundreds of MB
        return hashlib.file_digest(file, "sha256").hexdigest()
