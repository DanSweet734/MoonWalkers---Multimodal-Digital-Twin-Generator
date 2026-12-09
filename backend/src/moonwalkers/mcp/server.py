"""The MoonWalkers MCP server: the platform's actions as tools for an agent (decision 0013).

Claude Code starts it through the project's ``.mcp.json`` and talks to it over stdio. By hand,
from ``backend/``::

    uv run python -m moonwalkers.mcp [--data ../data]

Every tool is a thin wrapper over the platform's own code. It goes through the orchestrator, the
knowledge base and Pipeline B with the same rules as the command line, and keeps its state in the
run folder (``workspace.py``). Expected failures come back to the agent as tool errors with a
readable message. The agent's procedure is in ``docs/agent-procedure.md``.
"""

import argparse
import json
import os
import threading
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import ValidationError

from moonwalkers.clock import Clock, utc_now
from moonwalkers.contracts.pipeline_result import (
    Citation,
    ControlBehavior,
    Fact,
    InputType,
    Issue,
    MachineIdentity,
    PipelineId,
    Source,
    TwinRecord,
)
from moonwalkers.control.manual import check_behavior
from moonwalkers.control.program import check_program, runnable_behaviors
from moonwalkers.generators.base import (
    CutoutRun,
    GeneratorError,
    GeneratorRequest,
    GeneratorRun,
    ImageTo3DGenerator,
)
from moonwalkers.generators.hunyuan3d import (
    GEN_ROOT_ENV,
    Hunyuan3DConfig,
    Hunyuan3DGenerator,
)
from moonwalkers.generators.sam2_track import Sam2Config
from moonwalkers.kb import (
    JsonKnowledgeBase,
    KnowledgeBase,
    KnowledgeBaseError,
    machine_key,
    validate_machine_key,
)
from moonwalkers.orchestrator import (
    Cutout,
    CutoutPoint,
    InputPhoto,
    JobRequest,
    MachineHint,
    NoInputsError,
    Orchestrator,
    OrchestratorError,
    PhotoUse,
    PhotoView,
)
from moonwalkers.orchestrator.router import ROUTES
from moonwalkers.pipelines import OWNERS, Pipeline, default_pipelines
from moonwalkers.pipelines.b.assemble import AxisName
from moonwalkers.pipelines.b.build import REQUEST_FILE, build_run
from moonwalkers.pipelines.b.dry_run import dry_run
from moonwalkers.pipelines.b.inspection import inspect_mesh, preview_parts, preview_parts_spec
from moonwalkers.pipelines.b.mesh_tools import (
    CircleFit,
    box_within,
    direction_of,
    fit_circles_across,
    load_mesh,
    orientation_matrix,
    render_views,
    transformed,
)
from moonwalkers.pipelines.b.part_cuts import PartCut
from moonwalkers.pipelines.b.parts_spec import (
    EXTENT_FACTS,
    HoldDrive,
    PartsSpec,
    ScaleReference,
    SizeCheck,
    SpecJoint,
    SpecPart,
    scale_note,
)
from moonwalkers.pipelines.b.photos import PhotoPlan, check_photos
from moonwalkers.pipelines.b.pipeline import (
    CUTOUTS_DIR,
    GENERATOR_DIR,
    GENERATOR_RECORD,
    INSPECT_DIR,
    PARTS_PREVIEW_DIR,
    SCALE_FACT,
    GeometrySpecMissing,
    PipelineB,
    ReferenceFacts,
    RunFolderConflict,
    describe_cutout,
    generated_mesh,
    size_checks,
)
from moonwalkers.usd.exporter import ExportError
from moonwalkers.video import SHARPEST_WITHIN_S, FFmpegError
from moonwalkers.video.mask_picks import DEFAULT_COUNT as DEFAULT_PICK_COUNT
from moonwalkers.workspace import (
    OPEN_STAGES,
    REFERENCE_FILE,
    RunStatus,
    Workspace,
    WorkspaceError,
    default_data_dir,
    list_runs,
    sha256_of,
    video_suffix,
)
from moonwalkers.workspace.files import job_page
from moonwalkers.workspace.track import pick_track_frames, track_video, use_tracked_masks
from moonwalkers.workspace.video import add_video_frame as take_video_frame
from moonwalkers.workspace.video import preview_video_frames as video_sheet

from .reports import (
    CircleAlongReport,
    CircleFitReport,
    CirclesReport,
    CutoutPreview,
    DryRunReport,
    FileValidation,
    FrameAdded,
    FramePicksReport,
    FramesPreview,
    FrameTile,
    GenerationReport,
    HoleReport,
    InspectionReport,
    JobBrief,
    JobList,
    JointPreview,
    KnowledgeBaseReport,
    NumberedIssue,
    PartPreview,
    PartsPreviewReport,
    PickedFrame,
    PreviewReport,
    ProfileSliceReport,
    ReferenceSummary,
    RequestOutcome,
    RunInfo,
    SourceAdded,
    SpecStatus,
    SubmitReport,
    TipSlabReport,
    TrackedMask,
    TrackReport,
    TwinSummary,
)

SERVER_NAME = "moonwalkers"
INSTRUCTIONS = """\
MoonWalkers platform: build a functional digital twin of a machine from its photos, with every
fact cited. Follow docs/agent-procedure.md. The usual order is:
- check_knowledge_base; then request_twin if a twin exists and no rebuild was asked for;
- start_run, then add_input for each machine photo, with its view in the operator's words when
  there are several (decision 0022). Photos uploaded in the dashboard are already a job:
  list_jobs finds it, and you continue it from add_reference_source;
- a video (decision 0042): add_input with input_type walkthrough_video (or a dashboard upload),
  preview_video_frames (open its sheet), then add_video_frame for each view: the frame becomes
  a machine photo, and everything after treats it as one; track_video_frames (decision 0043)
  carries one photo's cut-out (or a SAM box) to the video's other frames, and
  pick_video_frames proposes frames from a track for the person to review;
- preview_cutouts (open its sheet): where a photo's cut-out keeps what stands in front of the
  machine or loses part of it, give it a cutout with set_photo (decision 0029), which also
  corrects a view or use;
- the person cannot see your files: when you ask them to review frames or cut-outs (always the
  cut-outs, before generate_geometry), send them to the tools' review_page, the job's page in
  the dashboard, section "For your review" (decision 0044);
- add_reference_source, identify_machine, add_fact and add_control (cited reading notes);
- generate_geometry, then inspect_geometry (open the PNG views it returns);
- one moving part about +x (decision 0012): add_joint and set_scale;
- several parts and joints (decisions 0027, 0028): set_spec_frame, set_cut_list, set_spec_part
  and set_spec_joint for each, set_scale_length, set_size_checks; fit_circles measures round
  parts along any axis;
- then preview_twin (look at every part's view), dry_run_twin until it is clean, then
  submit_twin.
Runs and files live in the data folder; tool paths are relative to it."""

READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
LOCAL_WRITE = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False)
EXPECTED_ERRORS: tuple[type[BaseException], ...] = (
    ValueError,  # includes WorkspaceError and pydantic's ValidationError
    RunFolderConflict,
    GeometrySpecMissing,
    GeneratorError,
    OrchestratorError,
    ExportError,
    KnowledgeBaseError,
    FileNotFoundError,
    FFmpegError,
)
# What an open job does next, by the first step it has not done (moonwalkers.workspace.status).
NEXT_STEPS = {
    "photo": "add_input with the machine photos (each with its view), or add_video_frame "
    "with frames of the job's video",
    "notes": "the cited reading notes: add_reference_source, identify_machine, add_fact",
    "mesh": "generate_geometry, then inspect_geometry",
    "spec": "add_joint and set_scale, or the several-part spec tools (set_spec_frame ...)",
    "preview": "preview_twin",
    "twin": "submit_twin",
}


class UnconfiguredGenerator(Hunyuan3DGenerator):
    """Stands in when ``MOONWALKERS_GEN_ROOT`` is not set. Its fingerprint is the default
    generator's, so a run's earlier mesh is still reused, but generating anything new fails."""

    def __init__(self) -> None:
        super().__init__(Hunyuan3DConfig.under(Path(".")))

    def generate(self, request: GeneratorRequest) -> GeneratorRun:
        raise GeneratorError(
            f"the image-to-3D generator is not configured: set {GEN_ROOT_ENV} for the MCP server "
            "(docs/setup/generators.md)"
        )

    def cut_out(self, request: GeneratorRequest) -> CutoutRun:
        self.generate(request)  # raises the same message
        raise AssertionError("unreachable")


def default_generator() -> ImageTo3DGenerator:
    root = os.environ.get(GEN_ROOT_ENV, "").strip()
    return (
        Hunyuan3DGenerator(Hunyuan3DConfig.under(Path(root))) if root else UnconfiguredGenerator()
    )


def default_tracker() -> Sam2Config:
    """SAM 2 in the generator's environment (decision 0043), from ``MOONWALKERS_GEN_ROOT``."""
    root = os.environ.get(GEN_ROOT_ENV, "").strip()
    if not root:
        raise GeneratorError(
            f"SAM 2 runs in the generator's environment: set {GEN_ROOT_ENV} for the MCP server "
            "(docs/setup/generators.md, 'SAM 2 for tracking across a video')"
        )
    return Sam2Config.under(Path(root))


def create_server(
    workspace: Workspace,
    generator_factory: Callable[[], ImageTo3DGenerator] = default_generator,
    kb: KnowledgeBase | None = None,
    clock: Clock = utc_now,
    pipelines: Mapping[PipelineId, Pipeline] | None = None,
    tracker_factory: Callable[[], Sam2Config] = default_tracker,
) -> MCPServer:
    """The server, with every tool bound to one data folder and knowledge base. ``pipelines``
    are the input pipelines that are in besides B (default: ``default_pipelines()``).
    ``tracker_factory`` gives SAM 2's settings for ``track_video_frames``."""
    ws = workspace
    data_dir = Path(ws.data_dir).resolve()
    kb = kb or JsonKnowledgeBase(data_dir / "kb")
    available = default_pipelines() if pipelines is None else dict(pipelines)
    orchestrator = Orchestrator(kb, available, clock=clock)  # reuse rules, decision 0015
    lock = threading.Lock()  # tools run in worker threads; one at a time keeps files consistent
    server = MCPServer(SERVER_NAME, instructions=INSTRUCTIONS)

    def twin_summary(twin: TwinRecord) -> TwinSummary:
        return TwinSummary.of(twin, kb.review_status(twin))

    def job_brief(status: RunStatus) -> JobBrief:
        todo = next((s.step for s in status.steps if not s.done and s.step != "preview"), None)
        if status.stage not in OPEN_STAGES:
            next_step = f"nothing: {status.stage_label}"
        elif todo is None:
            next_step = "submit_twin"
        else:
            next_step = NEXT_STEPS[todo]
        return JobBrief(
            run=status.run,
            job_id=status.job_id,
            machine_key=status.machine_key,
            new_version=status.new_version,
            stage=status.stage,
            stage_label=status.stage_label,
            photo=status.photo.uri if status.photo else None,
            photos=len(status.photos),
            updated_at=status.updated_at,
            next_step=next_step,
        )

    @contextmanager
    def guarded() -> Iterator[None]:
        with lock:
            try:
                yield
            except ToolError:
                raise
            except EXPECTED_ERRORS as exc:
                raise ToolError(str(exc)) from exc
            except Exception as exc:  # an agent can act on any error it can read
                raise ToolError(f"unexpected {type(exc).__name__}: {exc}") from exc

    def run_name(run_dir: Path) -> str:
        return ws.relative(run_dir)

    def summary(run_dir: Path, reference: ReferenceFacts) -> ReferenceSummary:
        identity = reference.identity
        return ReferenceSummary(
            run=run_name(run_dir),
            sources=[s.source_id for s in reference.sources],
            identity=f"{identity.manufacturer} {identity.model}" if identity else None,
            facts=[f.key for f in reference.facts],
            control=[b.behavior_id for b in reference.control],
            issues=len(reference.issues),
            issue_list=[
                NumberedIssue(number=n, severity=i.severity, message=i.message, ref=i.ref)
                for n, i in enumerate(reference.issues, start=1)
            ],
        )

    def save_notes(run_dir: Path, change: Callable[[dict[str, Any]], None]) -> ReferenceFacts:
        """Save a change to the reading notes; explain the citation rule when one is broken."""
        try:
            return ws.update_reference(run_dir, change)
        except ValidationError as exc:
            if "citations of unknown sources" not in str(exc):
                raise
            raise ToolError(
                f"{exc} -- Reading notes can cite only the sources recorded with "
                "add_reference_source. The photo added with add_input is a job input: if a note "
                "comes from it, record it with add_reference_source too."
            ) from exc

    def need_reference(run_dir: Path) -> ReferenceFacts:
        reference = ws.reference(run_dir)
        if reference is None:
            raise ToolError("no reference facts yet: add a reference source first")
        return reference

    def when(retrieved_at: datetime | None) -> datetime:
        return retrieved_at or clock()

    # ------------------------------------------------------------------- knowledge base
    @server.tool(annotations=READ_ONLY)
    def check_knowledge_base(
        manufacturer: str | None = None, model: str | None = None
    ) -> KnowledgeBaseReport:
        """Look up stored twins. With a manufacturer and model, list that machine's twin
        versions (oldest first). Without them, list every machine that has a twin, plus the data
        folder and whether the generator is configured. Changes nothing."""
        with guarded():
            root = os.environ.get(GEN_ROOT_ENV, "").strip() or None
            machines = kb.list_machines()
            if manufacturer is None or model is None:
                return KnowledgeBaseReport(
                    data_dir=str(data_dir),
                    generator_root=root,
                    machines=machines,
                    note="Give a manufacturer and a model to see one machine's twin versions.",
                )
            key = machine_key(manufacturer, model)
            versions = [twin_summary(t) for t in kb.list_versions(key)]
            reusable = orchestrator.reusable_twin(key)
            if not versions:
                note = f"No twin for {key} yet; build one with start_run."
            elif reusable is None:
                note = (
                    f"{key} has {len(versions)} twin version(s), all rejected in review; a "
                    "request builds a new version (start_run)."
                )
            else:
                note = (
                    f"{key} has {len(versions)} twin version(s); a request for it reuses "
                    f"v{reusable.version} unless a new version is asked for (request_twin): the "
                    "newest approved version, else the newest not rejected in review."
                )
            return KnowledgeBaseReport(
                data_dir=str(data_dir),
                generator_root=root,
                machines=machines,
                machine_key=key,
                versions=versions,
                note=note,
            )

    @server.tool(annotations=LOCAL_WRITE)
    def request_twin(manufacturer: str, model: str) -> RequestOutcome:
        """Ask the platform for a machine's twin by name. If one is stored, the orchestrator
        reuses the newest approved version, else the newest not rejected in review, and says so;
        nothing is built or stored. If there is none to reuse, this fails; build one with
        start_run."""
        with guarded():
            job = JobRequest(
                job_id=f"request-{clock().strftime('%Y%m%dT%H%M%S%f')}",
                machine=MachineHint(manufacturer=manufacturer, model=model),
            )
            try:
                result = orchestrator.run_job(job)
            except NoInputsError as exc:
                key = machine_key(manufacturer, model)
                if kb.list_versions(key):
                    raise ToolError(
                        f"Every twin version of {key} was rejected in review; build a new one "
                        "with start_run."
                    ) from exc
                raise ToolError(f"No twin for {key} yet; build one with start_run.") from exc
            return RequestOutcome(
                message=result.message,
                reused_existing=result.reused_existing,
                twin=twin_summary(result.twin),
            )

    @server.tool(annotations=READ_ONLY)
    def list_jobs(machine: str | None = None, include_finished: bool = False) -> JobList:
        """List jobs (run folders), the most recently changed first. By default only open ones:
        for example a photo someone uploaded in the dashboard, waiting for you to build it.
        machine narrows the list: a machine folder (haas-ha5c) or key (haas/ha5c). Continue a
        job by passing its run to the other tools; a dashboard job already has its photo and
        its request (machine, new_version), so start at add_reference_source. Changes nothing."""
        with guarded():
            folder = None
            if machine is not None:
                folder = (
                    validate_machine_key(machine).replace("/", "-") if "/" in machine else machine
                )
            statuses = list_runs(ws, folder)
            shown = [s for s in statuses if include_finished or s.stage in OPEN_STAGES]
            waiting = sum(s.stage == "waiting_for_agent" for s in shown)
            note = (
                f"{len(shown)} job(s) shown, {waiting} waiting for the agent."
                if shown
                else "No open jobs. Start one with start_run, or ask for a photo upload."
            )
            return JobList(jobs=[job_brief(s) for s in shown], note=note)

    # --------------------------------------------------------------------------- run setup
    @server.tool(annotations=LOCAL_WRITE)
    def start_run(manufacturer: str, model: str, new_version: bool = False) -> RunInfo:
        """Start a run folder to build a twin of this machine (data/machines/<machine>/runs/).
        The request names the machine. If a twin already exists, submit_twin reuses it unless
        new_version is true. Returns the run id the other tools take."""
        with guarded():
            run_dir = ws.start_run(manufacturer, model, new_version)
            request = ws.request(run_dir)
            key = machine_key(manufacturer, model)
            existing = orchestrator.reusable_twin(key)
            if existing is not None and not new_version:
                note = (
                    f"{key} already has v{existing.version}: submit_twin will reuse it. Start "
                    "the run with new_version=true to build a new version."
                )
            else:
                note = "Next: add_input with the machine photo, then the cited reading notes."
            return RunInfo(
                run=run_name(run_dir),
                run_dir=str(run_dir),
                job_id=request.job_id,
                machine_key=key,
                new_version=new_version,
                existing_twin=twin_summary(existing) if existing else None,
                note=note,
            )

    @server.tool(annotations=LOCAL_WRITE)
    def add_input(
        run: str,
        path: str,
        source_id: str,
        title: str,
        retrieved_at: datetime | None = None,
        license_note: str | None = None,
        input_type: InputType = InputType.MACHINE_PHOTO,
        view: PhotoView | None = None,
        use: PhotoUse | None = None,
    ) -> SourceAdded:
        """Add an input file to the run's request: machine photos for Pipeline B (decision
        0022). The path is relative to the data folder (save inputs under
        machines/<machine>/inputs/ and list them in SOURCES.md first). The title should say
        where the file came from, for example the original URL. retrieved_at is when it was
        downloaded (defaults to now). Its SHA-256 is recorded.
        - view: where the camera stood, in the OPERATOR's words (facing the machine's front):
          front, back, operator_left, operator_right, the corners front_operator_left,
          front_operator_right, back_operator_left, back_operator_right, or detail (a close-up).
          Manuals use the same words ("right headstock" = operator_right). Needed for every
          photo once a run has two or more; one photo alone may leave it out, as in the PoC.
        - use: generator (default for a whole-machine view) or evidence (kept for the cuts,
          joints, size checks and the reviewer; the only use for detail). The generator takes
          one photo per view, all sides or all corners; mark extra photos evidence.
        A nameplate or a motor plate is a reference source (add_reference_source), not an input.
        A video (MP4 or MOV, filed under machines/<machine>/inputs/videos/ with its SOURCES.md
        row) is input_type walkthrough_video, with no view or use: its frames become photos
        with preview_video_frames and add_video_frame (decision 0042).
        A document goes to Pipeline A, C or D by its input type, and is refused while that
        pipeline is not in (decision 0021)."""
        with guarded():
            if input_type != InputType.MACHINE_PHOTO and (view or use):
                raise WorkspaceError("view and use are for machine photos only")
            if use is not None and view is None:
                raise WorkspaceError("give the photo's view along with its use")
            photo = InputPhoto(view=view, use=use) if view is not None else None
            pipeline = ROUTES[input_type]
            if pipeline != PipelineId.B and pipeline not in available:
                raise WorkspaceError(
                    f"Pipeline {pipeline.value} ({OWNERS[pipeline]}'s), which reads "
                    f"{input_type.value} inputs, is not in yet (decision 0021). Cite the document "
                    "with add_reference_source and record what it says with add_fact instead."
                )
            run_dir = ws.run_dir(run)
            file = ws.data_file(path)
            if input_type == InputType.WALKTHROUGH_VIDEO:
                with file.open("rb") as head:
                    video_suffix(head.read(12))  # an MP4 or MOV, by its first bytes
            source = Source(
                source_id=source_id,
                kind="file",
                input_type=input_type,
                uri=ws.relative(file),
                title=title,
                sha256=sha256_of(file),
                retrieved_at=when(retrieved_at),
                license_note=license_note,
            )
            request = ws.add_input(run_dir, source, photo)
            is_photo = input_type == InputType.MACHINE_PHOTO
            plan = check_photos(request.sources, request.photos) if is_photo else None
            return SourceAdded(
                run=run,
                source=source,
                inputs=[s.source_id for s in request.sources],
                generator_input=generator_input(plan) if is_photo else None,
            )

    @server.tool(annotations=LOCAL_WRITE)
    def set_photo(
        run: str,
        source_id: str,
        view: PhotoView,
        use: PhotoUse | None = None,
        cutout: Cutout | None = None,
    ) -> SourceAdded:
        """Correct a machine photo already added: its view, its use, or how the generator cuts
        the machine out of it, before generate_geometry (refused after). Gives the photo's whole
        entry: leaving out use or cutout resets them to the default.
        - cutout (decision 0029): without it, the generator keeps the photo's most salient
          object, which in a lab is often a sign, a box or a monitor in front of the machine.
          Coordinates are fractions (0 to 1) of the photo turned upright, from its top left.
          {"method": "sam", "box": [x0, y0, x1, y1], "points": [{"x", "y", "keep"}]}: Segment
          Anything inside the box; points with keep true on the machine, keep false on what to
          leave out. {"method": "crop", "box": [...]}: the automatic removal inside the box only.
          {"method": "mask", "mask": "<PNG in the data folder>"}: a mask a person drew, white or
          opaque on the machine. {"method": "auto", "edits": [...]}: the automatic removal, with
          edits on it. "min_piece" (default 0.02): separate pieces smaller than this share of
          the largest are dropped, after the edits; 0 keeps all.
        - cutout "edits" (decision 0041), on any method, drawn in order, a later one winning:
          {"op": "add" or "remove", "points": [[x, y], ...], "note": "what it covers"} is a
          polygon (3 points or more); with "width" (a fraction of the photo's width, at most
          0.2) it is a line through the points (2 or more): a cable, a hose. Polygons are hard
          to place by eye on a busy photo: after a few boxes and points, ask the user to draw
          the cut-out in the dashboard (the job's page, "Edit the cut-out"), or to skip.
        Check the result with preview_cutouts before generating."""
        with guarded():
            photo = InputPhoto.model_validate(
                {"view": view, "use": use, "cutout": cutout.model_dump() if cutout else None}
            )
            run_dir = ws.run_dir(run)
            request = ws.set_photo(run_dir, source_id, photo)
            source = next(s for s in request.sources if s.source_id == source_id)
            return SourceAdded(
                run=run,
                source=source,
                inputs=[s.source_id for s in request.sources],
                generator_input=generator_input(check_photos(request.sources, request.photos)),
            )

    @server.tool(annotations=LOCAL_WRITE)
    def preview_cutouts(run: str) -> CutoutPreview:
        """Cut the machine out of the photos the generator will get, and of evidence photos
        given a cutout, as the generator would, without generating (seconds; decision 0029).
        Writes <run>/cutouts/ (prepared PNGs and sheet.png), overwriting an earlier preview.
        Open the sheet: if a cut-out keeps what stands in front of the machine or loses part of
        it, give the photo a cutout with set_photo and preview again. Before generate_geometry,
        always ask the person to look at the cut-outs at review_page (each photo's card greys
        what its cut-out leaves out) and to confirm, draw or skip (decision 0044)."""
        with guarded():
            run_dir = ws.run_dir(run)
            request = ws.request(run_dir)
            pipeline = PipelineB(generator_factory(), data_dir, run_dir, photos=request.photos)
            done = pipeline.preview_cutouts(request.sources, run_dir / CUTOUTS_DIR)
            return CutoutPreview(
                run=run,
                sheet=str(done.sheet),
                photos=[describe_cutout(name, info) for name, info in done.done.items()],
                seconds=done.seconds,
                review_page=job_page(run_dir),
            )

    # ----------------------------------------------------------------- video frames (0042)
    @server.tool(annotations=LOCAL_WRITE)
    def preview_video_frames(
        run: str,
        video: str,
        every_s: float = 1.0,
        start_s: float = 0.0,
        end_s: float | None = None,
    ) -> FramesPreview:
        """Show a video of the run as frames (decision 0042): writes <run>/frames/<video>.png,
        a frame every every_s seconds from start_s to end_s, each the sharpest within 0.25 s of
        its time (the frame add_video_frame would take), labelled '#n time' with its sharpness
        as a share of the clip's median; under half is blurred, framed in red. The first call
        decodes the whole video (seconds for a phone clip, needs ffmpeg) and keeps the scan.
        Open the sheet, find where the camera stood for each view you want (the whole machine
        in frame, sharp, nothing in front), then add_video_frame at that time."""
        with guarded():
            run_dir = ws.run_dir(run)
            done = video_sheet(ws, run_dir, video, every_s, start_s, end_s)
            tiles = [
                FrameTile(
                    number=n,
                    time_s=round(p.frame.time_s, 3),
                    sharpness_pct=round(p.share * 100),
                    blurred=p.blurred,
                )
                for n, p in enumerate(done.picks, start=1)
            ]
            blurred = sum(t.blurred for t in tiles)
            return FramesPreview(
                run=run,
                video=video,
                sheet=str(done.sheet),
                duration_s=round(done.scan.duration_s, 3),
                frames_in_video=len(done.scan.frames),
                blurred_share=round(done.blurred_share, 3),
                tiles=tiles,
                seconds=done.seconds,
                review_page=job_page(run_dir),
                note=f"{len(tiles)} frames shown, {blurred} of them blurred. Next: add_video_frame "
                "with a tile's time and the view in the operator's words.",
            )

    @server.tool(annotations=LOCAL_WRITE)
    def add_video_frame(
        run: str,
        video: str,
        time_s: float,
        view: PhotoView,
        use: PhotoUse | None = None,
        sharpest_within_s: float = SHARPEST_WITHIN_S,
        source_id: str | None = None,
    ) -> FrameAdded:
        """Take a frame of the run's video as a machine photo (decision 0042): the sharpest
        frame within sharpest_within_s of time_s (0: the nearest frame), saved full size as a
        PNG under machines/<machine>/inputs/frames/<clip>/ with its SOURCES.md row (the video,
        its SHA-256, the frame's time and the ffmpeg build), and added to the request with its
        view and use as add_input adds a photo (decision 0022: the operator's words; one frame
        per view for the generator, all sides or all corners). The photo's entry keeps the video
        and time. Then preview_cutouts, set_photo and the rest as for any photo. Refused once
        the run has generated."""
        with guarded():
            run_dir = ws.run_dir(run)
            done = take_video_frame(
                ws, run_dir, video, time_s, view, use, sharpest_within_s, source_id
            )
            entry = done.request.photos[done.source.source_id]
            p = done.pick
            plan = check_photos(done.request.sources, done.request.photos)
            return FrameAdded(
                run=run,
                source=done.source,
                view=entry.view,
                use=entry.use,
                asked_s=time_s,
                time_s=round(p.frame.time_s, 6),
                sharpness_pct=round(p.share * 100),
                blurred=p.blurred,
                nearby=p.nearby,
                nearby_blurred=p.nearby_blurred,
                already_filed=done.saved.already_saved,
                inputs=[s.source_id for s in done.request.sources],
                generator_input=generator_input(plan),
            )

    @server.tool(annotations=LOCAL_WRITE)
    def track_video_frames(
        run: str,
        video: str,
        from_photo: str | None = None,
        prompt: Literal["sam", "mask"] = "sam",
        at_s: float | None = None,
        box: list[float] | None = None,
        points: list[CutoutPoint] | None = None,
        start_s: float = 0.0,
        end_s: float | None = None,
        use_for_photos: list[str] | None = None,
    ) -> TrackReport:
        """Follow the machine through the run's video with SAM 2 from one prompt (decision
        0043; about 90 s for a 30 s 4K clip, on the GPU). The prompt is either from_photo, a
        photo of the run taken from this video, with prompt "mask" (its cut-out as the last
        preview_cutouts made it, edits included: the best prompt, measured at IoU 0.88-0.95
        on the TM-1's other frames) or prompt "sam" (its SAM box and points, edits left out);
        or at_s with a box [x0, y0, x1, y1] and points, fractions of the upright frame as in a
        cutout. A mask is kept for every photo of the run taken from this video (named by its
        source id). use_for_photos: those photos' cut-outs become the tracked mask (method
        "mask"; their own cut-outs and edits are replaced), so give them after you have checked
        the sheet. Writes <run>/tracks/<video>_<NNN>/, never overwritten. Then preview_cutouts:
        a tracked mask can keep something that stands in front of the machine (a sign panel did
        on the TM-1): draw a remove edit on it with set_photo, or ask the user to."""
        with guarded():
            run_dir = ws.run_dir(run)
            done = track_video(
                ws,
                run_dir,
                video,
                tracker_factory(),
                from_photo=from_photo,
                prompt=prompt,
                at_s=at_s,
                box=tuple(box) if box is not None else None,  # type: ignore[arg-type]
                points=[p.model_dump(mode="json") for p in points or []],
                start_s=start_s,
                end_s=end_s,
            )
            used = list(use_for_photos or [])
            if used:
                use_tracked_masks(ws, run_dir, done, used)
            frames = {
                f["pts"]: f
                for f in json.loads((done.folder / "frames.json").read_text(encoding="utf-8"))
            }
            masks = [
                TrackedMask(
                    name=name,
                    time_s=round(k["time_s"], 3),
                    mask=k["mask"],
                    kept_share=k["kept_share"],
                    edges=frames.get(k["pts"], {}).get("edges", []),
                    used_for_photo=name in used,
                )
                for name, k in done.kept.items()
            ]
            where = done.record["prompt"]
            return TrackReport(
                run=run,
                video=video,
                folder=ws.relative(done.folder),
                sheet=str(done.sheet),
                prompt=f"{where['kind']} at {where['time_s']:.3f} s"
                + (f" (photo {from_photo})" if from_photo else ""),
                frames_tracked=done.record["frames_tracked"],
                seconds=done.record["seconds"],
                review_page=job_page(run_dir),
                masks=masks,
                note=(
                    f"{len(used)} photo(s) now cut out by the tracked mask; preview_cutouts next."
                    if used
                    else "Open the sheet; then use_for_photos (or set_photo with method 'mask' "
                    "and a mask above) for the photos whose tracked mask is right."
                ),
            )

    @server.tool(annotations=LOCAL_WRITE)
    def pick_video_frames(
        run: str,
        video: str,
        track: str | None = None,
        count: int = DEFAULT_PICK_COUNT,
        start_s: float | None = None,
        end_s: float | None = None,
    ) -> FramePicksReport:
        """Propose frames of the run's video from a SAM 2 track's masks (decision 0043, 6(c)):
        the tracked span is cut into count equal windows of time (a stand-in for the angle round
        the machine; the clip has no camera pose) and each gives its sharp frame where the
        least of the machine runs off the frame, the larger in frame on a tie. track: a folder
        name under <run>/tracks/ (default: the video's newest; make one with
        track_video_frames, a box on the clearest frame is enough). Writes
        <run>/frames/<video>_picks.png, and each pick on its own for the job's page; adds
        nothing. Open the sheet, name each pick's view in the operator's words, ask the user to
        review them at review_page by their numbers (decisions 0042's update, 0044), then
        add_video_frame at each time_s with sharpest_within_s 0. Frames filed after the
        track have no tracked mask: track again from one of them with prompt "mask" and
        use_for_photos, or cut them out as any photo."""
        with guarded():
            run_dir = ws.run_dir(run)
            done = pick_track_frames(
                ws, run_dir, video, track=track, count=count, start_s=start_s, end_s=end_s
            )
            picks, tile = [], 0
            for p in done.picks:
                f = p.frame
                if f is not None:
                    tile += 1
                picks.append(
                    PickedFrame(
                        tile=tile if f is not None else None,
                        window_s=list(p.window),
                        time_s=round(f.time_s, 6) if f else None,
                        share_pct=round(f.share * 100, 1) if f else None,
                        border_pct=round(f.border * 100, 1) if f and f.border is not None else None,
                        edges=list(f.edges) if f else [],
                        sharpness_pct=round(p.sharpness_share * 100) if f else None,
                        whole=p.whole,
                        reason=p.reason,
                    )
                )
            found = sum(p.frame is not None for p in done.picks)
            return FramePicksReport(
                run=run,
                video=video,
                track=ws.relative(done.track),
                sheet=str(done.sheet) if done.sheet else None,
                frames_tracked=done.frames_tracked,
                review_page=job_page(run_dir),
                picks=picks,
                note=f"{found} of {len(picks)} windows gave a frame. Proposals only: name their "
                "views, ask the user to review them at review_page by number (#n), then "
                "add_video_frame at each time_s with sharpest_within_s 0.",
            )

    # -------------------------------------------------------------------- reading notes
    @server.tool(annotations=LOCAL_WRITE)
    def add_reference_source(
        run: str,
        source_id: str,
        kind: Literal["url", "file", "user_input"],
        uri: str,
        title: str,
        input_type: InputType | None = None,
        retrieved_at: datetime | None = None,
        local_copy: str | None = None,
        license_note: str | None = None,
    ) -> SourceAdded:
        """Record a document the facts come from, so add_fact and identify_machine can cite
        it. kind "url": uri is the URL, and local_copy (relative to the data folder) is the
        copy read, which gets hashed. kind "file": uri is a file in the data folder. kind
        "user_input": uri is "user", for something a person said. retrieved_at is when it was
        read or downloaded (defaults to now)."""
        with guarded():
            run_dir = ws.run_dir(run)
            sha256 = None
            if kind == "file":
                file = ws.data_file(uri)
                uri, sha256 = ws.relative(file), sha256_of(file)
            elif local_copy is not None:
                sha256 = sha256_of(ws.data_file(local_copy))
            if kind == "user_input":
                uri = "user"
            source = Source(
                source_id=source_id,
                kind=kind,
                input_type=input_type,
                uri=uri,
                title=title,
                sha256=sha256,
                retrieved_at=when(retrieved_at),
                license_note=license_note,
            )

            def add(data: dict[str, Any]) -> None:
                if any(s["source_id"] == source_id for s in data["sources"]):
                    raise WorkspaceError(f"the reference facts already have {source_id!r}")
                data["sources"].append(source.model_dump(mode="json"))

            reference = save_notes(run_dir, add)
            return SourceAdded(
                run=run, source=source, inputs=[s.source_id for s in reference.sources]
            )

    @server.tool(annotations=LOCAL_WRITE)
    def identify_machine(
        run: str,
        manufacturer: str,
        model: str,
        confidence: float,
        citations: list[Citation],
        category: str | None = None,
        aliases: list[str] | None = None,
    ) -> ReferenceSummary:
        """Record who made the machine and which model it is, citing the reference sources
        that say so (quote them). Replaces an earlier identity."""
        with guarded():
            run_dir = ws.run_dir(run)
            need_reference(run_dir)
            identity = MachineIdentity(
                manufacturer=manufacturer,
                model=model,
                category=category,
                aliases=aliases or [],
                confidence=confidence,
                citations=citations,
            )

            def set_identity(data: dict[str, Any]) -> None:
                data["identity"] = identity.model_dump(mode="json")

            return summary(run_dir, save_notes(run_dir, set_identity))

    @server.tool(annotations=LOCAL_WRITE)
    def add_fact(
        run: str,
        key: str,
        value: float | int | str | bool,  # noqa: PYI041 - keeps integer facts as integers
        confidence: float,
        citations: list[Citation],
        unit: str | None = None,
        original: str | None = None,
        replace: bool = False,
    ) -> ReferenceSummary:
        """Record one specification value with its sources. Use SI units ("m", "rad/s", "kg"),
        and keep the value as written in `original`. Cite with a locator (page, view, table) and
        a short verbatim quote. Pipeline B uses `center_height` (m) to scale the model,
        `max_spindle_speed` (rad/s) for the joint, and `overall_width`, `overall_height`,
        `overall_depth` (m) for size checks. Mark your own reasoning [INFERENCE]."""
        with guarded():
            run_dir = ws.run_dir(run)
            need_reference(run_dir)
            fact = Fact(
                key=key,
                value=value,
                unit=unit,
                original=original,
                confidence=confidence,
                citations=citations,
            )

            def put(data: dict[str, Any]) -> None:
                facts = [f for f in data["facts"] if f["key"] != key]
                if len(facts) != len(data["facts"]) and not replace:
                    raise WorkspaceError(f"fact {key!r} exists; pass replace=true to change it")
                data["facts"] = [*facts, fact.model_dump(mode="json")]

            return summary(run_dir, save_notes(run_dir, put))

    @server.tool(annotations=LOCAL_WRITE)
    def add_control(
        run: str,
        behavior_id: str,
        name: str,
        kind: Literal[
            "state_machine", "command_set", "lookup_table", "program_interpreter", "other"
        ],
        description: str,
        confidence: float,
        citations: list[Citation],
        drives_joints: list[str] | None = None,
        spec: dict[str, Any] | None = None,
    ) -> ReferenceSummary:
        """Record how the machine is controlled (for example its indexing program), citing
        the manual. Pipeline B's joint is named "spindle_rotation"; list it in drives_joints
        if this behaviour moves the spindle. spec holds structured details (units in the key
        names, for example step_size_deg). To make the twin run a program (success level 3,
        decision 0016), use kind "program_interpreter" and put the program in
        spec["program"]["rows"], one row per step as the manual prints it: [step,
        step_size_deg, feed_deg_s (or the Step# for G96), loop_count, g_code], for example the
        manual's programming examples. It is checked now, and the build writes a program folder
        for Isaac Sim. A robot arm's program in igus Robot Control's own XML (decision 0033)
        goes in spec["program"] as {"format": "irc_xml", "xml": the .xml file's text, "axes":
        {"A1": joint id, ..., "A6": joint id}}: Joint moves (a1-a6 in degrees, velPercent,
        acc), Wait, Output and an endless Loop; linear moves are refused. LinkerBot SDK calls
        for an L20 right hand (decision 0038) go in spec["program"] as {"format":
        "linkerhand_sdk", "hand_joint": "L20", "hand_type": "right", "slots": {SDK slot: joint
        id, the 16 driven joints}, "calls": [{"call": "set_speed", "speed": 5 values},
        {"call": "finger_move", "pose": 20 values}, {"call": "sleep", "seconds": s}]}, values
        0-255 as the SDK takes them (packaged example: linkerhand-l20-test-grasp). A Haas mill
        program in G and M codes (decisions 0035, 0036) goes in spec["program"] as {"format":
        "haas_gcode", "text": the program as the manual prints it, "machine": {"axes": {"X":
        {"joint_id", "direction": Haas's + as the tool's motion against the work in the twin's
        frame, "home": "plus_end" or "minus_end"}, "Y": ..., "Z": ...}, "rotary" (A, B; a
        trunnion only), "tool_part", "work_part", "spindle", "carousel", "pockets"}, "setup":
        {"units", "work_offsets", "tools", "stock_height", "start_pocket", "why": the reasons,
        stand-ins labelled}}; each axis's sliding joint needs limits and a cited top speed (its
        rapid). Packaged example: haas-o40001-basic-program. A manual machine
        (decision 0025; docs/agent-procedure.md) takes three: a "state_machine" switch (spec
        inputs, on_when, start_input, off_why, not_described), a "lookup_table" of speeds
        (spec joint, switch, rows of rpm, initial_rpm, change_only_when, run_up_s,
        coast_down_s) and a "command_set" of the operator's commands with scenarios (spec
        switch, speed, quill, commands, scenarios, default_scenario), each checked here;
        the build then writes a controls folder with live controls for Isaac Sim."""
        with guarded():
            run_dir = ws.run_dir(run)
            need_reference(run_dir)
            behavior = ControlBehavior(
                behavior_id=behavior_id,
                name=name,
                kind=kind,
                description=description,
                drives_joints=drives_joints or [],
                spec=spec or {},
                confidence=confidence,
                citations=citations,
            )
            if runnable_behaviors([behavior]):
                check_program(behavior)  # refuses a program that cannot run (0016, 0033)

            def put(data: dict[str, Any]) -> None:
                kept = [b for b in data["control"] if b["behavior_id"] != behavior_id]
                check_behavior(behavior, [ControlBehavior.model_validate(b) for b in kept])
                data["control"] = [*kept, behavior.model_dump(mode="json")]

            return summary(run_dir, save_notes(run_dir, put))

    @server.tool(annotations=LOCAL_WRITE)
    def add_issue(
        run: str,
        severity: Literal["info", "warning", "error"],
        message: str,
        ref: str | None = None,
    ) -> ReferenceSummary:
        """Record something a reviewer should know: a disagreement between sources, an
        assumption, a doubt. ref names the fact, part or joint concerned."""
        with guarded():
            run_dir = ws.run_dir(run)
            need_reference(run_dir)
            issue = Issue(severity=severity, message=message, ref=ref)

            def put(data: dict[str, Any]) -> None:
                data["issues"].append(issue.model_dump(mode="json"))

            return summary(run_dir, save_notes(run_dir, put))

    @server.tool(annotations=LOCAL_WRITE)
    def correct_issue(
        run: str,
        number: int,
        severity: Literal["info", "warning", "error"] | None = None,
        message: str | None = None,
        ref: str | None = None,
        withdraw: bool = False,
    ) -> ReferenceSummary:
        """Correct or withdraw an issue in the reading notes, before the twin is built: one that
        turned out wrong, or went stale when a later change fixed what it described (v10's and
        v11's note of a flap that v10's cuts removed). `number` is its place in the summary's
        issue_list, from 1. Give only what changes; ref="" clears what it concerns. withdraw
        takes it out, which renumbers the ones after it. Only issues added with add_issue are
        here: the build's own (stand-ins, patches, checks) come from the spec and cannot be
        corrected, only made unneeded. A built twin's issues are part of its record for good."""
        with guarded():
            run_dir = ws.run_dir(run)
            need_reference(run_dir)
            changes = {
                k: v
                for k, v in (("severity", severity), ("message", message), ("ref", ref))
                if v is not None
            }
            if withdraw and changes:
                raise ToolError("withdraw an issue, or correct it, not both")
            if not withdraw and not changes:
                raise ToolError("nothing to correct: give severity, message or ref, or withdraw")
            if "ref" in changes and changes["ref"] == "":
                changes["ref"] = None
            if message is not None and not message.strip():
                raise ToolError("an issue needs a message: withdraw it instead")

            def put(data: dict[str, Any]) -> None:  # after the refusal of a built run
                held = len(data["issues"])
                if not 1 <= number <= held:
                    raise ToolError(f"no issue {number}: the notes hold {held}, numbered from 1")
                if withdraw:
                    del data["issues"][number - 1]
                else:
                    data["issues"][number - 1] |= changes

            return summary(run_dir, save_notes(run_dir, put))

    # ---------------------------------------------------------------------------- geometry
    @server.tool(annotations=LOCAL_WRITE)
    def generate_geometry(run: str) -> GenerationReport:
        """Turn the run's photos into a mesh with the image-to-3D generator (about a minute on
        the GPU), or reuse the mesh this run already made. One photo runs the single-image
        model; two to four (each with a view) run the multi-view model. Renders six views of
        it; open the PNG to see how the generator's axes sit before calling inspect_geometry.
        Corner photos make a mesh turned about 45 deg (expected_turn_deg): measure the turn
        with inspect_geometry and pass it as yaw_deg there and to add_joint."""
        with guarded():
            run_dir = ws.run_dir(run)
            reused = (run_dir / GENERATOR_DIR / GENERATOR_RECORD).is_file()
            request = ws.request(run_dir)
            pipeline = PipelineB(generator_factory(), data_dir, run_dir, photos=request.photos)
            plan = pipeline.plan(request.sources)
            generated = pipeline.generate(request.sources)
            mesh = load_mesh(generated.mesh_path)
            views = render_views(mesh, run_dir / INSPECT_DIR)["sheet"]
            sides = plan.sides()
            return GenerationReport(
                run=run,
                mesh_file=ws.relative(generated.mesh_path),
                faces=len(mesh.faces),
                reused=reused,
                generator=f"{generated.generator.name} {generated.generator.version}",
                seconds=generated.seconds,
                peak_vram_gb=generated.peak_vram_gb,
                views=str(views),
                grid=plan.grid,
                photos=[f"{f.slot} = {f.source.source_id} ({f.view})" for f in plan.fed],
                expected_turn_deg=plan.expected_turn_deg,
                sides_guessed=None if sides is None else list(sides[2]),
            )

    @server.tool(annotations=LOCAL_WRITE)
    def inspect_geometry(
        run: str,
        up: AxisName,
        front: AxisName,
        window: float | None = None,
        circle_x: list[float] | None = None,
        yaw_deg: float = 0.0,
    ) -> InspectionReport:
        """Orient the generated mesh (the generator axis that points up, and the one the spindle
        faces) and measure it in twin axes: x front, y left (the machine's own left), z up, in
        model units. Read `warnings` first.
        - yaw_deg: where the machine's front points after orienting, from +x towards +y; the
          mesh is turned back by it. Corner photos put it near +45 (generate_geometry's
          expected_turn_deg). footprint_deg, the base footprint's long axis, is near 0 or 90
          once the mesh is square; plan_deg, the further turn that gives the outline seen from
          above its smallest rectangle, is near 0. Where footprint_deg is None (a foot under
          the body), turn by plan_deg. Check the views too: neither tells front from back.
        - tip_slabs: the axis (y, z) from thin slabs behind the mesh's front-most point. Right
          only if the spindle is the front-most part (a nose, as on the HA5C).
        - circle_scan: a circle fitted to the surface in slices over the front of the mesh;
          `round` fits show where a round part (platter, nose, disc) is and its centre.
        - circle_x: if the warnings say the tip slabs measured something else (base feet, a
          bracket), inspect again with x positions inside the round moving part; their round
          fits' centre becomes the axis (axis_source "circle_fits").
        - profile: how far the surface reaches from the axis in use along x (samples within
          `window`): where the body's front face, any flange and the spindle are.
        Open the returned views PNG."""
        with guarded():
            run_dir = ws.run_dir(run)
            result = inspect_mesh(
                generated_mesh(run_dir),
                run_dir / "inspect_oriented",
                up,
                front,
                window,
                circle_x,
                yaw_deg,
            )
            lowest = result.bounds[0][2]
            return InspectionReport(
                run=run,
                views=str(result.views),
                faces=result.faces,
                bounds_min=result.bounds[0],
                bounds_max=result.bounds[1],
                warnings=result.warnings,
                tip_slabs=[
                    TipSlabReport(
                        depth=s.depth,
                        vertices=s.count,
                        axis_yz=s.axis_yz,
                        radius=s.radius,
                        extent_yz=s.extent_yz,
                    )
                    for s in result.tip
                ],
                circle_scan=[circle_report(f) for f in result.circle_scan],
                circle_fits=[circle_report(f) for f in result.circle_fits],
                axis_source=result.axis_source or "tip_slabs",
                axis_yz=result.axis_yz,
                axis_height_above_lowest=(
                    result.axis_yz[1] - lowest if result.axis_yz is not None else None
                ),
                window=result.window,
                profile=[
                    ProfileSliceReport(x=s.t, r_max=s.radius, samples=s.count)
                    for s in result.profile
                ],
                yaw_deg=result.yaw_deg,
                footprint_deg=result.footprint_deg,
                plan_deg=result.plan.deg if result.plan else None,
                plan_area_now=result.plan.area_now if result.plan else None,
                plan_area_smallest=result.plan.area_smallest if result.plan else None,
            )

    @server.tool(annotations=READ_ONLY)
    def fit_circles(
        run: str,
        up: AxisName,
        front: AxisName,
        along: Literal["x", "y", "z"] | tuple[float, float, float],
        at: list[float],
        yaw_deg: float = 0.0,
        within: dict[Literal["x", "y", "z"], tuple[float, float]] | None = None,
    ) -> CirclesReport:
        """Fit a circle to the oriented mesh's surface in a thin slice across `along` at each
        position in `at` (model units, after orienting and turning by yaw_deg, as
        inspect_geometry): where a round part's axis is when it is not along +x, such as a
        column, a quill or a guard along z, or a hub along y. `round` fits are the ones to
        trust; a fit's centre is a point in the twin's axes, a joint's `point` or a cut
        cylinder's centre. Several slices along one part agree when it is straight.

        For a part at an angle (an arm's link), `along` can be a direction, [dx, dy, dz]: a
        slice across an axis cuts a slanted round part in an ellipse. A position in `at` is
        then the distance along the unit direction from the origin (a point p is in the slice
        when p . direction = position). `within` keeps only the surface inside a box, as ranges
        on some of the twin's axes, {"x": [lo, hi], "z": [lo, hi]} (model units): use it when a
        slice crosses several parts and the part to measure is not the largest."""
        with guarded():
            run_dir = ws.run_dir(run)
            mesh = transformed(
                load_mesh(generated_mesh(run_dir)), orientation_matrix(up, front, yaw_deg)
            )
            direction = direction_of(along)
            box = box_within(within)
            fits = [
                CircleAlongReport(
                    position=fit.x,
                    samples=fit.samples,
                    centre=centre,
                    radius=fit.radius,
                    rms=fit.rms,
                    coverage=fit.coverage,
                    round=fit.round,
                )
                for fit, centre in fit_circles_across(mesh, direction, at, box=box)
            ]
            return CirclesReport(
                run=run,
                along=along,
                within={axis: (lo, hi) for axis, (lo, hi) in within.items()} if within else None,
                fits=fits,
            )

    def generator_input(plan: PhotoPlan | None) -> str:
        if plan is None:
            return "no photo for the generator yet"
        model = "single-image model" if plan.grid == "single" else f"multi-view model, {plan.grid}"
        fed = ", ".join(f"{f.slot} = {f.source.source_id}" for f in plan.fed)
        return f"{model}: {fed}; evidence: {len(plan.evidence)} photo(s)"

    def circle_report(fit: CircleFit) -> CircleFitReport:
        return CircleFitReport(
            x=fit.x,
            samples=fit.samples,
            centre_yz=fit.centre_yz,
            radius=fit.radius,
            inliers=fit.inliers,
            rms=fit.rms,
            coverage=fit.coverage,
            round=fit.round,
        )

    def spec_status(run: str, run_dir: Path) -> SpecStatus:
        state = ws.spec_state(run_dir)
        if state.kind == "parts":
            spec = state.spec if isinstance(state.spec, PartsSpec) else None
            pieces = ws.parts_pieces(run_dir)
            return SpecStatus(
                run=run,
                kind="parts",
                parts_set=list(state.parts),
                complete=spec is not None,
                spec=None,
                problem=state.problem,
                parts={p["part_id"]: p["kind"] for p in pieces.get("parts", {}).values()},
                joints=[
                    f"{j['joint_id']}: {j['joint_type']}, {j['parent']} -> {j['child']}"
                    for j in pieces.get("joints", {}).values()
                ],
                cuts=[f"{c['part']}: {len(c['shapes'])} shape(s)" for c in pieces.get("cuts", [])],
                note=(
                    "The geometry spec is complete; check it with preview_twin."
                    if spec is not None
                    else f"Not a spec yet: {state.problem}."
                ),
            )
        missing = [p for p in ("joint", "scale") if p not in state.parts]
        note = (
            "The geometry spec is complete; check it with preview_twin."
            if state.spec is not None and not missing
            else f"Still to set: {', '.join(missing)}."
        )
        return SpecStatus(
            run=run,
            kind=state.kind,
            parts_set=list(state.parts),
            complete=not missing,
            spec=state.spec if not isinstance(state.spec, PartsSpec) else None,
            note=note,
        )

    def need_spec(run_dir: Path) -> None:
        state = ws.spec_state(run_dir)
        if state.spec is None:
            how = state.problem if state.kind == "parts" else "call add_joint and set_scale"
            raise ToolError(f"the geometry spec is not complete: {how}")

    def cited_metres(run_dir: Path, key: str) -> float:
        fact = need_reference(run_dir).fact(key)
        if fact is None or fact.unit != "m" or isinstance(fact.value, bool | str):
            raise ToolError(f"record the cited fact '{key}' in m first (add_fact)")
        return float(fact.value)

    @server.tool(annotations=LOCAL_WRITE)
    def add_joint(
        run: str,
        up: AxisName,
        front: AxisName,
        spindle_axis_yz: tuple[float, float],
        spindle_radius: float,
        spindle_start_x: float,
        method: str,
        decided_by: str = "Claude Code (agent)",
        yaw_deg: float = 0.0,
    ) -> SpecStatus:
        """Define the spindle joint, in the model units of inspect_geometry (after orienting,
        and after turning by yaw_deg, the value inspect_geometry was given).
        The spindle part is every face within spindle_radius of the axis through
        (y, z) = spindle_axis_yz and in front of x = spindle_start_x, where the joint sits.
        The joint turns about +x. `method` says how you chose these values (cite the
        measurements, and mark judgement [INFERENCE]); it becomes part of a cited source."""
        with guarded():
            run_dir = ws.run_dir(run)
            ws.set_spec_part(
                run_dir,
                "joint",
                {
                    "up": up,
                    "front": front,
                    "spindle_axis_yz": list(spindle_axis_yz),
                    "spindle_radius": spindle_radius,
                    "spindle_start_x": spindle_start_x,
                    "yaw_deg": yaw_deg,
                    "decided_by": decided_by,
                    "method": method,
                },
            )
            return spec_status(run, run_dir)

    @server.tool(annotations=LOCAL_WRITE)
    def set_scale(run: str, base_z: float | None = None) -> SpecStatus:
        """Scale the model from the cited `center_height` fact (the spindle axis height above
        the base, in m), so the scale traces to a document. base_z is the base plane in model
        units; leave it out to use the mesh's lowest point (check it is the flat base)."""
        with guarded():
            run_dir = ws.run_dir(run)
            fact = need_reference(run_dir).fact(SCALE_FACT)
            if fact is None or fact.unit != "m" or isinstance(fact.value, bool | str):
                raise ToolError(f"record the cited fact '{SCALE_FACT}' in m first (add_fact)")
            value = float(fact.value)
            base = "the lowest point" if base_z is None else f"z = {base_z}"
            ws.set_spec_part(
                run_dir,
                "scale",
                {
                    "center_height_m": value,
                    "base_z": base_z,
                    "note": (
                        f"the cited '{SCALE_FACT}' ({value} m) over the axis height above {base}."
                    ),
                },
            )
            return spec_status(run, run_dir)

    # ------------------------------------------------------------- a several-part spec (0028)
    def parts_preview(run: str, run_dir: Path, spec: PartsSpec, photos: bool) -> PartsPreviewReport:
        prepared = run_dir / GENERATOR_DIR / "prepared" if photos else None
        preview = preview_parts_spec(
            generated_mesh(run_dir),
            spec,
            ws.reference(run_dir),
            run_dir / PARTS_PREVIEW_DIR,
            prepared,
        )
        m = preview.model
        seams = {s.part: s for s in m.seams}
        return PartsPreviewReport(
            run=run,
            scale_m_per_unit=m.scale_factor,
            scale_measured_model_units=m.scale_measured_model_units,
            overall_extents_m=m.overall_extents_m,
            parts=[
                PartPreview(
                    part_id=p.part_id,
                    kind=p.kind,
                    faces=p.faces,
                    pieces=seams[p.part_id].pieces if p.part_id in seams else None,
                    stray_faces=seams[p.part_id].stray_faces if p.part_id in seams else None,
                    bounds_m=p.bounds_m,
                )
                for p in m.parts
            ],
            removed_faces=m.removed_faces,
            joints=[
                JointPreview(joint_id=j.joint_id, axis=j.axis, origin_m=j.origin_m)
                for j in m.joints
            ],
            photos=[
                f"{f.slot}: azimuth {f.fit.azimuth_deg:+.1f} deg (slot implies "
                f"{f.expected_azimuth_deg:+.1f}), elevation {f.fit.elevation_deg:.1f}, "
                f"silhouette IoU {f.fit.iou:.3f}"
                for f in preview.photos
            ],
            size_checks=preview.size_checks,
            issues=preview.issues,
            holes=[
                HoleReport(
                    part=h.part, centre=h.centre, size=h.size, edges=h.edges, across=list(h.across)
                )
                for h in preview.holes
            ],
            views={name: str(path) for name, path in preview.views.items()},
        )

    @server.tool(annotations=LOCAL_WRITE)
    def set_spec_frame(
        run: str,
        up: AxisName,
        front: AxisName,
        origin_xy: tuple[float, float],
        fixed_part: str,
        method: str,
        yaw_deg: float = 0.0,
        base_z: float | None = None,
        hold_drive: HoldDrive | None = None,
        self_collision: Literal["off", "check", "on"] = "off",
        decided_by: str = "Claude Code (agent)",
    ) -> SpecStatus:
        """Start or change a spec of several parts and joints (decision 0027): how the mesh is
        turned into the twin's axes (up, front and yaw_deg as for inspect_geometry: x front,
        y the machine's own left, z up), the twin's origin (on the base plane, base_z or the
        lowest point, under origin_xy in model units: the spindle's axis on a drill press), the
        part that stays fixed and keeps every face no cut takes, and `method`: how the spec was
        made, from which measurements and photos ([INFERENCE] for judgement). `hold_drive`
        (decision 0032) holds driven joints stiffer than the exporter's default (stiffness 100,
        damping 20), for an arm whose links sag under gravity: stiffness 10000 and damping 200,
        with `why`. `self_collision`: parts no joint joins pass through each other ("off",
        decision 0017), get a check file where they collide ("check"), or collide in the twin
        ("on", once a person's check of that file shows no jam). Then set_cut_list,
        set_spec_part and set_spec_joint for each, set_scale_length."""
        with guarded():
            run_dir = ws.run_dir(run)
            frame = {
                "up": up,
                "front": front,
                "yaw_deg": yaw_deg,
                "origin_xy": list(origin_xy),
                "base_z": base_z,
                "fixed_part": fixed_part,
                "hold_drive": hold_drive.model_dump() if hold_drive else None,
                "self_collision": self_collision,
                "decided_by": decided_by,
                "method": method,
            }
            ws.set_parts_piece(run_dir, "frame", frame)
            return spec_status(run, run_dir)

    @server.tool(annotations=LOCAL_WRITE)
    def set_cut_list(run: str, cuts: list[PartCut]) -> SpecStatus:
        """Set the ordered cut list (decision 0023), replacing the last one: each entry gives a
        part (cut or removed) shapes in model units on the oriented mesh, and a note naming its
        evidence. A face goes to the first entry whose shape holds its centre; faces no entry
        takes stay with the fixed part. An entry for the fixed part early in the list keeps its
        faces out of later shapes (a wall behind a removed handle). Shapes: a cylinder (point,
        axis, radius, start and end along the axis from the point) or a box (min, max)."""
        with guarded():
            run_dir = ws.run_dir(run)
            ws.set_parts_piece(run_dir, "cuts", [c.model_dump(mode="json") for c in cuts])
            return spec_status(run, run_dir)

    @server.tool(annotations=LOCAL_WRITE)
    def set_spec_part(run: str, part: SpecPart) -> SpecStatus:
        """Add a part, or replace the one with its part_id (decision 0027). kind:
        - cut: its faces come from the cut list. `patches` close holes that removed faces leave
          in it, each at a hole's centre from preview_twin's `holes` (model units);
        - removed: faces the cut list takes out of the twin (what a stand-in replaces), with why;
        - stand_in: a labelled shape for a part the mesh hides or gets wrong but that shows.
          `shape` sizes are in metres (cited sizes, or photo proportions scaled by a cited size
          in the same photo); `at` is in model units on the oriented mesh, `turn_deg` about +z;
          `citations` name the sizes and the photos it is matched to; `replaces` the removed
          part. A stand-in that does not move on its own needs a fixed joint to its part.
        `note` says what the part is and from which evidence; `inaccuracy` a known difference
        from the machine (a warning in the twin). Name a stand-in "Stand-in: ..."."""
        with guarded():
            run_dir = ws.run_dir(run)
            ws.set_parts_piece(run_dir, "parts", part.model_dump(mode="json"))
            return spec_status(run, run_dir)

    @server.tool(annotations=LOCAL_WRITE)
    def set_spec_joint(run: str, joint: SpecJoint) -> SpecStatus:
        """Add a joint, or replace the one with its joint_id (decision 0027): revolute,
        prismatic or fixed, from parent to child, along `axis` through `point` (model units on
        the oriented mesh; fit_circles finds round parts' axes). Limits are in contract units
        (rad or m) about the modelled pose. `mode` (driven, spring_return, locked, free),
        `adjustable_stop` and `follows` are the contract's v0.2.0 behaviour (decision 0020),
        each with citations; `max_velocity_fact` names a cited speed. `note` says how the axis
        and point were measured; `citations` what says it moves and how far."""
        with guarded():
            run_dir = ws.run_dir(run)
            ws.set_parts_piece(run_dir, "joints", joint.model_dump(mode="json"))
            return spec_status(run, run_dir)

    @server.tool(annotations=LOCAL_WRITE)
    def remove_spec_entry(run: str, piece: Literal["parts", "joints"], entry_id: str) -> SpecStatus:
        """Take a part or a joint out of a several-part spec, by its id."""
        with guarded():
            run_dir = ws.run_dir(run)
            ws.remove_parts_entry(run_dir, piece, entry_id)
            return spec_status(run, run_dir)

    @server.tool(annotations=LOCAL_WRITE)
    def set_scale_length(
        run: str,
        fact: str,
        how: str,
        measured_model_units: float | None = None,
        span: tuple[float, float] | None = None,
    ) -> SpecStatus:
        """Scale a several-part spec by any cited length (decision 0024): `fact` is a recorded
        fact in m (add_fact), and measured_model_units the same length measured on the oriented
        mesh, with `how` it was measured. For overall_depth, overall_width or overall_height,
        leave measured_model_units out: the pipeline measures the mesh's whole extent along x,
        y or z, or give `span`, the two ends the cited length spans along that axis (model
        units, oriented): from the floor (base_z) to the top, say, leaving out a foot under the
        floor or a strand past the top. Say in `how` what the cited length spans. The answer's
        scale_measured says what was measured and what the mesh reaches beyond it. Prefer the
        largest cited length whose two ends both show in the photos."""
        with guarded():
            run_dir = ws.run_dir(run)
            cited_metres(run_dir, fact)
            if measured_model_units is None and span is None and fact not in EXTENT_FACTS:
                raise ToolError(
                    f"give measured_model_units: the pipeline measures only {sorted(EXTENT_FACTS)}"
                )
            try:
                scale = ScaleReference(
                    fact=fact, measured_model_units=measured_model_units, span=span, how=how
                )
            except ValidationError as error:
                raise ToolError("; ".join(e["msg"] for e in error.errors())) from None
            ws.set_parts_piece(run_dir, "scale_length", scale.model_dump(mode="json"))
            status = spec_status(run, run_dir)
            return status.model_copy(update={"scale_measured": measured_note(run_dir, scale)})

    def measured_note(run_dir: Path, scale: ScaleReference) -> str:
        """What the scale measures on the oriented mesh, once the frame is set (tool gap 10)."""
        frame = ws.parts_pieces(run_dir).get("frame")
        if frame is None:
            return "Set the frame (set_spec_frame) to see what this length measures on the mesh."
        try:
            mesh = generated_mesh(run_dir)
        except FileNotFoundError:
            return "No generated mesh yet: generate_geometry first."
        oriented = transformed(
            load_mesh(mesh),
            orientation_matrix(frame["up"], frame["front"], frame.get("yaw_deg", 0.0)),
        )
        return scale_note(oriented, scale, frame.get("base_z"))

    @server.tool(annotations=LOCAL_WRITE)
    def set_size_checks(run: str, checks: list[SizeCheck]) -> SpecStatus:
        """Set the spec's size checks, replacing the last ones: other cited lengths (facts in m)
        with the same length measured in model units and how. The twin compares each with the
        model at the spec's scale, as it does the overall sizes; above 10% is a warning."""
        with guarded():
            run_dir = ws.run_dir(run)
            for check in checks:
                cited_metres(run_dir, check.fact)
            ws.set_parts_piece(run_dir, "size_checks", [c.model_dump(mode="json") for c in checks])
            return spec_status(run, run_dir)

    @server.tool(annotations=LOCAL_WRITE)
    def preview_twin(run: str, photos: bool = False) -> PreviewReport | PartsPreviewReport:
        """Try the geometry spec without storing anything, and open the PNGs it returns.
        - One spindle (decision 0012): split and scale the mesh into preview/, render the
          assembled model, the body and the spindle, and compare the size with the cited one.
        - Several parts (decision 0027): cut, place the stand-ins and scale into preview_parts/,
          with views of the cuts, the parts and each part alone (look at every one: a leftover
          shows only there), the size checks, the twin's issues, and `holes`: open edges where
          removed faces met a cut part, each to patch or to check a stand-in covers. Parts
          whose meshes NVIDIA's validator would warn about (zero-area faces, non-manifold points)
          are among the issues, with the points in model units: fix them before submitting. The
          issues end with the spec's warnings (decision 0041): a base on a small slab, loose
          pieces inside a stand-in's travel, no size checks. With photos=true, the parts are
          also drawn over each photo the generator was fed (about a minute a photo)."""
        with guarded():
            run_dir = ws.run_dir(run)
            need_spec(run_dir)
            spec = ws.spec_state(run_dir).spec
            assert spec is not None
            if isinstance(spec, PartsSpec):
                return parts_preview(run, run_dir, spec, photos)
            preview = preview_parts(generated_mesh(run_dir), spec, run_dir / "preview")
            p = preview.parts
            return PreviewReport(
                run=run,
                scale_m_per_unit=p.scale_factor,
                center_height_model_units=p.center_height_model,
                overall_extents_m=p.overall_extents_m,
                body_bounds_m=p.body_bounds_m,
                spindle_bounds_m=p.spindle_bounds_m,
                body_faces=p.body_faces,
                spindle_faces=p.spindle_faces,
                size_checks=size_checks(p, ws.reference(run_dir)),
                mesh_faults=preview.mesh_faults,
                views={name: str(path) for name, path in preview.views.items()},
            )

    # ------------------------------------------------------------------------------- submit
    @server.tool(annotations=LOCAL_WRITE)
    def dry_run_twin(run: str) -> DryRunReport:
        """Build the run as submit_twin would, but in a new scratch copy of the data folder
        (data/scratch/<date>_dry-run-<NNN>/), then run our validator and NVIDIA's on the twin,
        every check file and the controls. Nothing is stored for real, so run it before
        submit_twin: a submitted version is kept for good. Fix what it finds through the tools
        and dry-run again until `clean` (the lab's machines plan, tool gap 7). `spec_warnings`
        (decision 0041) are not part of `clean`: a base on a small slab (set base_z and cut what
        is below), loose pieces inside a stand-in's travel (loose_pieces "remove", or a cut), no
        size checks (set_size_checks). Fix each, or record why with add_issue."""
        with guarded():
            run_dir = ws.run_dir(run)
            need_spec(run_dir)
            done = dry_run(
                run_dir,
                data_dir,
                need_reference(run_dir),
                generator_factory(),
                pipelines=available,
                clock=clock,
            )
            return DryRunReport(
                run=run,
                scratch_run=str(done.run_dir),
                message=done.message,
                built=done.built,
                clean=done.clean,
                files=[
                    FileValidation(
                        file=str(f.file.relative_to(done.run_dir)), ours=f.ours, nvidia=f.nvidia
                    )
                    for f in done.files
                ],
                spec_warnings=done.spec_warnings,
            )

    @server.tool(annotations=LOCAL_WRITE)
    def submit_twin(run: str) -> SubmitReport:
        """Build the twin through the orchestrator. It stores the result and a new twin version
        in the knowledge base (status needs_review), exports twin.usdc and its check files (two
        for one spindle; one per behaviour the joints state for several parts), and validates
        them. If the machine's twin already exists and the run is not a new version, it reuses
        the stored twin instead and says so. A run builds once; start a new run to build
        again."""
        with guarded():
            run_dir = ws.run_dir(run)
            need_spec(run_dir)
            reference = need_reference(run_dir)
            outcome = build_run(
                run_dir,
                data_dir,
                run_dir / REQUEST_FILE,
                reference,
                run_dir / REFERENCE_FILE,
                generator_factory(),
                kb,
                pipelines=available,
            )
            results = [kb.get_result(rid) for rid in outcome.job.twin.built_from]
            issues = [i for r in results if r is not None for i in r.issues]
            return SubmitReport(
                run=run,
                message=outcome.job.message,
                reused_existing=outcome.job.reused_existing,
                twin=twin_summary(outcome.job.twin),
                twin_file=str(outcome.twin_file) if outcome.twin_file else None,
                check_files=[str(p) for p in outcome.check_files],
                validation=outcome.validation,
                issues=issues,
            )

    return server


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="MoonWalkers MCP server (stdio).")
    parser.add_argument("--data", type=Path, help="the data folder (default: see default_data_dir)")
    args = parser.parse_args(argv)
    create_server(Workspace((args.data or default_data_dir()).resolve())).run()
