# MoonWalkers tool guide

Every tool the platform uses, by the name you will hear it called: what it is, what it does for
us, what goes in and what comes out. The diagrams of how they fit together are in
[how-a-twin-is-built.md](how-a-twin-is-built.md).

Written on 2026-11-02, updated on 2026-11-09 for the lab's machines plan, Phase 1 (decisions
0029 and 0030), on 2026-11-30 for the video plan's Phase 3 (decision 0042), and on 2026-12-08 for its last fixes. Versions are from `backend/uv.lock`, `dashboard/package.json` and the setup guides
named in each row.

**Contents**
1. [Outside software](#outside-software)
2. [Our own modules](#our-own-modules)
3. [The agent's 32 MCP tools](#the-agents-32-mcp-tools)
4. [Commands people run](#commands-people-run)
5. [Scripts that run inside Isaac Sim](#scripts-that-run-inside-isaac-sim)

## Outside software
| Tool | What it is | What it does for us | In | Out | Version and source |
|---|---|---|---|---|---|
| **Claude Code** | Anthropic's AI coding agent | It is the platform's agent. It reads the documents, records cited facts, inspects the mesh, writes the geometry spec, and builds the twin through our MCP tools (decision 0003; confirmed by the advisors on 2026-10-22) | A person's request, documents, photos, tool results | Calls to our MCP tools, and cited notes and specs in the run folder | `.mcp.json`; `docs/agent-procedure.md` |
| **MCP** (Model Context Protocol) **Python SDK** | A standard way for an AI agent to call a program's functions | Gives Claude Code our 32 tools | Tool calls with typed arguments | Typed results, or a readable error | `mcp` 2.3.0 (decision 0013) |
| **Hunyuan3D-2mv** and **Hunyuan3D-2** | Tencent's image-to-3D models | Turn the machine's photos into one 3D mesh. The multi-view model takes 2-4 photos with their views; the single-image model takes 1 | Photos, each in a slot (front, left, back, right) | `mesh.glb`, untextured, in its own axes and units | hy3dgen 2.0.2, commit f8db630, under the Tencent Hunyuan 3D 2.0 Community License; installed in `C:\mw-gen`, its own Python environment (`docs/setup/generators.md`) |
| **PyTorch** | A machine-learning framework that runs models on the GPU | Runs the Hunyuan3D models on the RTX 4090 | Model weights, prepared photos | The mesh, through the generator | torch 2.8.0 for CUDA 12.6, with diffusers 0.35.2 and transformers 4.57.1, in the generator's environment (`docs/setup/generators.md`, "Installed versions") |
| **Hugging Face Hub** (`hf`) | Hugging Face's model hosting and its download tool | Downloads the Hunyuan3D weights once, and checks their SHA-256 | A model name | The weight files in `C:\mw-gen\models\` | huggingface-hub 0.36.0 (`docs/setup/generators.md`) |
| **rembg** | A background remover | Cuts the machine out of each photo before the generator sees it: automatically (its default model, `u2net`), or with Meta's Segment Anything (SAM) from a box and points a person or the agent gives (decision 0029) | A photo, and its cut-out setting if any | The photo with its background removed | rembg 2.0.68, in the generator's environment; SAM is the quantised `sam_vit_b_01ec64`, Apache-2.0 (`docs/setup/generators.md`) |
| **SAM 2.1** (Hiera large, through transformers) | Meta's Segment Anything 2, which follows an object through a video from a prompt on one frame | Tracks the machine across a walkthrough video, so one prompt or one finished cut-out gives a mask on every frame (decision 0043) | The video's frames, a box and points or a mask | A mask per frame | `facebook/sam2.1-hiera-large` (revision 665f8e2, 898 MB, Apache-2.0) run by transformers 4.57.1's `Sam2VideoModel` in the generator's environment; weights only were added, 2026-11-30 (`docs/setup/generators.md`) |
| **SciPy** | Scientific Python | Drops the small specks a cut-out leaves (`ndimage.label`), keeping the pieces of the machine | A cut-out's mask | The cleaned mask | scipy 1.16.3, in the generator's environment |
| **FFmpeg** (`ffmpeg`, `ffprobe`) | The standard command-line video tools | Reads a walkthrough video: its size, turn and timestamps, every frame's sharpness, and the chosen frames as full-size upright PNGs (decision 0042). Called as a program, as the generator is; no package is added | An MP4 or MOV | Frames, timestamps, a contact sheet | 9.0.2 `full_build` from gyan.dev on Daniel's machine, on the PATH or named by `MOONWALKERS_FFMPEG`; optional for the teammates (`docs/setup/team-setup.md`) |
| **OpenUSD** (usd-core, `pxr`) | Pixar's scene format, with its physics schema UsdPhysics | Writes and reads the twin: parts, joints, drives, limits and couplings that Isaac Sim simulates | Our parts and joints in SI units | `twin.usdc` and check files (binary `.usdc` or text `.usda`) | `usd-core` 26.8 (decision 0010) |
| **NVIDIA Isaac Sim** (with PhysX) | NVIDIA's robotics simulator on Omniverse | Where a person checks that the twin moves and is controlled as the manual says | A `.usdc` file, plus our runner and recorder scripts | What the person sees, and recordings of every joint | Isaac Sim Full 6.2.0, Kit 110.4.0, build 386251 (`docs/setup/isaac-sim-check.md`) |
| **NVIDIA Omniverse Asset Validator** | NVIDIA's checker for USD files | A second check of every twin file, besides ours: by hand, and in every dry run through its Python API. `preview_twin`'s mesh warnings follow its definitions | A `.usd` file | Errors and warnings, or "No issues found." | `omniverse-asset-validator` 1.18.0 (`omni_asset_validate`), a development dependency |
| **trimesh** and **NumPy** | Python mesh and maths libraries | Orient, measure, cut, patch and scale the generated mesh, and mesh the stand-ins | Meshes, cut shapes | Part meshes (GLB), measurements, PNG views | `trimesh` 5.1.1, `numpy` 2.5.4 |
| **pypdf** | A PDF text reader | Reads manuals and checks that every quote is on its cited page | A PDF | Each page's text | `pypdf` 6.21.1 |
| **pypdfium2** | A PDF renderer (Google's PDFium) | Renders manual pages and figures so they can be read, for example exploded views and speed charts | A PDF page | A PNG | `pypdfium2` 5.14.0 (installed on 2026-10-22) |
| **Pydantic** | Python data models with validation | The shared contract (`PipelineResult`) and every spec is a checked model, so bad input is refused with a reason | JSON | Checked objects, or a validation error | `pydantic` 2.14.1 |
| **FastAPI** and **uvicorn** | A Python web framework and server | The API behind the dashboard, on 127.0.0.1 only | HTTP requests | JSON, files, and the built dashboard | `fastapi` 0.146.0, `uvicorn` 0.54.0 (decision 0014) |
| **React**, **Vite**, **TypeScript**, **Oxlint** | Web UI library, build tool, typed JavaScript, linter | The dashboard: upload photos, see jobs and twins with their sources, approve or reject a version | What a person clicks and uploads | Pages, and requests to the API | React 19.2, Vite 8.3, TypeScript 6.0, Oxlint 1.81 (decision 0007) |
| **Node.js** and **npm** | JavaScript runtime and package manager | Install and build the dashboard, and run its tests | `package.json`, `package-lock.json` | `dashboard/dist/`, which the API serves | Node.js 24.20.0 with npm 11.19.0 (`docs/setup/windows-dev-setup.md`) |
| **pytest** and **Ruff** | Python test runner and linter/formatter | Run 737 quick tests (743 in all, 2026-11-09) and keep the code consistent | The code | Pass or fail; lint findings | `pytest` 9.1.1, `ruff` 0.17.1 |
| **uv** | A Python package and environment manager | Installs the backend's exact versions from `uv.lock` | `pyproject.toml`, `uv.lock` | `backend/.venv` (Python 3.12.15) | uv 0.13.1 (`docs/setup/windows-dev-setup.md`) |
| **Git**, **GitHub**, **GitHub CLI** | Version control, hosting, command line | Branches, pull requests and reviews of every phase | Commits | The repository's history and PRs | GitHub CLI 2.102.0 (`docs/setup/windows-dev-setup.md`) |

## Our own modules
All in `backend/src/moonwalkers/` (Python 3.12) except the dashboard.

### Shared platform
| Module | What it does | In | Out |
|---|---|---|---|
| `contracts` (`pipeline_result.py`, `json_schema.py`) | The contract every pipeline returns (`PipelineResult`, v0.2.0): sources, identity, facts, parts, joints, control behaviours and issues, all cited. `json_schema.py` writes it as a JSON Schema for the teammates | What a pipeline found | A checked result; `pipeline_result.schema.json` |
| `workspace` | The data folder as the shared workspace of the agent and the dashboard: run folders are jobs, and their files say how far each has got. An uploaded photo already filed in any folder under the machine's `inputs/photos/` is used where it is, not saved again; a photo's view, use and cut-out can be corrected until the mesh is generated. A job's photos say whether their cut-out's preview is current or stale (decision 0041) | Uploads, run folders | Job lists, saved inputs, status |
| `api` | The dashboard's API: jobs, twins, sources, reviews and files (decision 0014). `security.py` keeps it to this computer (it answers on 127.0.0.1 only and checks each request's host); `typescript.py` writes the dashboard's types from its schema, so they are never copied by hand. Since decision 0041 it saves a photo's cut-out (`PUT .../photos/{source}/cutout`) and runs the cut-out preview (`POST .../cutouts`, needs `MOONWALKERS_GEN_ROOT`); it never runs the generator. A job's `review` lists the sheets the agent made for the person (decision 0044) | HTTP requests | JSON and files; `dashboard/src/api/types.gen.ts` |
| `dashboard/` (React) | The web pages people use. The upload form adds each pick of photos to the ones chosen, so they can come from several folders (`src/lib/picks.ts`). A job's page draws each generator photo's cut-out: SAM's box and points, a crop box, and polygons or lines to add or remove, over the previewed cut-out (`src/components/cutout.tsx`, `src/lib/cutout.ts`; decision 0041). Its "For your review" section shows the agent's frame sheets, proposed frames, tracks and cut-out sheet, and each photo's card its cut-out (`src/lib/review.ts`; decision 0044) | Clicks, uploads, drawings | Jobs started, cut-outs saved and previewed, reviews recorded |
| `mcp` (with `reports.py`) | The MCP server that gives Claude Code its 32 tools ([below](#the-agents-32-mcp-tools)); `reports.py` defines what each tool returns | Tool calls | Run folders, notes, specs, builds |
| `orchestrator` (with `router.py`, `photos.py`) | Sends each input to its pipeline, then reuses a stored twin or stores a new version and has it exported. It is the only writer to the knowledge base | A job's request | A twin version, or the reused one |
| `video` (`ffmpeg.py`, `frames.py`, `sheet.py`) | A video as a source of photos (decision 0042): finds ffmpeg, scans every frame's sharpness (the variance of the Laplacian on a grey copy 960 pixels wide, as a share of the clip's median; under half is blurred), draws a contact sheet with its own digit font, and takes the sharpest frame within 0.25 s of a time, re-made exactly by its timestamp. `workspace/video.py` files a frame under `inputs/frames/<clip>/` with its `SOURCES.md` row and adds it to a run as a photo | A video and times | `<run>/frames/<clip>.png`, frame PNGs, photo entries with their `frame` |
| `workspace/track.py`, `generators/sam2_track.py`, `generators/scripts/sam2_track_job.py` | SAM 2 follows the machine through a run's video from one prompt (decision 0043): a SAM box and points on one frame, or a photo's finished mask. transformers' SAM 2 video model runs in the generator's environment, fed one frame at a time from ffmpeg, forward from the prompted frame and then backward; only what the model reads again stays on the GPU. Each track goes in a folder of its own, never overwritten | A run, its video's source id, the prompt, the span | `<run>/tracks/<video>_<NNN>/`: a full-size mask for each of the run's frames of that video (and any time asked), `frames.json` (every frame's share covered, the edges it reaches and the share of the border it covers), `sheet.png`, and `track.json` (the video's SHA-256, the prompt, the weights' revision and SHA-256, each mask's SHA-256 and IoU) |
| `video/mask_picks.py` (with `workspace/track.py`'s `pick_track_frames`) | Proposes a video's frames from a track's `frames.json` (decision 0043, 6(c)): the tracked span cut into equal windows of time, each giving the sharp frame where the least of the machine runs off the frame, then the sharpest | A track, the clip's sharpness scan, how many | The picks with their share, border, edges and sharpness, or why a window gave none; a sheet of them |
| `kb` (`json_store.py`, `keys.py`, `reviews.py`) | The knowledge base: one JSON file per record, behind an interface Neo4j can replace (decisions 0005, 0008). `keys.py` turns a maker and model into one key, aliases included; `reviews.py` keeps people's approvals and rejections as append-only records (decision 0015) | Results, twin versions, reviews | The same, by machine key (`grizzly/t33901`) |
| `pipelines` (A, C, D; `fixture_stub.py`, `cli.py`) | The teammates' pipelines: nameplates and data sheets (A, Ava), drawings and schematics (C, Kiran), catalogs and online resources (D, Sarkis). Until theirs are in, `fixture_stub.py` stands in for them in the tests only, and `cli.py` lets an owner run theirs alone (decision 0021) | Their input types | A `PipelineResult` each |

### Pipeline B: photos to a jointed twin (`pipelines/b/`)
| Module | What it does | In | Out |
|---|---|---|---|
| `photos.py` | Picks which photos feed the generator, in which slot, from their views (decision 0022); a photo taken from a video keeps its video and time, and the parts cite them (decision 0042) | The run's photos and views, and any videos | Generator slots |
| `generators/` (`hunyuan3d.py`, `subprocess_job.py`, `scripts/hunyuan3d_shape_job.py`) | Runs the image-to-3D model in its own environment: a JSON job goes in to the generator's Python, a JSON result comes back, so its libraries never mix with ours. It first turns each photo upright and cuts the machine out (automatically, or by the photo's SAM box, crop box or drawn mask; decision 0029), then adds and removes the cut-out's drawn polygons and lines in order (decision 0041). A preview writes each cut-out as `masks/<view>.png` and can measure it against masks given to compare (IoU) | Photos, with any cut-outs | `generator/mesh.glb` and a record of versions |
| `inspection.py`, `mesh_tools.py` | Orient the mesh and measure it: extents, round parts, PNG views. Circle fits slice across an axis or any direction, optionally within a box. `mesh_faults` finds, per part, what NVIDIA's validator would warn about (zero-area faces, edges with more than two faces, non-manifold points, winding) | `mesh.glb`, up/front axes | Measurements, views and mesh warnings |
| `parts_spec.py` | The geometry spec of several parts: frame, cuts, parts, stand-ins, joints, scale, size checks, all cited (decisions 0023, 0027) | `geometry_spec.json` | A checked spec |
| `part_cuts.py` | Cuts the mesh into parts by the spec's ordered list of shapes | Mesh, cut list | One mesh per part |
| `stand_ins.py` | Builds labelled stand-in shapes where the mesh hides or gets a part wrong (a table with T-slots, a chuck, handles) | Cited sizes | Stand-in meshes |
| `photo_marks.py`, `part_views.py` | Place each photo on the mesh by its silhouette, and draw the parts over it, so a reviewer can compare | Photos, parts | PNG views |
| `assemble.py`, `pipeline.py` | Put it together: scale by a cited length, check sizes, cite every part and joint | Mesh, spec, reference facts | A `PipelineResult` |
| `quotes.py` | Checks every quote in a reference file against its cited PDF page | Reference and spec files | Found, elsewhere or not found, per quote |
| `build.py`, `cli.py` | Build a run folder through the orchestrator, with its check files, programs and `RUN.md` | A run folder | A stored twin version and its files |
| `spec_warnings.py` | Warns of a several-part spec's faults that no validator sees, the ones `haas/tm1@v4` was rejected for (decision 0041; the lab report's gaps 2, 3 and 9): a twin standing on a narrow slab (its bottom 5% of height under 15% as wide as its widest), loose pieces of a kept part inside a stand-in that replaces a removed part anywhere along its travel, and no size checks. Since decision 0045, a patch whose fan is over 5% of the twin's largest extent squared (`haas/tm1@v10`'s fault), with the hole's span, the fan's area and how far its edge is from flat. They are listed, and never change a dry run's `clean` | Oriented mesh, spec, scale | Warnings, each naming its fix |
| `dry_run.py` | Builds a run in a new scratch copy of the data folder, holding only what the build reads, then runs both validators on every file; nothing is stored for real | A run folder | A scratch build in `data/scratch/<date>_dry-run-<NNN>/`, and each file's findings |
| `part_spike.py`, `mesh_segments.py`, `synthetic_parts.py` | Phase 4's comparison of four ways to cut a mesh into parts, scored on a synthetic drill press whose right answer is known face by face (decision 0023) | A mesh, or the synthetic one | Scores and views (`docs/research/2026-10-24-part-cutting-spike.md`) |

### Export and validation (`usd/`)
| Module | What it does | In | Out |
|---|---|---|---|
| `exporter.py` | Writes the twin as OpenUSD. The contract says what the machine does; the exporter decides how to simulate it: drives, springs, locks, depth stops, couplings (decisions 0010, 0017-0020, 0025) | Results, twin record | `twin.usdc`, check files |
| `mesh_files.py`, `geometry.py`, `frames.py`, `units.py` | Helpers: read a part's GLB or OBJ, mesh boxes and cylinders, turn joint frames, and convert SI units to the stage's at the export boundary | Meshes, shapes, axes | Points and frames in stage units |
| `physx_schemas.py` | Writes NVIDIA's PhysX attributes that usd-core does not define: mimic couplings, start positions, the joint speed cap, staying awake | Joints | PhysX attributes |
| `validate.py` | Our checker: structure, units, joints, frames, drives | A `.usd` file | Errors, warnings, infos |
| `isaac_recorder.py` | The joint recorder, copied into run folders as `record_joints.py` | (runs in Isaac Sim) | CSV recordings |
| `primitive_twin.py`, `primitive_drill_press.py` | Box-and-cylinder test twins that proved the exporter before any generated mesh | Cited sizes | Test twins and check files |

### Control logic (`control/`)
| Module | What it does | In | Out |
|---|---|---|---|
| `program.py`, `interpreter.py` | The HA5C's step table (S, F, L, G) and its interpreter: moves with acceleration, the CNC relay, waits for cycle start (decisions 0016, 0026) | A program from the manual | A trajectory of targets over time |
| `export.py`, `isaac_runner.py` | Write a program folder, and the runner that drives the joint in Isaac Sim | Twin, program | `program.usdc`, `run_program.py`, `PROGRAM.md` |
| `manual.py`, `isaac_controls.py` | A manual machine's controls: a switch, a speed table and the operator's commands, run by one controller in the tests and in Isaac Sim (decision 0025) | Three control behaviours | Plans per scenario; live control |
| `controls_export.py` | Writes the controls folder, with the controls in Isaac Sim's Property panel | Twin, behaviours | `controls.usdc`, `run_controls.py`, `PROGRAM.md` |
| `irc.py` | A robot arm's program in igus Robot Control's own XML: reads its joint moves, waits, outputs and endless loop, refuses linear moves (no inverse kinematics), and plans synchronised moves at Vel % of the cited 45 °/s from the twin's photographed pose (decision 0033) | An iRC `.xml` program and the twin's joints | Each joint's targets over time, in iRC's and the twin's angles |
| `arm_export.py` | Writes an arm's program folder; every joint runs with the same runner, holding and colliding as its twin does | Twin, iRC program | `program.usdc`, `program.xml`, `run_program.py`, `record_joints.py`, `PROGRAM.md` |
| `compare.py` | Measures a recording against its plan: a drill press's scenario, or an arm's program (each joint against the plan, its top speed, each move's arrival) | Recording CSV, trajectory JSON | A table of measured against planned |

## The agent's 32 MCP tools
Claude Code calls these through the MCP server (`moonwalkers.mcp`). "Run" is a run folder, the
job. Read-only tools change nothing.

| # | Tool | Purpose | In | Out |
|---|---|---|---|---|
| 1 | `check_knowledge_base` (read-only) | See which twins exist | Maker and model, or nothing | That machine's versions, or every machine; whether the generator is set up |
| 2 | `request_twin` | Get an existing twin without building | Maker and model | The reused version (newest approved, else newest not rejected), and why |
| 3 | `list_jobs` (read-only) | Find jobs waiting for the agent, such as a dashboard upload | A machine, whether to include finished jobs | Open jobs, newest first, with what each needs next |
| 4 | `start_run` | Start a job | Maker, model, whether to build a new version | A run id |
| 5 | `add_input` | Add a machine photo, or a walkthrough video to take photos from (decision 0042) | Run, file, source id, title, date, view, use | The source recorded, with its SHA-256 |
| 6 | `set_photo` | Correct a photo before generation: its view, its use, or how the machine is cut out of it (decision 0029) | Run, source id, view, use, cut-out (SAM box and points, crop box, a drawn mask, or `auto`), with polygons and lines to add or remove on top, in order (decision 0041) | The source, and which photos the generator will get |
| 7 | `preview_cutouts` | See how the generator will cut the machine out of each photo, in seconds, without generating | Run | A PNG sheet of the cut-outs with the edits outlined, and per photo its method, share kept and number of edits; each cut-out as `cutouts/masks/<view>.png`; `review_page`, the job's page where the person sees them (decision 0044) |
| 8 | `preview_video_frames` | See a walkthrough video's frames before choosing photos from it (decision 0042) | Run, video's source id, spacing (1 s), start, end | A contact sheet `frames/<clip>.png`, each tile with its time and sharpness and blurred ones framed in red; per tile the sharpest frame within 0.25 s; the share of the clip's frames that are blurred; `review_page` |
| 9 | `add_video_frame` | Take one frame of a video as a machine photo (decision 0042) | Run, video, time, view, use, how far to look for a sharper frame (0.25 s) | The frame filed under `inputs/frames/` and added as a photo citing the video and its time; how sharp it is, and how many frames near it were blurred |
| 10 | `track_video_frames` | Carry one frame's cut-out (or a SAM box) to a video's other frames with SAM 2 (decision 0043) | Run, video, a photo taken from it with `prompt` `mask` (its previewed cut-out) or `sam` (its box and points), or a time with a box and points; a span; `use_for_photos` | `<run>/tracks/<video>_<NNN>/`: a mask per photo of the run from that video, with the share it covers and the frame edges it reaches; a sheet with the mask over a frame every second; with `use_for_photos`, those photos' cut-outs become the tracked mask; `review_page` |
| 11 | `pick_video_frames` | Propose a video's frames from a SAM 2 track's masks (decision 0043, 6(c)): one per window of time, the sharp frame where the least of the machine runs off the frame | Run, video, a track (default: the video's newest), how many (4), a span | A sheet `frames/<video>_picks.png` and per pick its time, the share covered, the border share, the edges reached and the sharpness; each pick also on its own (`frames/<video>_picks/pick_<n>.png`, with `<video>_picks.json`), shown one by one on the job's page and marked when taken (decision 0044); `review_page`; adds nothing (the agent names the views, the person reviews, then `add_video_frame`) |
| 12 | `add_reference_source` | Record a document the facts come from | Run, URL, file or "user", title, date | The source recorded |
| 13 | `identify_machine` | Record the maker and model | Run, maker, model, aliases, citations | The notes so far |
| 14 | `add_fact` | Record one specification value | Run, key, value, SI unit, original text, citations | The notes so far |
| 15 | `add_control` | Record how the machine is controlled: a program, a switch, a speed table, the operator's commands; checked at once | Run, kind, spec, joints driven, citations | The notes so far |
| 16 | `add_issue` | Record a doubt, assumption or disagreement for the reviewer | Run, severity, message, what it concerns | The notes so far |
| 17 | `correct_issue` | Correct or withdraw one of its issues before the build, when it turned out wrong or went stale (the lab's plan, tool gap 2) | Run, the issue's number, what changes, or withdraw | The notes so far, with the issues numbered |
| 18 | `generate_geometry` | Turn the photos into a mesh (about a minute on the GPU), or reuse this run's | Run | The mesh, six PNG views, the expected turn |
| 19 | `inspect_geometry` | Orient and measure the mesh | Run, up and front axes, turn | Sizes, a spindle's axis, the base footprint's and the plan's turns, warnings, PNG views |
| 20 | `fit_circles` (read-only) | Find a round part's axis (a column, a quill, a hub, an arm's link at an angle) | Run, axis or direction, slice positions, optionally a box to keep (`within`) | Circle centres and radii, and how round each is |
| 21 | `add_joint` | One moving part: define the spindle joint | Run, axis, radius, start, method | The spec's status |
| 22 | `set_scale` | One moving part: scale from the cited centre height | Run, base plane | The spec's status |
| 23 | `set_spec_frame` | Several parts: the mesh's axes, the origin, the fixed part; for an arm, a stiffer hold and a self-collision check (decision 0032) | Run, axes, origin, fixed part, method; optional `hold_drive`, `self_collision` | The spec's status |
| 24 | `set_cut_list` | Several parts: the ordered cut shapes | Run, cuts with notes | The spec's status |
| 25 | `set_spec_part` | Add or replace a part: cut, removed or a labelled stand-in | Run, part | The spec's status |
| 26 | `set_spec_joint` | Add or replace a joint, with its behaviour (driven, spring return, locked, free, follows) | Run, joint | The spec's status |
| 27 | `remove_spec_entry` | Take a part or joint out of the spec | Run, which, id | The spec's status |
| 28 | `set_scale_length` | Scale by any cited length | Run, fact, measured length or the span it covers, how | The spec's status, and what the length measures on the mesh |
| 29 | `set_size_checks` | Compare more cited lengths with the model | Run, checks | The spec's status |
| 30 | `preview_twin` | Try the spec without storing anything | Run | Parts, sizes, holes, PNG views to look at, and each part NVIDIA's validator would warn about (zero-area faces, non-manifold points); among the issues, decision 0041's spec warnings (a slab under the twin, shards in a stand-in's way, no size checks), and an error for each patch that finds no hole, which the preview leaves out (the dry run and the build refuse it) |
| 31 | `dry_run_twin` | Try the build without storing anything (the lab's plan, tool gap 7) | Run | The build's message, and our and NVIDIA's validators' findings on every file, from a scratch copy of the data folder; the spec warnings (`spec_warnings`), which do not change `clean` |
| 32 | `submit_twin` | Build and store the twin, or reuse it | Run | The twin version, its files, and the validators' findings |

**How the lab's plan's new tools did** (decisions 0029 and 0030). Two uses: the ReBeL arm's spec,
set through the MCP tools by the Phase 2 chat (run `igus-rebel6dof02/runs/2026-11-09_run-001`,
[worklog 2026-11-09](worklog/2026-11-09.md), "How Phase 1's tools did"), and the TM-1 built by a
fresh agent session from a dashboard job (`haas/tm1@v4`, run `haas-tm1/runs/2026-11-18_run-001`,
[worklog 2026-11-18](worklog/2026-11-18.md), the agent's entry; the plan's report,
`docs/lab-machines-report.md`, section 3).
- **`set_photo` and `preview_cutouts`:** fast (seconds a try), and the sheet shows every failure.
  They fell short on the lab's busy photos, both times. On the arm, SAM's points could not remove
  strays that touch it, so each photo got a drawn mask, made from SAM's cut-out by a script. The
  agent used SAM with boxes and points on the TM-1's three corners (13 `set_photo` calls, six
  sheets) and kept 45%, 36.5% and 55.5% of the photos, ragged; its mesh matches the photos less
  than v3's, which had drawn masks (silhouette IoU 0.688, 0.612, 0.773 against 0.751, 0.797,
  0.842). **No tool draws or erases a mask**: decision 0029's third method needs a script (the
  report's section 8.3, gap 1).
- **`preview_twin`'s mesh warnings:** caught real faults both times: four non-manifold points on
  the arm; 11 holes and 2 non-manifold points on the agent's TM-1 frame, which it cleared with
  patches and cut moves. They cannot find what a cut leaves behind (the arm's bulge on link 1, the
  shards of the TM-1's table block), which only the per-part views show, and holes come in model
  units, not on the photos.
- **`dry_run_twin`:** timed out at 600 s on the arm's 12-megapixel photos; fixed by fitting each
  photo on an 800-pixel copy (`part_views.fit_photo`). On the agent's TM-1 it was clean on its
  first call, and `submit_twin` stored the same result.
- **`fit_circles` with `within` and a direction:** measured every housing and both angled links of
  the arm. The agent did not use it on the TM-1 (no round part was cut from its mesh).
- **`correct_issue`:** unused both times; no issue went stale.
- **`set_size_checks`** (older): the agent skipped it, though the procedure asks for it
  (`agent-procedure.md`, step 5b), so its score has the build's own sizes only.

**Phase 1 of the video plan** (decision 0041, 2026-11-25) answers gaps 1, 2, 3 and 9. Polygons
and lines drawn on top of any cut-out, in the dashboard or through `set_photo`, reproduce v3's
three script-made masks of the TM-1 at IoU 0.999, 0.992 and 0.997 (5 to 11 edits each;
[worklog 2026-11-25](worklog/2026-11-25.md)). The spec warnings fire on v4's spec (a slab, shards
in the table, saddle and carousel, no size checks) and stay quiet on v3's, the VF-3's and the
arm's; on the T33901 v11 they find the crank passing into the base at the table's lowest setting,
the fault already logged in `drill-press-report.md`.

**How they did in the second agent run** (the video plan's Phase 2: `haas/tm1@v5`, run
`haas-tm1/runs/2026-11-25_run-001`, 2026-11-25; [docs/video-plan.md](video-plan.md), "The second
agent run"):
- **`set_photo` with edits and `preview_cutouts`:** 8 calls and 4 sheets. The agent's own edits
  (2 to 4 a photo) kept the whole machine in all three corners, with small remnants in front of
  it; against v3's drawn masks, IoU 0.841, 0.914 and 0.867 (v4's SAM alone: 0.855, 0.715,
  0.899). It then offered the dashboard's drawing, as the procedure says; Daniel declined, so the
  dashboard's editor was not used in the run.
- **The spec warnings:** one fired (frame pieces inside the table's travel); the agent looked,
  found machine, not shards, and moved the stand-in instead. `dry_run_twin` then had none.
- **`set_size_checks`:** used this time, once (the cable carrier's height, -6.6%).
- **`fit_circles`:** two calls under the head, for the spindle's axis; the mesh had no round nose
  to find, so the agent placed the axis from the head cover and the carousel [INFERENCE, its own].
- **Fell short:** nothing checks `hold_drive`, so the arm's hold (10000, 200) went into a mill and
  its head rests 0.64 mm low; the agent again wrote its own views, sections and extents, and
  scripted the non-manifold check to find a clean cut edge (the plan lists ten gaps).

**How the video tools did in the agent's first build from video** (`haas/tm1@v10`, run
`haas-tm1/runs/2026-12-02_run-001`, 2026-12-02; [docs/video-plan.md](video-plan.md), "The agent's
build from the higher circle"):
- **`preview_video_frames` and `add_video_frame`:** 3 sheets and 4 frames; the agent picked by
  eye and asked Daniel to review its picks, but its question named an image in its own
  scratchpad, which the dashboard does not show: Daniel answered without seeing the frames.
- **`track_video_frames`:** a SAM box alone lost the machine about 20 s into the portrait clip;
  from the agent's finished cut-out of one frame, the track held the machine round the whole
  clip, and two frames took their cut-outs from it with one edit each.
- **`pick_video_frames`:** not used (the frames were already chosen by eye when the good track
  came).
- **`set_photo` and `preview_cutouts`:** three tries on one frame, right by the agent's eye; the
  procedure asks the person to draw only after failed tries, so Daniel saw no cut-out.
- **The patches:** one patch closed a large, uneven opening across the column's front with a fan
  that hangs in the work area; nothing reports a patch's size or flatness.
- **The hold:** decision 0034's, as the procedure now says (v5's fault gone).

**How they did in the third agent run** (`haas/tm1@v11`, run `haas-tm1/runs/2026-12-08_run-001`,
2026-12-08, approved; [docs/video-plan.md](video-plan.md), "The third agent run (2026-12-08)"):
- **`review_page` and the job's page** (decision 0044): the agent sent Daniel to "For your review"
  for its frames and, before `generate_geometry`, for its cut-outs. He saw both, and drew one
  correction in the dashboard's editor ("Edit the cut-out"), which the agent then checked with
  `preview_cutouts`.
- **`pick_video_frames`:** used this time (from a SAM box track of the front frame); of its four
  picks, two were sides, as it picks by windows of time. The agent kept one and took two corners
  from the contact sheet instead.
- **`track_video_frames`:** twice, as the procedure says: a box track for the picks, then a
  track from the finished front-left cut-out, which gave the other two frames' cut-outs (two
  edits on one, none on the other).
- **The patch warning** (decision 0045): did not fire; v11's long patch faces are on the guards'
  and base's edges.
- **`inspect_geometry`'s `plan_deg`** (decision 0022, update): gave -32.5° at yaw 0, from which
  the agent set its yaw of 57.5°.
- **`set_scale_length`:** twice (the table's length, then the width Daniel chose), with `how`
  saying what the width spans.
- **Fell short:** `add_input` refused evidence photos after `generate_geometry` (the close-ups went
  in through `add_reference_source`); nothing checks the spindle joint's sense against M03 (v11's
  turns the wrong way) or a stand-in's travel against the fixed mesh (its table clips both
  guards); the agent again measured sections with its own scripts. Seven gaps in the plan's
  record.

## Commands people run
From `backend/` with `uv run python -m ...`; CLAUDE.md lists them all.

| Command | What it does | In | Out |
|---|---|---|---|
| `moonwalkers.pipelines.b build` | Build a run folder | Run folder, reference facts | A twin version and its files |
| `moonwalkers.pipelines.b cutouts` | Cut the machine out of each fed photo as the generator will, without generating (decision 0029). `--compare <folder>` measures each cut-out against the masks there, named by view (decision 0041) | Run folder | `cutouts/sheet.png`, the cut-outs and `cutouts/masks/`; IoU per compared photo |
| `moonwalkers.pipelines.b frames` | A video's contact sheet and sharpness table, without a run (decision 0042) | A video, `--out`, `--every`, `--start`, `--end` | `<out>/<clip>.png` and a table of times and sharpness |
| `moonwalkers.pipelines.b track` | Follow the machine through a run's video with SAM 2 from one prompt (decision 0043). `--from-photo <id>` prompts on a frame the run took from the video, with its SAM box and points (`--prompt sam`) or its current previewed mask (`--prompt mask`); or `--at <s> --box ... [--point x y keep\|leave]`. `--compare <folder>` prints each mask's IoU against the masks there, named by source id | Run folder, the video's source id, the prompt | `<run>/tracks/<video>_<NNN>/` (or `--out`, inside the data folder): masks, `sheet.png`, `frames.json`, `track.json`; IoU per compared frame |
| `moonwalkers.pipelines.b pick-frames` | Propose a video's frames from a SAM 2 track (decision 0043, 6(c)); `--track <name>` picks a track (default: the video's newest), `--count` how many (4), `--start`/`--end` a span | Run folder, the video's source id | Per pick its time, share, border, edges and sharpness; `<run>/frames/<video>_picks.png` |
| `moonwalkers.pipelines.b.score` | The scorecard of a built run (decision 0039). `--photos <other run>` fits the twin to that run's fed photos, to compare twins built from different photos on the same ones (decision 0042) | Run folder, the maker's facts, recordings | `<run>/score/SCORE.md` |
| `moonwalkers.pipelines.b inspect` | Inspect a mesh or try a spec. `--circles-along x\|y\|z` or `DX,DY,DZ` with `--at` fits circles; `--within AXIS LO HI` keeps only the surface in a box | Run folder | Measurements, PNGs |
| `moonwalkers.pipelines.b dry-run` | Build a run in a scratch copy of the data folder and run both validators | Run folder, reference facts | A scratch build and every file's findings, and the spec warnings; exit 1 unless clean |
| `moonwalkers.pipelines.b.quotes` | Check quotes against their PDF pages | Reference and spec files | Found or not, per quote |
| `moonwalkers.usd.validate` | Our validator | A `.usd` file | Findings |
| `omni_asset_validate` | NVIDIA's validator | A `.usd` file | Findings |
| `moonwalkers.control list`, `show` | List the packaged programs (the HA5C manual's examples, the arm's iRC test program), or print what one does | A program's name | Its steps and timeline (an iRC program: its commands) |
| `moonwalkers.control run` | Run an HA5C or an iRC program on a stored twin, holding and colliding as the twin does | Program, twin, settings (`--override`, `--acceleration`, `--loop-passes` for iRC) | A program folder |
| `moonwalkers.control controls` | Write a manual machine's controls for a stored twin | Twin | A controls folder |
| `moonwalkers.control compare` | Measure an Isaac Sim recording against its plan | Recording, trajectory | Measured against planned |
| `moonwalkers.pipelines run` | Run a teammate's pipeline outside the tests | Files or URLs | A checked result, nothing stored |
| `moonwalkers.pipelines.b.part_spike` | Re-run Phase 4's comparison of cutting methods | An output folder, the T33901's run | Scores and views |
| `moonwalkers.usd.primitive_twin`, `moonwalkers.usd.primitive_drill_press` | Write the box-and-cylinder test twins that check the exporter | A run folder | Test twins, check files, `RUN.md` |
| `moonwalkers.contracts.json_schema` | Write the contract's JSON Schema after a contract change | The contract | `pipeline_result.schema.json` |
| `moonwalkers.api.typescript` | Regenerate the dashboard's types after an API or contract change | The API's schema | `dashboard/src/api/types.gen.ts` |
| `moonwalkers.api` | Start the API and the dashboard | Data folder | http://127.0.0.1:8000/ |
| `moonwalkers.mcp` | Start the MCP server by hand (Claude Code normally starts it) | (stdio) | The 32 tools |

## Scripts that run inside Isaac Sim
Pasted into Isaac Sim's Script Editor (`docs/setup/isaac-sim-check.md`).

| Script | What it does | In | Out |
|---|---|---|---|
| `record_joints.py` | Records every joint after each physics step | The open twin | `recordings/*.csv`: time, then each joint's position and velocity |
| `run_program.py` | Drives a twin through its program: the HA5C's spindle (with the CNC relay, and Cycle Start), the arm's joints, the hand's, and a mill's axes, spindle and trunnion | `program.usdc` | The joints following the planned trajectory |
| `run_controls.py` | Runs the T33901's controls: scenarios, or live from the Property panel (plug, key, paddle, speed, pull) | `controls.usdc` | The spindle and quill as the operator commands them |

Each script keeps its physics callback with the open stage's id. Run again on the same stage, it
replaces its earlier callback; after another file was opened, it leaves the old id alone, since
opening a file already cleared it and the id may now be another script's (2026-12-08). Program
folders written before then keep the old scripts: for those, restart Isaac Sim between files.
