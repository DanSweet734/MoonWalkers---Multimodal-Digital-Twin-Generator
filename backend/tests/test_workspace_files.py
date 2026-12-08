"""The images and output files a run folder offers a person, in a fixed order."""

import json
from datetime import UTC, datetime
from pathlib import Path

from moonwalkers.contracts.pipeline_result import InputType, Source
from moonwalkers.orchestrator import VideoFrame
from moonwalkers.workspace import (
    JobPhoto,
    Workspace,
    run_images,
    run_outputs,
    run_picks,
    run_review,
)

RUN = "machines/haas-ha5c/runs/2026-10-18_run-001"


def test_images_and_outputs_are_listed_with_labels(tmp_path: Path) -> None:
    ws = Workspace(tmp_path)
    run_dir = tmp_path / RUN
    for name in (
        "generator/prepared/single.png",
        "generator/mesh.glb",
        "generator/generator.log",
        "inspect_raw/views.png",
        "inspect_raw/view_front.png",  # single views are not listed
        "preview/assembled/views.png",
        "isaac-sim/2026-10-18_measurements.png",
        "isaac-sim/notes.txt",  # not an image
        "twin.usdc",
        ".twin.tmp.usdc",  # a temporary file is never listed
        "checks/spin.usdc",
        "RUN.md",
        "request.json",
        "meshes/body.glb",
    ):
        path = run_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x")

    images = run_images(ws, run_dir)
    assert [(i.label, i.path) for i in images] == [
        ("Generator input (single)", f"{RUN}/generator/prepared/single.png"),
        ("Generated mesh, generator axes", f"{RUN}/inspect_raw/views.png"),
        ("Preview: assembled", f"{RUN}/preview/assembled/views.png"),
        (
            "Isaac Sim check: 2026-10-18_measurements.png",
            f"{RUN}/isaac-sim/2026-10-18_measurements.png",
        ),
    ]
    outputs = run_outputs(ws, run_dir)
    assert [(o.kind, o.path.removeprefix(f"{RUN}/")) for o in outputs] == [
        ("usd", "twin.usdc"),
        ("check", "checks/spin.usdc"),
        ("notes", "RUN.md"),
        ("record", "request.json"),
        ("mesh", "meshes/body.glb"),
        ("mesh", "generator/mesh.glb"),
        ("log", "generator/generator.log"),
    ]
    assert outputs[0].label == "Twin (twin.usdc)"


def test_an_empty_run_folder_offers_nothing(tmp_path: Path) -> None:
    run_dir = tmp_path / RUN
    run_dir.mkdir(parents=True)
    ws = Workspace(tmp_path)
    assert run_images(ws, run_dir) == [] and run_outputs(ws, run_dir) == []


def test_a_several_part_preview_is_listed_with_each_photo(tmp_path: Path) -> None:
    ws = Workspace(tmp_path)
    run_dir = tmp_path / RUN
    for name in (
        "preview_parts/parts.png",
        "preview_parts/cuts.png",
        "preview_parts/on_front_photo.png",
        "preview_parts/part_head.png",
    ):
        (run_dir / name).parent.mkdir(parents=True, exist_ok=True)
        (run_dir / name).write_bytes(b"x")
    assert [i.label for i in run_images(ws, run_dir)] == [
        "Preview: the parts",
        "Preview: the cut list on the generated mesh",
        "Preview: the parts over the front photo",
    ]


def _video(source_id: str, name: str) -> Source:
    return Source(
        source_id=source_id,
        kind="file",
        input_type=InputType.WALKTHROUGH_VIDEO,
        uri=f"machines/haas-tm1/inputs/videos/{name}",
        retrieved_at=datetime(2026, 12, 7, tzinfo=UTC),
    )


def test_the_review_lists_each_videos_sheets_then_the_cutouts(tmp_path: Path) -> None:
    """Decision 0044: what the agent asks the person to review, the newest track first, each
    with how it was prompted and when it was written."""
    ws = Workspace(tmp_path)
    run_dir = tmp_path / RUN
    a, b = "src-video-aaaaaaaaaaaa", "src-video-bbbbbbbbbbbb"
    for name in (
        f"frames/{a}.png",
        f"frames/{a}.scan.json",  # not a sheet
        f"frames/{a}_picks.png",
        f"tracks/{a}_001/sheet.png",
        f"tracks/{a}_002/sheet.png",
        f"frames/{b}.png",
        "frames/src-video-cccccccccccc.png",  # a video the request does not list
        "cutouts/sheet.png",
    ):
        (run_dir / name).parent.mkdir(parents=True, exist_ok=True)
        (run_dir / name).write_bytes(b"x")
    (run_dir / f"tracks/{a}_002/track.json").write_text(
        json.dumps(
            {
                "prompt": {"kind": "mask", "from_photo": "src-frame-1", "time_s": 9.0495},
                "frames_tracked": 1805,
            }
        ),
        encoding="utf-8",
    )
    (run_dir / f"tracks/{a}_001/track.json").write_text(
        json.dumps({"prompt": {"kind": "box", "from_photo": None, "time_s": 1.5}}),
        encoding="utf-8",
    )
    sheets = run_review(ws, run_dir, [_video(a, "circle.mp4"), _video(b, "close.mp4")])
    assert [(s.kind, s.label, s.detail) for s in sheets] == [
        ("frames", "Frames of circle.mp4", None),
        ("picks", "Frames proposed from circle.mp4", None),
        (
            "track",
            "Track 2",
            "from the cut-out of src-frame-1 (9.05 s); 1805 frames tracked",
        ),
        ("track", "Track 1", "from a SAM box at 1.50 s"),
        ("frames", "Frames of close.mp4", None),
        ("cutouts", "Cut-outs", None),
    ]
    assert sheets[-1].path == f"{RUN}/cutouts/sheet.png"
    assert all(s.made_at.tzinfo is not None for s in sheets)


def test_a_run_with_nothing_to_review_lists_nothing(tmp_path: Path) -> None:
    run_dir = tmp_path / RUN
    run_dir.mkdir(parents=True)
    assert run_review(Workspace(tmp_path), run_dir, [_video("src-video-a", "a.mp4")]) == []


def test_each_proposed_frame_says_which_photo_was_taken_from_it(tmp_path: Path) -> None:
    """Decision 0044: the job's page shows each pick on its own, marked when a photo was taken
    from the same frame (its pts), so the person sees which frames the agent chose."""
    ws = Workspace(tmp_path)
    run_dir = tmp_path / RUN
    a = "src-video-aaaaaaaaaaaa"
    frames = run_dir / "frames"
    frames.mkdir(parents=True)
    (frames / f"{a}_picks.png").write_bytes(b"x")  # the sheet, shown one by one instead
    record = {
        "made_at": "2026-12-08T10:00:00+00:00",
        "track": f"{a}_001",
        "picks": [
            {
                "window_s": [0, 5],
                "whole": False,
                "reason": "",
                "number": 1,
                "time_s": 1.5,
                "pts": 135000,
                "share": 0.4,
                "border": 0.1,
                "sharpness_share": 1.2,
                "image": f"{RUN}/frames/{a}_picks/pick_1.png",
            },
            {"window_s": [5, 10], "whole": False, "reason": "every frame blurred"},
            {
                "window_s": [10, 15],
                "whole": True,
                "reason": "",
                "number": 2,
                "time_s": 12.0,
                "pts": 1080000,
                "share": 0.5,
                "border": 0.0,
                "sharpness_share": 1.0,
                "image": f"{RUN}/frames/{a}_picks/pick_2.png",
            },
        ],
    }
    (frames / f"{a}_picks.json").write_text(json.dumps(record), encoding="utf-8")
    photo = JobPhoto(
        source=Source(
            source_id="src-frame-1",
            kind="file",
            input_type=InputType.MACHINE_PHOTO,
            uri="machines/haas-tm1/inputs/frames/circle/f.png",
            retrieved_at=datetime(2026, 12, 8, tzinfo=UTC),
        ),
        view="front_operator_left",
        use="generator",
        frame=VideoFrame(video=a, time_s=12.0, pts=1080000, time_base="1/90000"),
    )
    videos = [_video(a, "circle.mp4")]
    picks = run_picks(ws, run_dir, videos, [photo])
    assert [(p.number, p.taken_as, p.taken_view) for p in picks] == [
        (1, None, None),
        (None, None, None),
        (2, "src-frame-1", "front_operator_left"),
    ]
    assert picks[1].reason == "every frame blurred" and picks[2].whole
    assert [s.kind for s in run_review(ws, run_dir, videos)] == []  # no sheet twice
    assert run_picks(ws, run_dir, [_video("src-video-other", "b.mp4")], [photo]) == []
