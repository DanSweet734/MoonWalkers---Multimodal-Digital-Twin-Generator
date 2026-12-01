"""A run's video and the frames taken from it as photos (decision 0042).

A video is a source of the run's request (``walkthrough_video``, added with ``add_input`` or
uploaded in the dashboard). ``preview_video_frames`` shows its frames on a contact sheet in
``<run>/frames/``; ``add_video_frame`` takes the sharpest frame near a time, files it under the
machine's ``inputs/frames/<clip>/`` with its ``SOURCES.md`` row, and adds it to the request as a
machine photo whose entry says which video and when (``InputPhoto.frame``). From there a frame is
a photo: cut-outs, the generator and the scorer read it as one.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from moonwalkers.contracts.pipeline_result import InputType, Source
from moonwalkers.orchestrator import InputPhoto, JobRequest, PhotoUse, PhotoView, VideoFrame
from moonwalkers.pipelines.b.photos import check_photos
from moonwalkers.pipelines.b.pipeline import GENERATOR_DIR, GENERATOR_RECORD, RunFolderConflict
from moonwalkers.video import (
    SHARPEST_WITHIN_S,
    FFmpeg,
    FramePreview,
    Pick,
    find_ffmpeg,
    frame_name,
    pick,
    preview_frames,
    scan_video,
    take_frame,
)

from .inputs import INPUTS_DIR, SavedPhoto, save_frame
from .runs import Workspace, WorkspaceError, _require_unbuilt, sha256_of

FRAMES_PREVIEW_DIR = "frames"  # in the run folder: sheets and scans, overwritten freely


@dataclass(frozen=True)
class AddedFrame:
    request: JobRequest
    source: Source
    pick: Pick
    saved: SavedPhoto


def run_video(ws: Workspace, run_dir: Path, video_id: str) -> tuple[Source, Path]:
    """The request's video with this source id, and its file, checked against its SHA-256."""
    request = ws.request(run_dir)
    videos = [s for s in request.sources if s.input_type == InputType.WALKTHROUGH_VIDEO]
    video = next((s for s in videos if s.source_id == video_id), None)
    if video is None:
        raise WorkspaceError(
            f"the request has no video {video_id!r} (its videos: "
            f"{[s.source_id for s in videos]}); add it with add_input, input_type "
            "walkthrough_video"
        )
    path = ws.data_file(video.uri)
    if video.sha256 is not None and sha256_of(path) != video.sha256:
        raise WorkspaceError(f"the video {video_id!r} has changed since it was added (SHA-256)")
    return video, path


def preview_video_frames(
    ws: Workspace,
    run_dir: Path,
    video_id: str,
    every_s: float = 1.0,
    start_s: float = 0.0,
    end_s: float | None = None,
    within_s: float = SHARPEST_WITHIN_S,
    ff: FFmpeg | None = None,
) -> FramePreview:
    """``<run>/frames/<video id>.png``: the video's frames every ``every_s``, each the sharpest
    within ``within_s`` of its time, labelled with its number, time and sharpness."""
    video, path = run_video(ws, run_dir, video_id)
    ff = ff or find_ffmpeg()
    sha = video.sha256 or sha256_of(path)
    out = run_dir / FRAMES_PREVIEW_DIR
    return preview_frames(ff, path, sha, out, video_id, every_s, start_s, end_s, within_s)


def add_video_frame(
    ws: Workspace,
    run_dir: Path,
    video_id: str,
    time_s: float,
    view: PhotoView,
    use: PhotoUse | None = None,
    within_s: float = SHARPEST_WITHIN_S,
    source_id: str | None = None,
    ff: FFmpeg | None = None,
) -> AddedFrame:
    """Take the sharpest frame within ``within_s`` of ``time_s``, file it as a photo of the
    machine, and add it to the request with its view and use (decision 0022) and the video and
    time it came from. Refused, before anything is filed, once the run has generated."""
    _require_unbuilt(run_dir)
    if (run_dir / GENERATOR_DIR / GENERATOR_RECORD).is_file():
        raise RunFolderConflict(
            "this run already generated its mesh from its inputs; start a new run to use others"
        )
    video, path = run_video(ws, run_dir, video_id)
    _check_fits(ws.request(run_dir), video, view, use, source_id)  # before anything is filed
    ff = ff or find_ffmpeg()
    sha = video.sha256 or sha256_of(path)
    out = run_dir / FRAMES_PREVIEW_DIR
    scan = scan_video(ff, path, sha, out / f"{video_id}.scan.json")
    chosen = pick(scan, time_s, within_s)
    frame = chosen.frame
    out.mkdir(parents=True, exist_ok=True)
    temporary = out / f".frame-{uuid.uuid4().hex}.png"
    try:
        take_frame(ff, path, frame, temporary)
        machine_dir = run_dir.parent.parent
        clip = PurePosixPath(video.uri).stem
        inputs = machine_dir / INPUTS_DIR
        video_file = (
            path.relative_to(inputs).as_posix() if path.is_relative_to(inputs) else video.uri
        )
        where = f"{frame.time_s:.3f} s (pts {frame.pts}, time base {scan.time_base})"
        taken_from = (
            f"Frame at {where} of {video_file} (SHA-256 {sha}), the sharpest within "
            f"{within_s} s of {time_s:.3f} s; taken by {ff.version}. The video: "
            f"{video.title or video.uri}"
        )
        now = ws.clock()
        saved = save_frame(
            machine_dir,
            temporary,
            clip,
            frame_name(clip, frame.time_s),
            taken_from,
            video.license_note,
            now,
        )
    finally:
        temporary.unlink(missing_ok=True)
    source = Source(
        source_id=source_id or f"src-frame-{saved.sha256[:12]}",
        kind="file",
        input_type=InputType.MACHINE_PHOTO,
        uri=ws.relative(saved.path),
        title=f"Frame at {where} of {video_file} ({video_id}): {video.title or video.uri}",
        sha256=saved.sha256,
        retrieved_at=now,
        license_note=video.license_note,
    )
    photo = InputPhoto.model_validate(
        {
            "view": view,
            "use": use,
            "frame": VideoFrame(
                video=video_id,
                time_s=frame.time_s,
                pts=frame.pts,
                time_base=scan.time_base,
                asked_s=time_s,
            ),
        }
    )
    request = ws.add_input(run_dir, source, photo)
    return AddedFrame(request, source, chosen, saved)


def _check_fits(
    request: JobRequest,
    video: Source,
    view: PhotoView,
    use: PhotoUse | None,
    source_id: str | None,
) -> None:
    """Refuse a frame the run's photos could not take (decision 0022's rules), as add_input
    would, before ffmpeg runs or a file is written."""
    planned_id = source_id or "src-frame-planned"
    if any(s.source_id == planned_id for s in request.sources):
        raise WorkspaceError(f"the request already has a source {planned_id!r}")
    planned = Source(
        source_id=planned_id,
        kind="file",
        input_type=InputType.MACHINE_PHOTO,
        uri="planned",
        retrieved_at=video.retrieved_at,
    )
    photo = InputPhoto.model_validate({"view": view, "use": use})
    check_photos([*request.sources, planned], {**request.photos, planned_id: photo})
