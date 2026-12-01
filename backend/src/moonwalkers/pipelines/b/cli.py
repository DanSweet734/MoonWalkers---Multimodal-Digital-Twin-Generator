"""Command line for Pipeline B (decision 0012). Run from ``backend/``::

    uv run python -m moonwalkers.pipelines.b build RUN --reference FILE
    uv run python -m moonwalkers.pipelines.b cutouts RUN
    uv run python -m moonwalkers.pipelines.b dry-run RUN --reference FILE
    uv run python -m moonwalkers.pipelines.b frames VIDEO --out DIR [--every S]
                                                     [--start S] [--end S]
    uv run python -m moonwalkers.pipelines.b track RUN --video SRC
                                     (--from-photo SRC [--prompt sam|mask]
                                      | --at S --box X0 Y0 X1 Y1 [--point X Y keep|leave ...])
                                     [--keep S ...] [--start S] [--end S]
                                     [--compare DIR] [--out DIR]
    uv run python -m moonwalkers.pipelines.b pick-frames RUN --video SRC [--track NAME]
                                     [--count N] [--start S] [--end S]
    uv run python -m moonwalkers.pipelines.b inspect RUN [--up +y --front +z [--yaw DEG]
                                                          [--circle-x X ...]]
    uv run python -m moonwalkers.pipelines.b inspect RUN --up +y --front +z [--yaw DEG]
                                                      --circles-along z --at Z ...
                                                      [--within z LO HI ...]
    uv run python -m moonwalkers.pipelines.b inspect RUN --preview [--spec FILE]
                                                      [--reference FILE] [--no-photos]

``RUN`` is a run folder, ``data/machines/<machine>/runs/<run>``, holding ``request.json`` (a
``JobRequest`` with the photos as sources, and their views when there are several; decision
0022). ``build`` sends the request through the orchestrator:
the first time it generates the mesh and stops for the geometry spec; once
``geometry_spec.json`` exists, it stores the twin in ``data/kb``, exports ``twin.usdc`` (plus
``checks/spin.usdc`` and ``checks/quarter_turn.usdc`` for the Isaac Sim check) and writes
``RUN.md``. One run folder holds one built twin: build a new version in a new run folder.
``inspect`` renders and measures the generated mesh, and ``--preview`` tries the spec without
storing anything. ``cutouts`` cuts the fed photos out as the generator would, each
with its cut-out from ``request.json`` if it has one (decision 0029), into ``RUN/cutouts/``
with ``sheet.png`` to look at, in seconds and without generating. ``dry-run`` builds the run
in a new scratch copy of the data folder and runs both validators on every file, storing nothing
for real. ``frames`` shows a video's frames on a contact sheet with each frame's time and
sharpness (decision 0042; needs ffmpeg), so a person can choose the frames to take as photos
(the MCP tools ``preview_video_frames`` and ``add_video_frame``). ``track`` follows the machine
through a run's video with SAM 2 from one prompt (decision 0043; the weights in the generator
folder), into ``RUN/tracks/<video>_<NNN>/``: a mask for each of the run's frames of that video,
``sheet.png`` and ``track.json``; ``--compare`` prints each mask's IoU. ``pick-frames`` proposes
frames from a track's masks (decision 0043, 6(c)), with a sheet in ``RUN/frames/``. A
several-part spec (decisions 0023 and 0027) is previewed into ``RUN/preview_parts/``: the
coloured views of the cuts and the parts, each part alone, and the parts drawn over each fed
photo, with the scale and the size checks. The generator environment is found through
``--gen-root`` or the ``MOONWALKERS_GEN_ROOT`` environment variable
(docs/setup/generators.md). The MCP server (``moonwalkers.mcp``) offers the same steps as tools.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from moonwalkers.generators.base import CutoutRun, GeneratorError
from moonwalkers.generators.hunyuan3d import GEN_ROOT_ENV, Hunyuan3DConfig, Hunyuan3DGenerator
from moonwalkers.kb import JsonKnowledgeBase
from moonwalkers.orchestrator import JobRequest, OrchestratorError
from moonwalkers.usd.exporter import ExportError
from moonwalkers.video import BLURRED_BELOW, FFmpegError, find_ffmpeg, preview_frames

from .build import REQUEST_FILE, build_run
from .dry_run import DryRun, dry_run
from .inspection import (
    format_inspection,
    format_parts_preview,
    format_preview,
    inspect_mesh,
    preview_parts,
    preview_parts_spec,
)
from .mesh_tools import (
    box_within,
    direction_of,
    fit_circles_across,
    load_mesh,
    orientation_matrix,
    transformed,
)
from .parts_spec import PartsSpec
from .pipeline import (
    CUTOUTS_DIR,
    GENERATOR_DIR,
    PARTS_PREVIEW_DIR,
    SPEC_FILE,
    GeometrySpecMissing,
    PipelineB,
    RunFolderConflict,
    describe_cutout,
    generated_mesh,
    load_reference,
    read_spec,
)

AXES = ("+x", "-x", "+y", "-y", "+z", "-z")


class UsageError(Exception):
    """The command was given arguments it cannot use."""


EXPECTED_ERRORS = (
    UsageError,
    GeometrySpecMissing,
    RunFolderConflict,
    OrchestratorError,
    GeneratorError,
    ExportError,
    FileNotFoundError,
    FFmpegError,
)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return args.command(args)
    except GeometrySpecMissing as exc:
        print(f"stopped: {exc}")
        return 2
    except EXPECTED_ERRORS as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m moonwalkers.pipelines.b", description=__doc__)
    commands = parser.add_subparsers(required=True)

    build = commands.add_parser("build", help="build (or reuse) the twin for a run's request")
    build.add_argument("run_dir", type=Path, help="data/machines/<machine>/runs/<run>")
    build.add_argument("--reference", type=Path, required=True, help="reference facts JSON")
    build.add_argument(
        "--request", type=Path, help=f"JobRequest JSON (default: RUN/{REQUEST_FILE})"
    )
    build.add_argument("--gen-root", type=Path, help=f"generator folder (default: ${GEN_ROOT_ENV})")
    build.add_argument("--data", type=Path, help="data folder (default: from the run folder)")
    build.add_argument("--kb", type=Path, help="knowledge base folder (default: DATA/kb)")
    build.set_defaults(command=_build)

    cutouts = commands.add_parser(
        "cutouts", help="cut the fed photos out, as the generator would, without generating"
    )
    cutouts.add_argument("run_dir", type=Path, help="data/machines/<machine>/runs/<run>")
    cutouts.add_argument(
        "--request", type=Path, help=f"JobRequest JSON (default: RUN/{REQUEST_FILE})"
    )
    cutouts.add_argument(
        "--gen-root", type=Path, help=f"generator folder (default: ${GEN_ROOT_ENV})"
    )
    cutouts.add_argument("--data", type=Path, help="data folder (default: from the run folder)")
    cutouts.add_argument(
        "--compare",
        type=Path,
        help="a folder of masks drawn before, <source id>.png: print each cut-out's IoU against "
        "its mask (decision 0041)",
    )
    cutouts.set_defaults(command=_cutouts)

    dry = commands.add_parser(
        "dry-run", help="build a copy of the run in data/scratch/ and run both validators"
    )
    dry.add_argument("run_dir", type=Path, help="data/machines/<machine>/runs/<run>")
    dry.add_argument("--reference", type=Path, required=True, help="reference facts JSON")
    dry.add_argument("--gen-root", type=Path, help=f"generator folder (default: ${GEN_ROOT_ENV})")
    dry.add_argument("--data", type=Path, help="data folder (default: from the run folder)")
    dry.set_defaults(command=_dry_run)

    frames = commands.add_parser(
        "frames", help="a video's frames on a contact sheet, with their times and sharpness"
    )
    frames.add_argument("video", type=Path, help="an MP4 or MOV file")
    frames.add_argument("--out", type=Path, required=True, help="folder for the sheet and scan")
    frames.add_argument("--every", type=float, default=1.0, help="seconds between frames shown")
    frames.add_argument("--start", type=float, default=0.0, help="first time shown, in seconds")
    frames.add_argument("--end", type=float, help="last time shown (default: the video's end)")
    frames.set_defaults(command=_frames)

    track = commands.add_parser(
        "track", help="follow the machine through a run's video with SAM 2 (decision 0043)"
    )
    track.add_argument("run_dir", type=Path, help="data/machines/<machine>/runs/<run>")
    track.add_argument("--video", required=True, help="the video's source id in the request")
    track.add_argument(
        "--from-photo", help="prompt on this photo's frame (a photo taken from the video)"
    )
    track.add_argument(
        "--prompt",
        choices=("sam", "mask"),
        default="sam",
        help="with --from-photo: its SAM box and points, or its mask from a current preview",
    )
    track.add_argument("--at", type=float, help="prompt on the frame near this time (seconds)")
    track.add_argument(
        "--box", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1"), help="fractions"
    )
    track.add_argument(
        "--point",
        nargs=3,
        action="append",
        metavar=("X", "Y", "KEEP"),
        help="a point in fractions, 'keep' or 'leave'; repeat for more",
    )
    track.add_argument(
        "--keep", type=float, nargs="+", default=[], help="also keep the masks at these times"
    )
    track.add_argument("--start", type=float, default=0.0, help="track from this time (s)")
    track.add_argument("--end", type=float, help="track to this time (default: the end)")
    track.add_argument(
        "--compare", type=Path, help="a folder of masks, <name>.png: print each mask's IoU"
    )
    track.add_argument("--out", type=Path, help="the track's folder, inside the data folder")
    track.add_argument("--gen-root", type=Path, help=f"generator folder (default: ${GEN_ROOT_ENV})")
    track.add_argument("--data", type=Path, help="data folder (default: from the run folder)")
    track.set_defaults(command=_track)

    picks = commands.add_parser(
        "pick-frames", help="propose a video's frames from a SAM 2 track (decision 0043, 6(c))"
    )
    picks.add_argument("run_dir", type=Path, help="data/machines/<machine>/runs/<run>")
    picks.add_argument("--video", required=True, help="the video's source id in the request")
    picks.add_argument("--track", help="a folder under RUN/tracks/ (default: the video's newest)")
    picks.add_argument("--count", type=int, default=4, help="how many frames (windows of time)")
    picks.add_argument("--start", type=float, help="pick from this time (s)")
    picks.add_argument("--end", type=float, help="pick to this time (s)")
    picks.add_argument("--data", type=Path, help="data folder (default: from the run folder)")
    picks.set_defaults(command=_pick_frames)

    inspect = commands.add_parser("inspect", help="render and measure the generated mesh")
    inspect.add_argument("run_dir", type=Path)
    inspect.add_argument("--up", choices=AXES, help="the generator axis that points up")
    inspect.add_argument("--front", choices=AXES, help="the generator axis the spindle faces")
    inspect.add_argument("--window", type=float, help="profile radius limit (model units)")
    inspect.add_argument(
        "--yaw",
        type=float,
        default=0.0,
        metavar="DEG",
        help="where the machine's front points after --up/--front, from +x towards +y; the mesh "
        "is turned back by it (corner photos: about 45; decision 0022)",
    )
    inspect.add_argument(
        "--circle-x",
        type=float,
        nargs="+",
        metavar="X",
        help="x positions through the round moving part: fit circles there and use their centre "
        "as the axis (when the spindle is not the front-most part)",
    )
    inspect.add_argument(
        "--circles-along",
        metavar="AXIS",
        help="fit circles in slices across this axis instead (the column and the quill stand "
        "along z), at the positions given with --at; or across a direction, DX,DY,DZ, for a "
        "part at an angle, where a position is the distance along it from the origin",
    )
    inspect.add_argument(
        "--within",
        nargs=3,
        action="append",
        metavar=("AXIS", "LO", "HI"),
        help="with --circles-along: keep only the surface with AXIS between LO and HI (model "
        "units); repeat for other axes. For a slice that crosses several parts",
    )
    inspect.add_argument("--at", type=float, nargs="+", metavar="POS", help="slice positions")
    inspect.add_argument(
        "--preview", action="store_true", help=f"try RUN/{SPEC_FILE} without storing anything"
    )
    inspect.add_argument(
        "--spec", type=Path, help=f"with --preview: a draft spec, not RUN/{SPEC_FILE}"
    )
    inspect.add_argument(
        "--no-photos",
        action="store_true",
        help="with --preview of several parts: skip placing the fed photos (about a minute each)",
    )
    inspect.add_argument("--reference", type=Path, help="reference facts, for size checks")
    inspect.set_defaults(command=_inspect)
    return parser


# ------------------------------------------------------------------------------------ inspect
def _inspect(args: argparse.Namespace) -> int:
    run_dir = args.run_dir
    mesh = generated_mesh(run_dir)
    if args.preview:
        spec_path = args.spec or run_dir / SPEC_FILE
        if not spec_path.is_file():
            raise FileNotFoundError(f"--preview needs {spec_path}")
        spec = read_spec(spec_path)
        reference = load_reference(args.reference) if args.reference else None
        if isinstance(spec, PartsSpec):
            prepared = None if args.no_photos else run_dir / GENERATOR_DIR / "prepared"
            preview = preview_parts_spec(
                mesh, spec, reference, run_dir / PARTS_PREVIEW_DIR, prepared
            )
            print(format_parts_preview(preview))
            return 0
        print(format_preview(preview_parts(mesh, spec, run_dir / "preview"), reference))
        return 0
    if args.within and not args.circles_along:
        raise UsageError("--within goes with --circles-along")
    if args.circles_along:
        if args.up is None or not args.at:
            raise UsageError("--circles-along needs --up, --front and --at")
        oriented = transformed(load_mesh(mesh), orientation_matrix(args.up, args.front, args.yaw))
        along = args.circles_along
        if along not in ("x", "y", "z"):
            try:
                along = [float(v) for v in along.split(",")]
            except ValueError as exc:
                raise UsageError(f"--circles-along takes x, y, z or DX,DY,DZ: {along}") from exc
        try:
            direction = direction_of(along)
            box = box_within({a: (float(lo), float(hi)) for a, lo, hi in args.within or []})
        except ValueError as exc:
            raise UsageError(str(exc)) from exc
        for fit, centre in fit_circles_across(oriented, direction, args.at, box=box):
            where = (
                "no circle"
                if centre is None
                else (
                    f"centre ({centre[0]:+.4f}, {centre[1]:+.4f}, {centre[2]:+.4f}), radius "
                    f"{fit.radius:.4f}, rms {fit.rms or 0:.4f}, coverage {fit.coverage:.0%}"
                    f"{', round' if fit.round else ''}"
                )
            )
            print(f"{args.circles_along} = {fit.x:+.3f}: {where} ({fit.samples} samples)")
        return 0
    if (args.up is None) != (args.front is None):
        raise UsageError("give both --up and --front, or neither")
    if args.circle_x and args.up is None:
        raise UsageError("--circle-x needs --up and --front")
    if args.yaw and args.up is None:
        raise UsageError("--yaw needs --up and --front")
    out_dir = run_dir / ("inspect_oriented" if args.up else "inspect_raw")
    inspection = inspect_mesh(
        mesh, out_dir, args.up, args.front, args.window, args.circle_x, args.yaw
    )
    print(format_inspection(inspection))
    return 0


# ------------------------------------------------------------------------------------ cutouts
def _cutouts(args: argparse.Namespace) -> int:
    run_dir = args.run_dir.resolve()
    data_dir = (args.data or _data_dir_of(run_dir)).resolve()
    generator = Hunyuan3DGenerator(Hunyuan3DConfig.under(_gen_root(args)))
    request_path = args.request or run_dir / REQUEST_FILE
    request = JobRequest.model_validate_json(request_path.read_text(encoding="utf-8"))
    pipeline = PipelineB(generator, data_dir, run_dir, photos=request.photos)
    compare = args.compare.resolve() if args.compare else None
    done = pipeline.preview_cutouts(request.sources, run_dir / CUTOUTS_DIR, compare)
    print(format_cutouts(done))
    return 0


def format_cutouts(done: CutoutRun) -> str:
    lines = [f"cut out in {done.seconds:.1f} s; look at {done.sheet}"]
    lines += [f"  {describe_cutout(name, info)}" for name, info in done.done.items()]
    return "\n".join(lines)


# ------------------------------------------------------------------------------------- frames
def _frames(args: argparse.Namespace) -> int:
    video = args.video.resolve()
    if not video.is_file():
        raise UsageError(f"no video {video}")
    ff = find_ffmpeg()
    with video.open("rb") as file:
        sha = hashlib.file_digest(file, "sha256").hexdigest()
    try:
        done = preview_frames(
            ff, video, sha, args.out.resolve(), video.stem, args.every, args.start, args.end
        )
    except ValueError as exc:  # a span or step the video cannot give
        raise UsageError(str(exc)) from exc
    print(
        f"{len(done.scan.frames)} frames in {done.scan.duration_s:.2f} s, "
        f"{done.blurred_share:.1%} of them blurred (under {BLURRED_BELOW:.0%} of the median "
        f"sharpness); {done.seconds:.1f} s. Look at {done.sheet}"
    )
    for n, p in enumerate(done.picks, start=1):
        flag = "  blurred" if p.blurred else ""
        print(f"  #{n:<3} {p.frame.time_s:9.3f} s  {p.share:6.0%}{flag}")
    print(f"ffmpeg: {ff.version}")
    return 0


# -------------------------------------------------------------------------------------- track
def _track(args: argparse.Namespace) -> int:
    # Imported here: the workspace imports Pipeline B, which imports this module's package.
    from moonwalkers.generators.sam2_track import Sam2Config
    from moonwalkers.workspace import Workspace, WorkspaceError
    from moonwalkers.workspace.track import track_video

    run_dir = args.run_dir.resolve()
    data_dir = (args.data or _data_dir_of(run_dir)).resolve()
    points = []
    for x, y, keep in args.point or []:
        if keep not in ("keep", "leave"):
            raise UsageError(f"a point's third value is 'keep' or 'leave', not {keep!r}")
        points.append({"x": float(x), "y": float(y), "keep": keep == "keep"})
    try:
        done = track_video(
            Workspace(data_dir),
            run_dir,
            args.video,
            Sam2Config.under(_gen_root(args)),
            from_photo=args.from_photo,
            prompt=args.prompt,
            at_s=args.at,
            box=tuple(args.box) if args.box else None,
            points=points,
            keep_times=args.keep,
            start_s=args.start,
            end_s=args.end,
            compare=args.compare.resolve() if args.compare else None,
            out=args.out,
        )
    except WorkspaceError as exc:
        raise UsageError(str(exc)) from exc
    print(format_track(done.record, done.folder, done.sheet))
    return 0


def format_track(record: dict, folder: Path, sheet: Path) -> str:
    prompt = record["prompt"]
    lines = [
        (
            f"tracked {record['frames_tracked']} frames in {record['seconds']:.1f} s "
            f"(peak GPU {record['peak_vram_allocated_gb']} GB) from a {prompt['kind']} prompt "
            f"at {prompt['time_s']:.3f} s; {folder}"
        ),
        f"look at {sheet}",
    ]
    for name, k in record["kept"].items():
        iou = f", IoU {k['iou']:.3f}" if "iou" in k else ""
        lines.append(f"  {name} ({k['time_s']:.3f} s): {k['kept_share']:.1%} kept{iou}")
    if record["left_out_of_span"]:
        lines.append(f"  outside the span, not kept: {', '.join(record['left_out_of_span'])}")
    return "\n".join(lines)


def _pick_frames(args: argparse.Namespace) -> int:
    from moonwalkers.workspace import Workspace, WorkspaceError
    from moonwalkers.workspace.track import pick_track_frames

    run_dir = args.run_dir.resolve()
    data_dir = (args.data or _data_dir_of(run_dir)).resolve()
    try:
        done = pick_track_frames(
            Workspace(data_dir),
            run_dir,
            args.video,
            track=args.track,
            count=args.count,
            start_s=args.start,
            end_s=args.end,
        )
    except WorkspaceError as exc:
        raise UsageError(str(exc)) from exc
    lines = [f"from {done.track} ({done.frames_tracked} frames tracked)"]
    for n, p in enumerate(done.picks, start=1):
        window = f"{p.window[0]:.1f}-{p.window[1]:.1f} s"
        f = p.frame
        if f is None:
            lines.append(f"  {n}. {window}: none ({p.reason})")
            continue
        border = "" if f.border is None else f", border {f.border:.1%}"
        edges = ", ".join(f.edges) or "none"
        lines.append(
            f"  {n}. {window}: {f.time_s:.3f} s, share {f.share:.1%}{border}, edges {edges}, "
            f"sharpness {p.sharpness_share:.0%} ({p.whole_candidates} of {p.candidates} "
            "usable frames hold the whole machine)"
        )
    if done.sheet is not None:
        lines.append(f"look at {done.sheet}")
    print("\n".join(lines))
    return 0


# ------------------------------------------------------------------------------------ dry run
def _dry_run(args: argparse.Namespace) -> int:
    run_dir = args.run_dir.resolve()
    data_dir = (args.data or _data_dir_of(run_dir)).resolve()
    gen_root = args.gen_root or os.environ.get(GEN_ROOT_ENV)
    # The run's mesh is reused; without a generator folder, generating anything new fails.
    generator = Hunyuan3DGenerator(Hunyuan3DConfig.under(Path(gen_root or ".")))
    done = dry_run(
        run_dir,
        data_dir,
        load_reference(args.reference),
        generator,
        reference_path=args.reference,
    )
    print(format_dry_run(done))
    return 0 if done.clean else 1


def format_dry_run(done: DryRun) -> str:
    lines = [f"scratch copy: {done.run_dir}", done.message]
    for f in done.files:
        nvidia = f.nvidia or []
        lines.append(
            f"{f.file.relative_to(done.run_dir)}: ours {len(f.ours)} finding(s), NVIDIA's "
            + ("not installed" if f.nvidia is None else f"{len(nvidia)} finding(s)")
        )
        lines += [f"  ours {i.severity} ({i.ref or '-'}): {i.message}" for i in f.ours]
        lines += [f"  NVIDIA {i.severity} ({i.ref or '-'}): {i.message}" for i in nvidia]
    if done.spec_warnings:  # decision 0041: not part of "clean"
        lines.append(f"spec warnings ({len(done.spec_warnings)}): fix each, or say why in an issue")
        lines += [f"  {i.ref or '-'}: {i.message}" for i in done.spec_warnings]
    lines.append("clean" if done.clean else "not clean: fix the findings, then dry-run again")
    return "\n".join(lines)


# -------------------------------------------------------------------------------------- build
def _gen_root(args: argparse.Namespace) -> Path:
    gen_root = args.gen_root or os.environ.get(GEN_ROOT_ENV)
    if gen_root is None:
        raise UsageError(f"the generator folder is needed: pass --gen-root or set {GEN_ROOT_ENV}")
    return Path(gen_root)


def _build(args: argparse.Namespace) -> int:
    run_dir = args.run_dir.resolve()
    data_dir = (args.data or _data_dir_of(run_dir)).resolve()
    gen_root = _gen_root(args)
    request_path = args.request or run_dir / REQUEST_FILE
    outcome = build_run(
        run_dir,
        data_dir,
        request_path,
        load_reference(args.reference),
        args.reference,
        Hunyuan3DGenerator(Hunyuan3DConfig.under(gen_root)),
        JsonKnowledgeBase(args.kb or data_dir / "kb"),
    )
    print(outcome.job.message)
    for issue in outcome.validation:
        print(f"  validation {issue.severity}: {issue.message} ({issue.ref or '-'})")
    return 0


def _data_dir_of(run_dir: Path) -> Path:
    """``data/`` for a run folder ``data/machines/<machine>/runs/<run>`` (data/README.md)."""
    parts = run_dir.parts
    if len(parts) < 5 or parts[-2] != "runs" or parts[-4] != "machines":
        raise UsageError(f"{run_dir} is not data/machines/<machine>/runs/<run>; pass --data")
    return run_dir.parents[3]


if __name__ == "__main__":
    sys.exit(main())
