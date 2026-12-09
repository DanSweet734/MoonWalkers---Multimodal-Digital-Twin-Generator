"""SAM 2 tracking the machine across a run's video (decision 0043): the job's pure helpers, its
frame reader, the weights' record, and the workspace's track folder and its refusals. The model
itself runs only on Daniel's machine (the measure in the video plan, Phase 4)."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pytest

from moonwalkers.contracts.pipeline_result import InputType, Source
from moonwalkers.generators.base import GeneratorError
from moonwalkers.generators.sam2_track import DEFAULT_SCRIPT, Sam2Config, run_track
from moonwalkers.orchestrator import Cutout
from moonwalkers.workspace import Workspace, WorkspaceError
from moonwalkers.workspace import track as track_module
from moonwalkers.workspace.track import (
    next_track_dir,
    pick_track_frames,
    time_name,
    track_video,
    use_tracked_masks,
)
from moonwalkers.workspace.video import add_video_frame

FAKE_JOB = Path(__file__).parent / "fixtures" / "fake_track_job.py"
SAM = {"method": "sam", "box": [0.1, 0.1, 0.9, 0.9], "points": [{"x": 0.5, "y": 0.5, "keep": True}]}


def job_script() -> Any:
    """The track job, imported for its pure helpers (torch, transformers and Pillow are imported
    only inside the functions that need them)."""
    spec = importlib.util.spec_from_file_location("sam2_track_job", DEFAULT_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ------------------------------------------------------------------------- the job's helpers
def test_the_prompt_is_given_in_pixels_of_the_frame() -> None:
    job = job_script()
    prompt = {"box": [0.1, 0.2, 0.9, 0.8], "points": [{"x": 0.5, "y": 0.25, "keep": False}]}
    given = job.prompt_pixels(prompt, (200, 400))
    assert given["input_boxes"] == [[[20.0, 80.0, 180.0, 320.0]]]
    assert given["input_points"] == [[[[100.0, 100.0]]]]
    assert given["input_labels"] == [[[0]]]
    assert "input_points" not in job.prompt_pixels({"box": [0, 0, 1, 1]}, (10, 10))
    with pytest.raises(ValueError, match="a box or at least one point"):
        job.prompt_pixels({}, (10, 10))


def test_the_backward_pass_is_decoded_in_chunks_newest_first() -> None:
    job = job_script()
    assert job.backward_chunks(5.0, 0.0, 2.0) == [(3.0, 5.0), (1.0, 3.0), (0.0, 1.0)]
    assert job.backward_chunks(1.0, 1.0) == []
    with pytest.raises(ValueError):
        job.backward_chunks(5.0, 0.0, 0.0)


def test_coverage_says_how_much_of_the_frame_and_which_edges() -> None:
    job = job_script()
    mask = np.zeros((100, 50), dtype=bool)
    mask[20:80, 10:40] = True
    assert job.coverage(mask) == {"share": 0.36, "edges": [], "border": 0.0}
    mask[20:80, 0:5] = True  # reaches the left side
    mask[99, 20] = True  # and the bottom
    found = job.coverage(mask)
    assert found["edges"] == ["bottom", "left"]
    # the border is 1 pixel wide (1% of 100 and of 50): 100 + 100 + 48 + 48 pixels; the mask
    # covers 60 of the left column and 1 of the bottom row
    assert found["border"] == round(61 / 296, 4)


def test_pruning_drops_only_what_the_model_will_not_read_again() -> None:
    job = job_script()
    session = SimpleNamespace(
        processed_frames={i: f"pixels {i}" for i in range(30)},
        output_dict_per_obj={
            0: {
                "cond_frame_outputs": {0: "the prompt"},
                "non_cond_frame_outputs": {i: f"out {i}" for i in range(1, 30)},
            }
        },
    )
    job.prune_session(session, 29, 17)
    assert list(session.processed_frames) == [29]
    assert min(session.output_dict_per_obj[0]["non_cond_frame_outputs"]) == 12
    assert session.output_dict_per_obj[0]["cond_frame_outputs"] == {0: "the prompt"}


def test_frames_are_decoded_upright_in_order_with_their_timestamps(tiny_video: Path) -> None:
    job = job_script()
    ffmpeg = shutil.which("ffmpeg")
    assert ffmpeg is not None
    frames = list(job.decode(ffmpeg, str(tiny_video), (48, 64), 0.0))
    assert len(frames) == 10
    assert all(rgb.shape == (64, 48, 3) for _, _, rgb in frames)
    times = [t for _, t, _ in frames]
    assert times == sorted(times)
    later = list(job.decode(ffmpeg, str(tiny_video), (48, 64), 0.5))
    assert [p for p, _, _ in later] == [p for p, t, _ in frames if t >= 0.5 - 1e-6]


# ---------------------------------------------------------------------------- the weights
def test_the_weights_and_their_record_are_found_in_the_generator_folder(tmp_path: Path) -> None:
    config = Sam2Config.under(tmp_path)
    assert config.model_dir == tmp_path / "models" / "facebook" / "sam2.1-hiera-large"
    assert config.python.parent.parent == tmp_path / "hunyuan3d-2" / ".venv"
    with pytest.raises(GeneratorError, match="SAM 2's weights are not at"):
        config.model_record()
    config.model_dir.mkdir(parents=True)
    (config.model_dir / "model.safetensors").write_bytes(b"w")
    assert config.model_record()["revision"] is None
    (config.model_dir / "DOWNLOAD.json").write_text(
        json.dumps(
            {
                "repo": "facebook/sam2.1-hiera-large",
                "revision": "abc",
                "files": {"model.safetensors": {"sha256": "f00"}},
            }
        )
    )
    assert config.model_record() == {
        "repo": "facebook/sam2.1-hiera-large",
        "revision": "abc",
        "weights_sha256": "f00",
    }


# -------------------------------------------------------------------------- a run's track
@pytest.fixture
def video_run(photo_run, clock, tiny_video: Path) -> tuple[Workspace, Path]:
    ws = Workspace(photo_run.data_dir, clock)
    run_dir = ws.start_run("MoonWalkers", "Test Indexer")
    target = run_dir.parent.parent / "inputs" / "videos" / "circle.mp4"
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
            sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
            retrieved_at=clock(),
        ),
    )
    return ws, run_dir


@pytest.fixture
def fake_sam2(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Sam2Config:
    model_dir = tmp_path / "weights"
    model_dir.mkdir()
    (model_dir / "model.safetensors").write_bytes(b"w")
    monkeypatch.setattr(
        track_module,
        "run_track",
        lambda config, job, out: run_track(config, job, out, script=FAKE_JOB),
    )
    return Sam2Config(python=Path(sys.executable), model_dir=model_dir, timeout_s=60)


def test_a_track_from_a_time_and_a_box_is_filed_with_its_record(video_run, fake_sam2) -> None:
    ws, run_dir = video_run
    taken = add_video_frame(ws, run_dir, "src-video", 0.8, "front")
    sid = taken.source.source_id
    compare = run_dir / "drawn"
    compare.mkdir()
    (compare / f"{sid}.png").write_bytes(b"drawn")
    done = track_video(
        ws,
        run_dir,
        "src-video",
        fake_sam2,
        at_s=0.3,
        box=(0.1, 0.1, 0.9, 0.9),
        keep_times=[0.5],
        compare=compare,
    )
    assert done.folder == (run_dir / "tracks" / "src-video_001").resolve()
    seen = json.loads((done.folder / "job_seen.json").read_text())
    assert seen["size"] == [48, 64]  # upright
    assert seen["prompt"]["box"] == [0.1, 0.1, 0.9, 0.9] and seen["min_piece"] == 0.02
    assert set(seen["keep"]) == {sid, "t000.500s"}
    record = json.loads((done.folder / "track.json").read_text())
    assert record == done.record
    assert record["prompt"]["kind"] == "sam" and record["prompt"]["time_base"]
    assert record["video"]["sha256"] == ws.request(run_dir).sources[0].sha256
    kept = record["kept"][sid]
    assert kept["mask"] == ws.relative(done.folder / "masks" / f"{sid}.png")
    assert kept["sha256"] == hashlib.sha256(f"mask {sid}".encode()).hexdigest()
    assert kept["iou"] == 0.9 and kept["compared_with"].endswith(f"drawn/{sid}.png")
    assert "iou" not in record["kept"]["t000.500s"]
    # a second track never overwrites the first
    again = track_video(ws, run_dir, "src-video", fake_sam2, at_s=0.3, box=(0, 0, 1, 1))
    assert again.folder.name == "src-video_002"
    assert next_track_dir(run_dir, "src-video").name == "src-video_003"


def test_a_track_from_a_photo_uses_its_box_or_its_current_mask(video_run, fake_sam2) -> None:
    ws, run_dir = video_run
    sid = add_video_frame(ws, run_dir, "src-video", 0.5, "front").source.source_id
    photo = ws.request(run_dir).photos[sid]
    cutout = Cutout.model_validate(
        {**SAM, "min_piece": 0.1, "edits": [{"op": "add", "points": [[0, 0], [1, 0], [1, 1]]}]}
    )
    ws.set_photo(run_dir, sid, photo.model_copy(update={"cutout": cutout}))

    by_box = track_video(ws, run_dir, "src-video", fake_sam2, from_photo=sid)
    assert by_box.record["prompt"]["box"] == SAM["box"]
    assert by_box.record["prompt"]["edits_left_out"] == 1
    assert by_box.record["min_piece"] == 0.1
    assert by_box.record["prompt"]["pts"] == photo.frame.pts  # type: ignore[union-attr]

    with pytest.raises(WorkspaceError, match="no current cut-out preview"):
        track_video(ws, run_dir, "src-video", fake_sam2, from_photo=sid, prompt="mask")
    previews = run_dir / "cutouts"
    (previews / "masks").mkdir(parents=True)
    (previews / "masks" / f"{sid}.png").write_bytes(b"previewed")
    (previews / "job.json").write_text(
        json.dumps({"images": {sid: "x"}, "cutouts": {sid: cutout.model_dump(mode="json")}})
    )
    by_mask = track_video(ws, run_dir, "src-video", fake_sam2, from_photo=sid, prompt="mask")
    assert by_mask.record["prompt"]["mask"] == ws.relative(previews / "masks" / f"{sid}.png")
    assert by_mask.record["prompt"]["mask_sha256"] == hashlib.sha256(b"previewed").hexdigest()
    assert "box" not in by_mask.record["prompt"]


def test_a_track_is_refused_when_its_prompt_or_folder_cannot_be_used(
    video_run, fake_sam2, tmp_path: Path
) -> None:
    ws, run_dir = video_run
    sid = add_video_frame(ws, run_dir, "src-video", 0.5, "front").source.source_id
    refusals = [
        ({"from_photo": sid}, "no SAM box"),  # a frame with no cut-out
        ({"from_photo": "src-nothing"}, "not a photo taken from the video"),
        ({"from_photo": sid, "at_s": 0.2}, "not both"),
        ({"at_s": 0.2}, "with a box"),
        ({"at_s": 0.2, "box": (0, 0, 1, 1), "prompt": "mask"}, "comes from a photo"),
        ({"at_s": 0.2, "box": (0, 0, 1, 1), "out": tmp_path / "elsewhere"}, "not inside"),
        ({"at_s": 0.9, "box": (0, 0, 1, 1), "end_s": 0.5}, "outside the span"),
    ]
    for kwargs, message in refusals:
        with pytest.raises(WorkspaceError, match=message):
            track_video(ws, run_dir, "src-video", fake_sam2, **kwargs)
    full = run_dir / "tracks" / "mine"
    full.mkdir(parents=True)
    (full / "x").write_text("x")
    with pytest.raises(WorkspaceError, match="never overwritten"):
        track_video(ws, run_dir, "src-video", fake_sam2, at_s=0.2, box=(0, 0, 1, 1), out=full)
    with pytest.raises(WorkspaceError, match="no video"):
        track_video(ws, run_dir, "src-other", fake_sam2, at_s=0.2, box=(0, 0, 1, 1))
    missing = Sam2Config(python=Path(sys.executable), model_dir=tmp_path / "none")
    with pytest.raises(GeneratorError, match="weights are not at"):
        track_video(ws, run_dir, "src-video", missing, at_s=0.2, box=(0, 0, 1, 1))


def test_a_kept_frame_outside_the_span_is_left_out_and_said(video_run, fake_sam2) -> None:
    ws, run_dir = video_run
    late = add_video_frame(ws, run_dir, "src-video", 0.9, "front").source.source_id
    done = track_video(ws, run_dir, "src-video", fake_sam2, at_s=0.2, box=(0, 0, 1, 1), end_s=0.5)
    assert done.record["left_out_of_span"] == [late] and late not in done.kept
    assert time_name(12.017) == "t012.017s"


def test_a_failed_track_is_reported(video_run, fake_sam2, monkeypatch) -> None:
    ws, run_dir = video_run
    real_pick = track_module.pick

    def pick_666(scan, t, within):
        chosen = real_pick(scan, t, within)
        return SimpleNamespace(frame=SimpleNamespace(pts=666, time_s=chosen.frame.time_s))

    monkeypatch.setattr(track_module, "pick", pick_666)
    with pytest.raises(GeneratorError, match="simulated"):
        track_video(ws, run_dir, "src-video", fake_sam2, at_s=0.2, box=(0, 0, 1, 1))


# ------------------------------------------------------------------ tracked masks as cut-outs
def test_tracked_masks_become_the_photos_cut_outs(video_run, fake_sam2) -> None:
    ws, run_dir = video_run
    first = add_video_frame(ws, run_dir, "src-video", 0.2, "front_operator_left")
    second = add_video_frame(ws, run_dir, "src-video", 0.8, "front_operator_right")
    a, b = first.source.source_id, second.source.source_id
    done = track_video(ws, run_dir, "src-video", fake_sam2, at_s=0.5, box=(0, 0, 1, 1))
    request = use_tracked_masks(ws, run_dir, done, [b])
    cutout = request.photos[b].cutout
    assert cutout is not None and cutout.method == "mask"
    assert cutout.mask == done.kept[b]["mask"] and cutout.min_piece == 0.02
    assert request.photos[b].frame == second.request.photos[b].frame  # the frame's record kept
    assert request.photos[a].cutout is None
    with pytest.raises(WorkspaceError, match="no mask for"):
        use_tracked_masks(ws, run_dir, done, ["src-later"])


# ------------------------------------------------------------- frames picked by a track
def tracked_rows(run_dir: Path, best: int) -> list[dict[str, Any]]:
    """frames.json rows for every frame of the test clip: frame ``best`` holds the whole
    machine, the rest run off the right edge by a tenth of the border."""
    scan = json.loads((run_dir / "frames" / "src-video.scan.json").read_text())
    return [
        {
            "pts": pts,
            "time_s": t,
            "share": 0.4,
            "edges": [] if n == best else ["right"],
            "border": 0.0 if n == best else 0.1,
        }
        for n, (pts, t, _) in enumerate(scan["frames"])
    ]


def test_frames_are_picked_from_the_newest_track_with_a_sheet(video_run, fake_sam2) -> None:
    ws, run_dir = video_run
    old = track_video(ws, run_dir, "src-video", fake_sam2, at_s=0.5, box=(0, 0, 1, 1))
    new = track_video(ws, run_dir, "src-video", fake_sam2, at_s=0.5, box=(0, 0, 1, 1))
    (old.folder / "frames.json").write_text(json.dumps(tracked_rows(run_dir, 2)))
    (new.folder / "frames.json").write_text(json.dumps(tracked_rows(run_dir, 7)))
    done = pick_track_frames(ws, run_dir, "src-video", count=2)
    assert done.track == new.folder and done.frames_tracked == 10
    assert [p.whole for p in done.picks] == [False, True]
    assert done.picks[1].frame is not None and done.picks[1].frame.border == 0.0
    assert done.sheet == run_dir / "frames" / "src-video_picks.png"
    assert done.sheet.read_bytes()[1:4] == b"PNG"
    # Each pick on its own, with a record, for the job's page (decision 0044).
    singles = run_dir / "frames" / "src-video_picks"
    record = json.loads((run_dir / "frames" / "src-video_picks.json").read_text())
    assert record["track"] == new.folder.name
    assert [r["number"] for r in record["picks"]] == [1, 2]
    second = record["picks"][1]
    assert second["pts"] == done.picks[1].frame.pts and second["border"] == 0.0
    assert second["image"] == ws.relative(singles / "pick_2.png")
    assert (singles / "pick_2.png").read_bytes()[1:4] == b"PNG"
    named = pick_track_frames(ws, run_dir, "src-video", track=old.folder.name, count=1)
    assert named.track == old.folder and named.picks[0].whole
    assert sorted(p.name for p in singles.iterdir()) == ["pick_1.png"]  # the older picks go
    assert not ws.request(run_dir).photos  # nothing is added


def test_picking_is_refused_without_a_track_of_that_video(video_run, fake_sam2) -> None:
    ws, run_dir = video_run
    with pytest.raises(WorkspaceError, match="no track of the video"):
        pick_track_frames(ws, run_dir, "src-video")
    done = track_video(ws, run_dir, "src-video", fake_sam2, at_s=0.5, box=(0, 0, 1, 1))
    with pytest.raises(WorkspaceError, match="no track 'src-video_009'"):
        pick_track_frames(ws, run_dir, "src-video", track="src-video_009")
    with pytest.raises(WorkspaceError, match="is of the video 'src-video', not 'src-other'"):
        pick_track_frames(ws, run_dir, "src-other", track=done.folder.name)
    with pytest.raises(WorkspaceError, match="no frames in the span"):
        pick_track_frames(ws, run_dir, "src-video")  # the fake track's frames.json is empty


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_the_agent_tracks_and_uses_the_masks(video_run, fake_sam2, fake_generator) -> None:
    from mcp import Client

    from moonwalkers.mcp import create_server

    ws, run_dir = video_run
    sid = add_video_frame(ws, run_dir, "src-video", 0.5, "front").source.source_id
    generator = fake_generator()
    server = create_server(ws, lambda: generator, tracker_factory=lambda: fake_sam2)
    run = ws.relative(run_dir)
    async with Client(server) as client:
        result = await client.call_tool(
            "track_video_frames",
            {
                "run": run,
                "video": "src-video",
                "at_s": 0.3,
                "box": [0, 0, 1, 1],
                "use_for_photos": [sid],
            },
        )
        assert not result.is_error, result.content
        report = result.structured_content
        assert report is not None and report["folder"].endswith("tracks/src-video_001")
        assert report["masks"][0]["name"] == sid and report["masks"][0]["used_for_photo"]
        assert "preview_cutouts next" in report["note"]
        refused = await client.call_tool(
            "track_video_frames", {"run": run, "video": "src-video", "at_s": 0.3}
        )
        assert refused.is_error and "with a box" in refused.content[0].text  # type: ignore[union-attr]
    assert ws.request(run_dir).photos[sid].cutout.method == "mask"  # type: ignore[union-attr]


@pytest.mark.anyio
async def test_the_agent_is_offered_frames_picked_by_a_track(
    video_run, fake_sam2, fake_generator
) -> None:
    from mcp import Client

    from moonwalkers.mcp import create_server

    ws, run_dir = video_run
    done = track_video(ws, run_dir, "src-video", fake_sam2, at_s=0.5, box=(0, 0, 1, 1))
    (done.folder / "frames.json").write_text(json.dumps(tracked_rows(run_dir, 4)))
    generator = fake_generator()
    server = create_server(ws, lambda: generator, tracker_factory=lambda: fake_sam2)
    async with Client(server) as client:
        result = await client.call_tool(
            "pick_video_frames", {"run": ws.relative(run_dir), "video": "src-video", "count": 1}
        )
        assert not result.is_error, result.content
        report = result.structured_content
    assert report is not None and report["track"].endswith("tracks/src-video_001")
    pick = report["picks"][0]
    assert pick["tile"] == 1 and pick["whole"] and pick["border_pct"] == 0.0
    assert pick["edges"] == [] and pick["time_s"] is not None
    assert report["sheet"].endswith("src-video_picks.png")
    assert "add_video_frame" in report["note"] and "review_page" in report["note"]
    # Where the person sees the picks (decision 0044).
    page = f"http://127.0.0.1:8000/#/jobs/{run_dir.parent.parent.name}/{run_dir.name}"
    assert report["review_page"] == page


def test_without_the_generator_folder_the_tracker_says_how_to_set_it(monkeypatch) -> None:
    from moonwalkers.mcp.server import default_tracker

    monkeypatch.delenv("MOONWALKERS_GEN_ROOT", raising=False)
    with pytest.raises(GeneratorError, match="MOONWALKERS_GEN_ROOT"):
        default_tracker()
    monkeypatch.setenv("MOONWALKERS_GEN_ROOT", "C:/mw-gen")
    assert default_tracker().model_dir.name == "sam2.1-hiera-large"


@pytest.mark.gpu
def test_the_real_job_tracks_a_clip_both_ways(video_run) -> None:
    """SAM 2 itself, in the generator's environment, on the 1 s test clip (decision 0043)."""
    import os

    root = os.environ.get("MOONWALKERS_GEN_ROOT")
    if not root:
        pytest.skip("MOONWALKERS_GEN_ROOT is not set")
    ws, run_dir = video_run
    sid = add_video_frame(ws, run_dir, "src-video", 0.1, "front").source.source_id
    done = track_video(
        ws, run_dir, "src-video", Sam2Config.under(Path(root)), at_s=0.5, box=(0.1, 0.1, 0.9, 0.9)
    )
    assert done.record["frames_tracked"] == 10  # forward from the prompt, then back to the start
    assert done.sheet.is_file() and (done.folder / "masks" / f"{sid}.png").is_file()
    frames = json.loads((done.folder / "frames.json").read_text())
    assert len(frames) == 10 and all(0.0 <= f["share"] <= 1.0 for f in frames)
    assert done.record["model"]["repo"] == "facebook/sam2.1-hiera-large"
