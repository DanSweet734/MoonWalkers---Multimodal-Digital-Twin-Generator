"""A run's video and the frames taken from it as photos (decision 0042): the request's record,
the files and SOURCES.md rows, Pipeline B's plan and the job's status."""

from __future__ import annotations

import io
import shutil
from datetime import datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from moonwalkers.contracts.pipeline_result import InputType, Source
from moonwalkers.orchestrator import InputPhoto, JobRequest, VideoFrame
from moonwalkers.pipelines.b.photos import (
    PhotoPlanError,
    check_photos,
    frame_citations,
    photo_issues,
)
from moonwalkers.pipelines.b.pipeline import GENERATOR_DIR, GENERATOR_RECORD, RunFolderConflict
from moonwalkers.workspace import (
    UnsupportedVideoError,
    VideoTooLargeError,
    Workspace,
    WorkspaceError,
    run_status,
    save_video,
    video_suffix,
)
from moonwalkers.workspace.inputs import FRAMES_HEADING, with_row
from moonwalkers.workspace.video import add_video_frame, preview_video_frames

FTYP_MP4 = b"\x00\x00\x00\x20ftypisom\x00\x00\x02\x00"
FTYP_MOV = b"\x00\x00\x00\x14ftypqt  \x00\x00\x00\x00"


def a_video(source_id: str = "src-video", uri: str = "machines/m/inputs/videos/c.mp4") -> Source:
    return Source(
        source_id=source_id,
        kind="file",
        input_type=InputType.WALKTHROUGH_VIDEO,
        uri=uri,
        title="A circle round the machine",
        retrieved_at=datetime(2026, 11, 19),
    )


def a_photo(source_id: str) -> Source:
    return Source(
        source_id=source_id,
        kind="file",
        input_type=InputType.MACHINE_PHOTO,
        uri=f"machines/m/inputs/frames/c/{source_id}.png",
        retrieved_at=datetime(2026, 11, 30),
    )


FRAME = VideoFrame(video="src-video", time_s=12.017, pts=1081530, time_base="1/90000", asked_s=12)


# ------------------------------------------------------------------------- the request's record
def test_a_frame_must_come_from_a_video_of_the_same_request() -> None:
    photo = InputPhoto(view="front", use="generator", frame=FRAME)
    ok = JobRequest(job_id="j", sources=[a_video(), a_photo("f1")], photos={"f1": photo})
    assert ok.photos["f1"].frame == FRAME
    with pytest.raises(ValidationError, match="not a video among the request's sources"):
        JobRequest(job_id="j", sources=[a_photo("f1")], photos={"f1": photo})


def test_a_photo_not_from_a_video_is_written_as_before() -> None:
    assert InputPhoto(view="front", use="generator").model_dump() == {
        "view": "front",
        "use": "generator",
    }
    with pytest.raises(ValidationError):
        VideoFrame(video="v", time_s=1, pts=1, time_base="0/90000")


def test_the_plan_cites_each_fed_frames_video_at_its_time() -> None:
    sources = [a_video(), a_photo("f1"), a_photo("f2"), a_photo("f3")]
    photos = {
        "f1": InputPhoto(view="front_operator_left", use="generator", frame=FRAME),
        "f2": InputPhoto(view="front_operator_right", use="generator"),
        "f3": InputPhoto(view="detail", use="evidence", frame=FRAME),
    }
    plan = check_photos(sources, photos)
    assert plan is not None and [v.source_id for v in plan.videos] == ["src-video"]
    cited = frame_citations(plan)
    assert [(c.source_id, c.locator) for c in cited] == [("src-video", "frame at 12.017 s")]
    messages = " ".join(i.message for i in photo_issues(plan))
    assert "f1 = src-video at 12.017 s (pts 1081530" in messages
    assert plan.record()["videos"] == ["src-video"]
    assert plan.record()["fed"][0]["frame"]["pts"] == 1081530  # type: ignore[index]
    with pytest.raises(PhotoPlanError, match="not a video among"):
        check_photos(sources[1:], photos)


# ------------------------------------------------------------------------- SOURCES.md
def test_frames_get_their_own_section_and_uploads_stay_above_it() -> None:
    text = (
        "# Sources\n\n| File | A | B | C | D |\n|---|---|---|---|---|\n"
        "| photos/a.jpg | x | y | z | w |\n"
    )
    text = with_row(text, "| frames/c/f1.png | v | t | s | l |", "m", frames=True)
    assert FRAMES_HEADING in text
    text = with_row(text, "| photos/b.jpg | x | y | z | w |", "m", frames=False)
    text = with_row(text, "| frames/c/f2.png | v | t | s | l |", "m", frames=True)
    lines = text.splitlines()
    heading = lines.index(FRAMES_HEADING)
    assert lines.index("| photos/b.jpg | x | y | z | w |") < heading
    assert lines[-2:] == [
        "| frames/c/f1.png | v | t | s | l |",
        "| frames/c/f2.png | v | t | s | l |",
    ]
    assert with_row("", "| a |", "m", frames=False).startswith("# Sources for m inputs")


# ------------------------------------------------------------------------- saving a video
def test_a_video_is_streamed_to_disk_kept_once_and_refused_when_too_large(tmp_path: Path) -> None:
    machine = tmp_path / "machines" / "m"
    when = datetime(2026, 11, 30, 12)
    data = FTYP_MP4 + b"\x00" * 3000
    first = save_video(machine, io.BytesIO(data), "circle.MP4", "Daniel", None, when, 10_000)
    assert first.path.name.endswith("_circle.mp4") and first.path.read_bytes() == data
    again = save_video(machine, io.BytesIO(data), "other.mp4", "Daniel", None, when, 10_000)
    assert again.already_saved and again.path == first.path
    with pytest.raises(VideoTooLargeError, match="larger than"):
        save_video(machine, io.BytesIO(data + b"x" * 10_000), "big.mp4", "D", None, when, 10_000)
    with pytest.raises(UnsupportedVideoError, match="MP4 or MOV"):
        save_video(machine, io.BytesIO(b"not a video at all"), "x.mp4", "D", None, when, 10_000)
    assert sorted(p.name for p in (machine / "inputs" / "videos").iterdir()) == [first.path.name]
    assert video_suffix(FTYP_MOV) == ".mov"
    sources = (machine / "inputs" / "SOURCES.md").read_text(encoding="utf-8")
    assert sources.count("videos/") == 1


# ------------------------------------------------------------------------- frames into a run
@pytest.fixture
def video_run(photo_run, clock, tiny_video: Path) -> tuple[Workspace, Path]:
    ws = Workspace(photo_run.data_dir, clock)
    run_dir = ws.start_run("MoonWalkers", "Test Indexer")
    machine = run_dir.parent.parent
    target = machine / "inputs" / "videos" / "circle.mp4"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(tiny_video, target)
    ws.add_input(
        run_dir,
        Source(
            source_id="src-video",
            kind="file",
            input_type=InputType.WALKTHROUGH_VIDEO,
            uri=ws.relative(target),
            title="Filmed for the test",
            sha256=__import__("hashlib").sha256(target.read_bytes()).hexdigest(),
            retrieved_at=clock(),
            license_note="the team's own",
        ),
    )
    return ws, run_dir


def test_a_videos_frames_are_shown_then_taken_as_photos(video_run) -> None:
    ws, run_dir = video_run
    assert run_status(ws, run_dir).stage == "waiting_for_agent"  # type: ignore[union-attr]
    sheet = preview_video_frames(ws, run_dir, "src-video", every_s=0.5)
    assert sheet.sheet == run_dir / "frames" / "src-video.png" and sheet.sheet.is_file()

    first = add_video_frame(ws, run_dir, "src-video", 0.3, "front_operator_left")
    second = add_video_frame(ws, run_dir, "src-video", 0.8, "front_operator_right")
    machine = run_dir.parent.parent
    assert first.saved.path.parent == machine / "inputs" / "frames" / "circle"
    assert first.saved.path.name.startswith("circle_t000.")
    entry = second.request.photos[second.source.source_id]
    assert entry.frame is not None and entry.frame.video == "src-video"
    assert entry.frame.asked_s == 0.8 and abs(entry.frame.time_s - 0.8) <= 0.25
    assert second.source.license_note == "the team's own"
    sources = (machine / "inputs" / "SOURCES.md").read_text(encoding="utf-8")
    assert FRAMES_HEADING in sources and "SHA-256" in sources and "ffmpeg version" in sources
    assert sources.count("frames/circle/") == 2

    status = run_status(ws, run_dir)
    assert status is not None and [v.source_id for v in status.videos] == ["src-video"]
    assert sum(p.frame is not None for p in status.photos) == 2
    assert "1 video(s), 2 frame(s) taken" in (status.steps[0].detail or "")

    # set_photo keeps the frame's record when it changes the view or cut-out
    changed = ws.set_photo(
        run_dir, first.source.source_id, InputPhoto(view="front_operator_left", use="evidence")
    )
    assert (
        changed.photos[first.source.source_id].frame
        == first.request.photos[first.source.source_id].frame
    )


def test_a_frame_the_run_cannot_take_is_refused_before_anything_is_filed(video_run) -> None:
    ws, run_dir = video_run
    add_video_frame(ws, run_dir, "src-video", 0.2, "front")
    frames = run_dir.parent.parent / "inputs" / "frames"
    before = sorted(frames.rglob("*.png"))
    with pytest.raises(PhotoPlanError, match="both show 'front'"):
        add_video_frame(ws, run_dir, "src-video", 0.7, "front")
    with pytest.raises(PhotoPlanError, match="mix sides and corners"):
        add_video_frame(ws, run_dir, "src-video", 0.7, "back_operator_left")
    with pytest.raises(WorkspaceError, match="no video 'src-other'"):
        add_video_frame(ws, run_dir, "src-other", 0.7, "back")
    with pytest.raises(ValueError, match="outside the video"):
        add_video_frame(ws, run_dir, "src-video", 9.0, "back")
    assert sorted(frames.rglob("*.png")) == before
    (run_dir / GENERATOR_DIR).mkdir()
    (run_dir / GENERATOR_DIR / GENERATOR_RECORD).write_text("{}", encoding="utf-8")
    with pytest.raises(RunFolderConflict, match="already generated"):
        add_video_frame(ws, run_dir, "src-video", 0.7, "back")
