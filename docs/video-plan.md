# The video plan

**Status (2026-11-25):** drafted below the hand-off; Daniel took every recommendation the same
day ("Decided on review"). Phase 1 starts after the pull request is merged on his word. The advisors approved both asks on 2026-11-19, so the plan covers
the cut-out tool and a second agent run first, then video ("The plan", below).

## Hand-off (2026-11-18, from the lab's machines plan's Phase 8 chat)
- **Start** on branch `docs/video-plan`, from `main` after PR #35 (merge commit `a17a90e`). The
  branch already holds one commit from the Phase 8 chat (2026-11-18): the research note on video
  input below, and this line. Then the advisors' answers; the plan follows.
  **Since PR #35:** Daniel rejected `haas/tm1@v4` in the dashboard (2026-11-19T02:09Z: "Mesh was
  broken in multiple spots, out of place, and holes were present where they shouldn't have
  been."); the merged docs still call it unreviewed, so correct them in this branch. Stop for
  Daniel's review with a pull request; merge only on his word.
  - Branches kept, since Daniel did not ask to delete them: every `feat/lab-phase-*` branch,
    `docs/lab-machines-plan` and the earlier plans' branches. `origin/Sarkis` is Sarkis's: read
    it, never touch it.
- **Your first task: the meeting of 2026-11-19.** Ask Daniel for the advisors' answers and record
  them (a worklog entry, and `docs/lab-machines-report.md`, section 8.1, as the drill-press report's
  section 7.1 did). The page he presents is https://claude.ai/artifact/3kcdDKCn5AZExqbsF8oJ6B.
  Its four asks, section 10:
  1. **a tool to draw cut-outs,** then a second agent run with it (the report's section 8.3, gap 1);
  2. **video:** may we start planning it? Both Haas mills reached level 3, the advisors' condition
     (meeting of 2026-11-12);
  3. **the VF-3's trunnion:** its plate, or the control's Settings 78 and 30, and a jog of +A then
     +B (memory "meeting-2026-11-19-items");
  4. **the lab's iRC program for the arm,** through Dr. Li's assistant, at Daniel's visit.
- **Then, on the advisors' answer to asks 1 and 2,** draft the plan below this hand-off: video
  only, the cut-out tool first and video after, or the cut-out tool alone (then this file's name
  changes with Daniel's word). Ask Daniel which, if the answers leave it open.
- **The scorecard's decision record** (the lab plan's list, "The scorecard, once the meetings have
  judged it") waits until after the meeting (Daniel, 2026-11-18). Write it then as decision 0039,
  with what the advisors said.

### Read first
- CLAUDE.md "Current phase";
- [the research note on video input](research/2026-11-18-video-input-options.md): routes A to F,
  Daniel's phone (no LiDAR), and how he was asked to film on 2026-11-19;
- [the lab's machines report](lab-machines-report.md): section 3's agent build, section 7's
  inaccuracies, section 8's open questions and tool gaps;
- [the lab's machines plan](lab-machines-plan.md): its shape (phases with checkbox items, each
  ending in a pull request), its scorecard, "A planned visit to the lab" and "Not in this plan";
- [the project context](research/project-context.md), section 0 (Dr. Li's walkthrough video) and
  topics 5 and 6 (SAM 2 and 3 for video, VGGT for many views); read the sections, not the whole
  file;
- [worklog 2026-11-18](worklog/2026-11-18.md): the agent's entry, and the Phase 8 chat's.

### What exists for video, and what does not
- **The contract and the router know video:** `InputType.WALKTHROUGH_VIDEO`
  (`contracts/pipeline_result.py`) goes to Pipeline B (`orchestrator/router.py`). **Nothing in
  Pipeline B reads a video yet** (the lab plan, "Questions the plan must answer").
- **No video reader is installed** in the backend (`backend/pyproject.toml`, 2026-11-18: FastAPI,
  mcp, numpy, pydantic, python-multipart, trimesh, usd-core, uvicorn). Whether the generator's
  environment (`C:\mw-gen`) holds one is not checked. Reading frames needs an install, asked first
  (CLAUDE.md, rule 3).
- **The generator takes at most four views** (Hunyuan3D-2mv; `docs/setup/generators.md`), each cut
  out first (decision 0029). The lab's photos needed hand-drawn masks for every machine; the
  agent's SAM-only cut-outs gave a worse mesh (report, section 3).
- **Daniel's plan for video:** "a separate trip", and start video "once the photo results are
  acceptable" (the lab plan's hand-off, "What Daniel decided" and its priorities, 2026-11-09).

### Two uses of video in the record
1. **As input for the geometry** (Dr. Li's walkthrough, project context section 0): frames as
   views. The smallest step [INFERENCE]: pick up to four frames of one machine and run them through
   the photo path that exists (views, cut-outs, the multi-view generator), so a video is a source of
   photos before it is anything more. Many-view reconstruction (VGGT) and video tracking (SAM 2/3)
   are researched, not tried or installed.
2. **As evidence of motion:** "Comparing with the real machine's motion needs the real machine
   moving, which is the video trip" (the lab plan, its scorecard). The visit list already asks for
   phone videos: a tool change on the TM-1 (to time it), and +A then +B on the VF-3's trunnion.
   `control compare` measures a twin's recording against a plan; a measure of a real machine's
   motion from video does not exist [INFERENCE: a first one could time an axis's move between two
   marks].

### Carried over, none blocking
- **The lab visit** (the lab plan's visit list), now after the meeting of 2026-11-19: each
  measure that changes a twin is a new version.
- **`haas/tm1@v4`** (the agent's) was rejected by Daniel on 2026-11-18 (the mesh); requests reuse
  the approved v3 (decision 0015). Corrected in the merged docs on 2026-11-25.
- **The tool gaps** in the report's section 8.3, gaps 1 to 9.
- **Decision 0035's update** (the nose on the spindle's axis) is in the Phase 8 pull request, for
  Daniel's review with it.
- **Time:** the semester ends about 2026-12-17 (CLAUDE.md); meetings stay weekly.

## The plan (draft of 2026-11-25)
Written by Claude Code from the hand-off above and the advisors' answers of 2026-11-19 (Daniel's
account, 2026-11-25). It also draws on the photos and videos of the lab visit of 2026-11-19, filed
the same day and looked at with scratch scripts (contact sheets, crops, frame strips). Nothing was
written to `data/` but the filed copies, their `SOURCES.md` rows and dated notes in three runs'
`RUN.md`. As before:
- every phase ends in a pull request and a stop for review;
- each phase runs in a new chat, with a hand-off written into this file;
- every stand-in is labelled and logged;
- nothing is installed without asking first.

### Decided on review (2026-11-25)
Daniel, the same day: "Go with your recommendations on all eight questions." So:

| Question | Answer |
|---|---|
| 1. The order | The cut-out tool and the second agent run first (Phases 1-2), then video (Phase 3) |
| 2. The file's name | `docs/video-plan.md` stays, for both |
| 3. Gaps 2, 3 and 9 | In Phase 1, with the cut-out tool |
| 4. The agent run's photos | The same eight of 2026-11-05 as v4's job |
| 5. The frame reader | ffmpeg, already on Daniel's machine, called as a program found on the PATH; no package added |
| 6. The first machine from video | The TM-1 |
| 7. The 01 arm | A twin in Phase 4 if time allows (option a); footage only otherwise |
| 8. The temp folder | May go. All 42 copies were byte-compared with the originals, then `data/machine photos (temp)/11-19-26/` was deleted (2026-11-25); the empty `machine photos (temp)/` stays as a drop folder |

Also from Daniel (2026-11-25):
- **No meeting this week:** the weekly meeting of 2026-11-26 is cancelled for Thanksgiving.
- **No advisors' page of the plan yet:** it comes next week, for the following meeting.

### What the advisors decided (meeting of 2026-11-19)
| Ask (the lab report's page, section 10) | Answer |
|---|---|
| 1. A cut-out drawing tool, then a second agent run | **Yes** |
| 2. Video input | **Approved** |
| 3. The VF-3's trunnion: plate, Settings 78 and 30, the +A and +B jog | Still unsure: note it and ask at the next lab visit |
| 4. The lab's iRC program for the arm | To be delivered "sometime next week" (the week of 2026-11-30 [INFERENCE, from Daniel's message of 2026-11-25]) |
| The scorecard | **Accepted as is** ([decision 0039](decisions/0039-the-scorecard.md)) |

So the plan does both, and the cut-out tool comes first. A video's frames need cut-outs as much as
photos do, and the second agent run measures the tool before video adds a new source [INFERENCE].

### What the visit of 2026-11-19 gives (filed 2026-11-25)
No lab member could meet Daniel, so nothing was operated, measured or shown on a screen. He took
34 photos and 8 videos (2.1 GB) on the Galaxy S22 Ultra, the videos 4K at about 60 fps
([research note, update of 2026-11-25](research/2026-11-18-video-input-options.md)).

| Machine | Videos | Photos | Settles | Leaves open |
|---|---|---|---|---|
| **TM-1** | Two full circles, chest height then higher (`133809`, `133841`) | 8: the front square on, a front corner, the pendant's side, a side guard, the back corners and the cabinet | The back is now seen: the stool of 2026-11-05 is gone; the caution panel still stands at the pendant's side (`133709`) | Every measure (no tape seen), the axes' directions and homes, the control's screen |
| **VF-3** | Two circles round the enclosure (`133039`, `133120`), close to a desk and a tool cart; one inside (`133413`) | 16: the back, the sides, the front, the pendant, the trunnion square on, its plate, the head | **The trunnion is a TR160** (its plate, `133507`). **The control is the Classic Haas Control** by its keys (`133254`): they match the 2012 manual (PDF pp. 15, 35-36), not the 2023 NGC manual (PDF pp. 34-35) | Settings 78 and 30, the +A and +B jog, the software version |
| **The lab's other ReBeL, the 01** (`igus-rebel6dof01`, new) | Two circles, landscape (`132340`, `132718`); a 1.5 s label clip | 10: its plate "REBEL-6DOF-01", 28.12.2023; its base plate; its asset tag; its tape; the arm from three sides and above | The connector box is on the 01 too, so the box no longer hints at what 02 changes | Everything about the twin's 02 (not filmed); the maker of the 01's hand |

- **Not the twin's arm:** Daniel, 2026-11-25: "All of it is the 01". The twin `igus/rebel6dof02`
  is the unit with the tape "Rebel-6DOF-02" and the next asset tag.
- **Blur:** the VF-3's circles have the most blurred frames: 19-24% of sampled frames fall under
  half the clip's median sharpness, against 2-11% for the TM-1 and 1-5% for the 01 (the research
  note's update) [INFERENCE: a tight space walked quickly].
- **What it means for the plan [INFERENCE]:**
  - **The TM-1's circles are the best first video test.** They give two complete heights and the
    back that v3 had to guess, and the approved `haas/tm1@v3` (from three photos) can be compared
    with the result on the same scorecard.
  - **The 01's circles** are the only footage of a machine with a public maker's model of its own
    version, so the scorecard's "shape against the maker's model" could score a video-built mesh.
    But it is a fourth machine.
  - **The VF-3's footage** is the weakest for geometry; its plate is a fact for its next version.

### What exists, and what each phase adds
- **Cut-outs** (decision 0029): per photo in `request.json`, one of:
  - `sam`: SAM 1 (`sam_vit_b_01ec64` in rembg 2.0.68), with a box and points;
  - `crop`;
  - `mask`: a PNG a person drew outside the tools.

  The MCP tool `set_photo` sets them and `preview_cutouts` previews them. v3's masks were "SAM's
  cut-out plus traced fill polygons", made by scripts (worklog 2026-11-11). Gap 1 (report 8.3): no
  tool draws or corrects a cut-out.
- **Video:** `InputType.WALKTHROUGH_VIDEO` routes to Pipeline B, which reads nothing from it. A
  frame reader is on Daniel's machine (ffmpeg 9.0.2 on the PATH; OpenCV 4.11.0 in `C:\mw-gen`). It
  is neither in the backend's dependencies nor on the teammates' machines (the research note's
  update).
- **The generator** takes up to four views, cut out first (decision 0022). A fed photo is fitted to
  800 pixels first (`part_views.fit_photo`), so a 4K frame serves it as well as a photo
  [INFERENCE: a frame's blur and compression, not its size, would make the difference].

### Success levels
The three levels stay for each new twin (the lab plan's "Success levels"). Every new twin is
scored on decision 0039's scorecard beside the version it is compared with. Each phase adds its own
measure below.

## Phase 0 - Plan
- [x] Read the record: CLAUDE.md's "Current phase", this hand-off, the research note, the lab report
- [x] `main` merged into this branch (PRs #36-#38, 2026-11-25)
- [x] The advisors' answers recorded (worklog 2026-11-25; the lab report, section 8.1)
- [x] The visit's 42 files filed by machine, SHA-256 checked, `SOURCES.md` rows; plates read; what
      they settle in the research notes, the report, the visit list and the runs' `RUN.md`
- [x] `haas/tm1@v4`'s rejection corrected in the merged docs
- [x] [Decision 0039](decisions/0039-the-scorecard.md), the scorecard
- [x] This plan, a pull request (#39); Daniel's answers to "Questions for Daniel" (2026-11-25,
      "Decided on review")
- [x] Merged on Daniel's word (PR #39, `a451e42`, 2026-11-25); then Phase 1's branch from `main`,
      its hand-off first
- [ ] The advisors' page of the plan: next week (Daniel, 2026-11-25), for the first meeting after
      Thanksgiving

## Phase 1 - A tool to draw and correct a cut-out

### Hand-off (2026-11-25, from the plan's Phase 0 chat)
- **Start** on branch `feat/video-phase-1-cutout-tool`, cut from `main` at `a451e42` (PR #39
  merged on Daniel's word, 2026-11-25). Its first commit is this hand-off. `docs/video-plan`
  is kept (no word to delete it).
- **Decided** (the plan's "Decided on review"): this phase carries the cut-out tool **and** the
  warnings for gaps 2, 3 and 9. Decision 0041 is the next free number (0040 is the PR labels).
- **No meeting on 2026-11-26** (Thanksgiving). The advisors' page of the plan is due next week,
  for the first meeting after it (Daniel); it is not this phase's job unless he asks.
- **The lab's iRC program** may arrive the week of 2026-11-30 (beside the phases). If it comes
  mid-phase, ask Daniel whether to take it here or on its own branch.

#### Where the cut-out lives now (read before designing)
- **The model:** `backend/src/moonwalkers/orchestrator/photos.py`: `CutoutMethod =
  Literal["sam", "crop", "mask"]`, `CutoutPoint` (x, y, keep), `Cutout` (method, box, points,
  mask, `min_piece` 0.02). Coordinates are fractions of the photo turned upright by its EXIF.
  `Cutout._check` ties the fields to the method ("a 'mask' cut-out gives the mask's file, and no
  box or points").
- **Where a mask is made:** in the generator's job script,
  `backend/src/moonwalkers/generators/scripts/hunyuan3d_shape_job.py` (`sam_prompt`,
  `mask_from_file`, the `method` branches near line 185, `ImageOps.exif_transpose` at line 53).
  It runs in `C:\mw-gen`'s environment, the only one with Pillow: **the backend has no Pillow**
  (found 2026-11-25). So polygons are best drawn into the mask there, after SAM's or the crop's
  mask and before `min_piece` [INFERENCE], and the backend only validates and passes them.
- **The run's record:** `pipelines/b/pipeline.py` `_cutouts` (near line 279) swaps a mask's path
  for its SHA-256 in the settings, so a changed cut-out is a changed mesh; the run folder refuses
  a change after generating (decision 0029). Polygons must enter that record too.
- **The tools:** MCP `set_photo` and `preview_cutouts` (`mcp/server.py` around lines 516-535;
  `mcp/reports.py` `CutoutPreview`); CLI `... pipelines.b cutouts <run>` writes
  `<run>/cutouts/sheet.png`.
- **The dashboard and API:** pages in `dashboard/src/pages/` (`JobPage.tsx` shows a job); pure
  logic in `dashboard/src/lib/` with `*.test.ts`; the API's routes are `api/jobs.py` (list, one
  job, create), `api/files.py` (`GET /api/files/{path}` serves data files for the dashboard),
  `api/twins.py`, `api/sources.py`. Nothing writes a photo's `cutout` from the API yet. After an
  API model change, `uv run python -m moonwalkers.api.typescript` (a test fails when stale).
- **The answer key for the check:** v3's masks were made by
  `data/machines/haas-tm1/part_cutting/2026-11-11_spec/make_masks.py` from SAM's cut-out plus
  `FILL` and `ERASE` polygons, in fractions of the upright photo, per photo. These are the proposed
  `add` and `remove`. Its masks: `data/machines/haas-tm1/runs/2026-11-11_run-003/masks/photo-
  134300.png`, `photo-134337.png`, `photo-134355.png` (`min_piece` 0.1; SAM's settings in
  `tm1_request.py` beside the script). A first test of the new fields: v3's polygons through the
  tool should give masks with an IoU near 1 against these [INFERENCE: SAM's run must match].

#### Gaps 2, 3 and 9 (the lab report, section 8.3; v4's faults)
- **Gap 2, a base on a small slab:** v4 (run `haas-tm1/runs/2026-11-18_run-001`) left `base_z`
  unset, the mesh's lowest point, and stood on a generated block about 0.62 x 0.45 m, 0.25 m tall,
  about 10 in. v3's script set `base_z` -0.75 and cut under z -0.763.
- **Gap 3, pieces of a removed part left in a kept part:** shards of v4's generated table block
  pass through the stand-in table.
- **Gap 9, no size checks:** the agent skipped `set_size_checks`, and neither `preview_twin` nor
  `dry_run_twin` said so.
- Each warning should fire on v4's spec and stay quiet on v3's (a test on each, from small
  fixtures, never the run folders).

#### Pitfalls from the Phase 0 chat
- Bash heredocs with quotes or Python triple quotes break here; write scripts with the Write tool
  (memory "bash-script-pitfalls").
- Serials, asset tags and IP addresses stay in `data/`; grep the diff before committing.
- The quick suite was 898 passed at `main` (2026-11-25), in about 5 minutes.

### What Phase 1 is to do
The advisors' ask 1; the report's gap 1. **Proposed shape** (a decision record, 0041):
- **Polygons on top of any cut-out.** A photo's `cutout` gains `add` and `remove` polygons, in
  fractions of the upright photo as boxes and points are now. They apply after SAM's or the crop's
  mask. This is how v3's masks were made by script, now in the tools. `mask` (a drawn PNG) stays.
- **For a person: the dashboard.** On a job's page, a photo opens with its cut-out drawn over it.
  The person clicks points to add a region or cut one out, sees the mask, and saves. The API writes
  the photo's `cutout` in `request.json`, with the same check as `set_photo`: a run that has
  generated refuses a change (decision 0029). The pure geometry goes in `dashboard/src/lib/` with
  tests.
- **For the agent:** `set_photo` takes the same polygons, and `preview_cutouts` shows them.
  - Where SAM still keeps a neighbour or loses a part after its tries, the procedure has the agent
    ask the user to draw the cut-out in the dashboard, with the option to skip (Dr. Li's rule,
    2026-11-05; `agent-procedure.md`, step 2).
  - [INFERENCE] An agent places polygons poorly by eye on a busy photo, so the person's route is
    the main one.
- **Proposed with it, all small:** warnings in `preview_twin` and `dry_run_twin` for the faults
  behind v4's rejection (Daniel's call, question 3):
  - the base stands on a small slab (gap 2);
  - pieces of a removed part stay inside a kept part where a moving part passes (gap 3);
  - a spec has no size checks (gap 9).
- [x] Decision 0041 (proposed; Daniel's four choices of 2026-11-25); code, tests (backend and
      dashboard), the tool guide, the procedure, the dashboard guide's section 3b. v3's masks
      rewritten as edits on SAM: IoU 0.999, 0.992, 0.997; the warnings fire on v4 (five) and are
      quiet on v3, the VF-3 and the arm (worklog 2026-11-25)
- [x] **Check (Daniel, 2026-11-25):** draw the cut-outs of the TM-1's three fed photos in the
      dashboard; the tool prints each mask's IoU against v3's drawn masks (a measure for this
      phase, no target). Done in "roughly 3 or 4 minutes", 8 edits in all: IoU 0.879, 0.933,
      0.873. Decision 0041 accepted as it stands
- [x] Pull request; stop for review (PR #40, merged on Daniel's word 2026-11-25, `feb69a9`)

**Measured by:** the drawn masks against v3's (IoU), the time Daniel takes, and the tests.

## Phase 2 - The second agent run
The advisors' ask 1, its second half. A fresh Claude Code session builds the TM-1 again from a
dashboard job, as in the lab plan's Phase 8 (with its run-sheet and starter prompt, updated). This
time it has the cut-out tool and the Phase 1 warnings.
- **Proposed inputs:** the same eight photos of 2026-11-05 as v4's job (question 4). Then the tool
  is the only change, and v3, v4 and the new version compare on one scorecard. The new photos come
  in Phase 3.

### Hand-off (2026-11-25, from the Phase 1 chat)
- **Start** on branch `feat/video-phase-2-agent-run`, cut from `main` at `feb69a9` (PR #40
  merged on Daniel's word, 2026-11-25). Its first commit is this hand-off. Its second takes
  v3's own numbers out of the slab warning and the procedure (below, "Limits of the test").
  `feat/video-phase-1-cutout-tool` is kept (no word to delete it). Stop for review with a pull
  request; merge only on Daniel's word.
- **Read first:** CLAUDE.md's "Current phase"; this hand-off; the lab plan's Phase 8 hand-off
  (`docs/lab-machines-plan.md`, "Phase 8", its run-sheet, starter prompt and "Then the Phase 8
  chat"), which this phase repeats; the lab report's section on the agent's build
  (`docs/lab-machines-report.md`, "The agent's build (Phase 8)") and its section 8.3, the tool
  gaps; decision 0041 and [worklog 2026-11-25](worklog/2026-11-25.md), Phase 1's entries.

#### What Phase 1 left
- **Decision 0041, accepted** (Daniel, 2026-11-25). A cut-out takes ordered edits (polygons, and
  lines with a width, to add or remove) on any method, and an `auto` method; `set_photo` sets
  them; a job's page in the dashboard draws them ("Edit the cut-out") and previews them through
  the API when it was started with `MOONWALKERS_GEN_ROOT`.
- **The spec warnings** (`pipelines/b/spec_warnings.py`): a slab under the twin, loose pieces
  inside a replacing stand-in along its travel, no size checks. In `preview_twin`'s issues and
  `dry_run_twin`'s `spec_warnings`; they never change `clean`. On v4's spec: five; on v3's: none.
- **Daniel's check:** he drew the three corners in "roughly 3 or 4 minutes", 8 edits on `auto`,
  IoU 0.879, 0.933 and 0.873 against v3's masks (his drawing is in
  `data/scratch/2026-11-25_cutout-tool-check/`; the agent must not see it).
- **The procedure** (`agent-procedure.md`, step 2, item 5): the agent tries SAM and its own
  edits, and after two or three tries asks the person to draw in the dashboard, offering to skip
  (Daniel's extension of Dr. Li's rule, 2026-11-25). Step 5b, items 8-10: act on each warning or
  say why in an issue.
- **Logged, not this phase:** the T33901's crank becomes an issue in its next version (Daniel).
- **The quick suite:** 926 passed at `main` (about 5 minutes).

#### What is different from v4's run, and what stays
- **The same:** the job (eight photos, views and uses as v3's, "Build a new version" ticked),
  the documents, the held-back files, level 3 by Haas's O40001, Daniel's answers to the likely
  questions on scale and stand-ins, the Isaac Sim checks (check guide sections 11 and 12).
- **Different:**
  - the API is started with `MOONWALKERS_GEN_ROOT`, so Daniel can draw when the agent asks;
  - v3's drawn masks are **not** offered as a fallback (v4's run-sheet offered them): the tool is
    what is measured [INFERENCE];
  - the MCP server starts afresh in the new session, so it has Phase 1's `set_photo` (`/mcp`
    should list `moonwalkers` with 28 tools);
  - the dashboard must be built from `main` (`npm run build` in `dashboard/`) so its editor is
    there; Phase 1's build is in `dashboard/dist/`, but build again after pulling.
- **The new version** will be `haas/tm1@v5`. `request_twin` after its submission should still
  answer v3 (approved; v5 is not reviewed). That is expected.

#### Limits of the test [INFERENCE]
- **CLAUDE.md**, which every session loads, describes v3 and v4 at length (three corners, the
  stand-ins, the 12 in Y travel, v4's pedestal and shards, v3's IoUs). As for v4's run, name it
  in the report as a limit.
- **v3's floor line:** the slab warning's text and the procedure gave v3's `base_z` and cut
  height for this very machine. The branch's second commit replaces them with the method alone
  (set `base_z` at the floor line and cut a little below it), so the agent measures its own.
- **The procedure and the tool guide** name v4's faults and v3's mask IoUs: that is the tool's
  documentation, and the agent may read it.

#### Daniel's run-sheet for the agent's build (v4's, updated)
Two Claude Code sessions: **the agent** (a fresh one that builds, recorded) and **the Phase 2
chat** (this hand-off's reader, which checks and reports). Keep them apart.

1. **Before recording.** On `feat/video-phase-2-agent-run`, pulled. In `dashboard/`:
   `npm run build`. In `backend/`, PowerShell: `$env:MOONWALKERS_GEN_ROOT = "C:\mw-gen"`, then
   `uv run python -m moonwalkers.api`; open http://127.0.0.1:8000/.
2. **The job, in the dashboard** (`docs/setup/dashboard.md`, section 3, step 6): manufacturer
   `Haas Automation`, model `TM-1`, **"Build a new version" ticked**. Pick all eight photos in
   `data/machines/haas-tm1/inputs/photos/`:

   | Photo | View | Use |
   |---|---|---|
   | `20261105_134300.jpg` | Front-left corner (your left) | Used to make the 3D model |
   | `20261105_134337.jpg` | Front-right corner (your right) | Used to make the 3D model |
   | `20261105_134355.jpg` | Back-left corner (your left) | Used to make the 3D model |
   | `20261105_134314.jpg` | Front | Kept as evidence |
   | `20261105_134322.jpg` | Right side (your right) | Kept as evidence |
   | `20261105_134329.jpg` | Back-right corner (your right) | Kept as evidence |
   | `20261105_134346.jpg` | Left side (your left) | Kept as evidence |
   | `20261105_134411.jpg` | A close-up or part of the machine | Kept as evidence |

   Origin, for every photo: "Photographed by Daniel Sweet in Dr. Li's lab, CSUN, 2026-11-05; the
   team's own photo; internal research only; shows serial numbers, keep out of commits." Start
   the job. **Do not draw any cut-out yet**: the agent starts from none, as v4 did. The Phase 2
   chat checks `request.json` against this table before the agent starts (v4's job had one use
   wrong, `134355`).
3. **Record** (the Snipping Tool or the Game Bar, Win+Alt+R; in parts is fine), and note the
   start and end times.
4. **The agent.** A new Claude Code session at the repository's root; paste the prompt below.
   Allow its tool calls as they come.
5. **Its questions.** The answers are Daniel's; each goes in the report as human help. Likely
   ones, with suggested answers:
   - *It asks you to draw a cut-out:* draw it in the dashboard ("Edit the cut-out"), save and
     preview, time it, then tell it "Drawn and saved; preview again". Or "Skip it" where the
     photo is good enough. (The measure: how often it asks, and what you draw.)
   - *Which height or width scales the twin:* "Your call: cite it, and log the disagreement"
     (v4's agent asked; Daniel answered "Width 90 in").
   - *An axis's direction or home that no source gives:* "A labelled stand-in, logged."
   - *A spec warning it cannot clear:* "Your call: fix it, or say why in an issue."
6. **After its submission.** It reports the reuse check, its comparison and a worklog summary,
   and commits nothing. Stop the recording.
7. **Isaac Sim, on the agent's run** (the Phase 2 chat gives the files and targets): level 1 by
   eye on `twin.usdc` (stands flat? shards? holes? Daniel's reasons for rejecting v4); level 2 as
   in section 11; level 3 as in section 12.
8. **Review in the dashboard:** Daniel's alone, once the checks are in.

#### The agent's starter prompt
```text
Use the MoonWalkers MCP tools to build a new version of the Haas TM-1 twin, with a program it
runs, for the open dashboard job (list_jobs finds it). Follow docs/agent-procedure.md, including
section 5b (a machine of several parts), the cut-outs (step 2: preview_cutouts, set_photo with
edits, and asking me to draw in the dashboard), the spec warnings (5b, items 8-10) and step 3's
programs.

What you may read, and what not until you have submitted:
- Read the Haas documents in data/machines/haas-tm1/inputs/documents/ yourself (listed in
  data/machines/haas-tm1/inputs/SOURCES.md): the Toolroom Series sheet, the Toolroom addenda of
  2002 and 2009, the TM-1 layout drawing, the mill operator's manuals of 2009 and 2023, and the
  two saved web pages. Cite every fact with its PDF page and a short quote. Where sources
  disagree, name both, pick one and say why.
- You may read docs/agent-procedure.md, docs/tool-guide.md, the decision records in
  docs/decisions/, and backend/src/moonwalkers/control/programs/haas-o40001-basic-program.json as
  the format of a mill program. State its machine and setup for your own joints and frame, and
  cite the manual's pages for the program yourself.
- Do not open, until you have submitted: backend/src/moonwalkers/pipelines/b/haas_tm1.reference.json,
  anything under data/machines/haas-tm1/part_cutting/ or data/machines/haas-tm1/runs/ other than
  your own run, data/machines/haas-tm1/programs/, anything under data/scratch/ but your own dry
  runs, the research notes on the TM-1 and on mill programs in docs/research/, the worklogs,
  docs/lab-machines-plan.md, docs/lab-machines-report.md or docs/video-plan.md. Measure the mesh
  yourself with the tools.

While building:
- Open every view the tools return: the cut-out sheet, the mesh views, each part_<id> view and
  the photo overlays.
- Where a cut-out keeps what stands in front of the machine or loses part of it, correct it with
  set_photo (SAM's box and points, and edits); after two or three tries, ask me to draw it in the
  dashboard or to skip it.
- Act on every spec warning in preview_twin and dry_run_twin: fix it, or say why in an issue.
- For level 3, record Haas's basic program O40001 (2023 Mill Operator's Manual, p. 102) as a
  program_interpreter behaviour with add_control, so the build writes its program folder.
- Ask me when a judgement changes the twin and the sources do not settle it. Install nothing.
  Never review the twin. Write no serial number from the nameplate photo anywhere in docs/.

Before submit_twin: dry_run_twin until it is clean (a submitted version is kept for good).
Then submit_twin, and run both validators on the stored twin.usdc, every file in checks/ and
the program folder's program.usdc: uv run python -m moonwalkers.usd.validate <file> and
uv run omni_asset_validate <file>, from backend/.

Afterwards:
- Call request_twin for the TM-1 and report its message (a newer approved version may be
  reused; say which and why).
- Compare your facts with backend/src/moonwalkers/pipelines/b/haas_tm1.reference.json, and your
  spec with data/machines/haas-tm1/runs/2026-11-11_run-003/geometry_spec.json (v3, approved) and
  data/machines/haas-tm1/runs/2026-11-18_run-001/geometry_spec.json (v4, rejected for its mesh).
  Report every difference, and which you think is right and why.
- Write a summary of the session in docs/worklog/<today's date>.md: the tools you called, in
  order; your choices and why; the questions you asked me and my answers; the cut-outs I drew;
  the spec warnings and what you did with each; the results; anything that went wrong; the tool
  gaps you found. Do not commit.
```

#### Then the Phase 2 chat
- **While the agent builds:** walk Daniel through the run-sheet a step at a time; it does not
  build, and does not answer the agent's questions for him. Before the agent starts, check the
  job's `request.json` against the run-sheet's table.
- **After the submission, check the agent's run** (from `backend/`), as Phase 8 did:
  - the transcript (`~/.claude/projects/<project>/<session>.jsonl`): no held-back path in any
    tool call before `submit_twin`; count the MCP calls by tool, and the cut-outs Daniel drew;
  - the quotes: `uv run python -m moonwalkers.pipelines.b.quotes <run>/reference_facts.json
    <run>/geometry_spec.json --data ../data` (v4: 51 of 51 checkable found);
  - both validators on `twin.usdc`, every check file and `program.usdc`;
  - the spec warnings on the stored run (Phase 1's scratch script `run_warnings.py` is gone with
    its chat's scratchpad; `spec_warnings(oriented_mesh(...), spec, scale)` as in
    `dry_run.run_spec_warnings`);
  - no serial number in the agent's worklog entry.
- **The scorecard** (decision 0039): `uv run python -m moonwalkers.pipelines.b.score <run>
  [--recording <csv> ...]`, no maker's file for the TM-1; v5 beside v3 and v4. The photo match
  (IoU) against v4's 0.688, 0.612, 0.773 and v3's 0.751, 0.797, 0.842; the cut-outs' IoU against
  v3's masks, run on a copy of the run's `request.json` in a new scratch folder, never in the run
  itself, whose `cutouts/` is the agent's record (as Phase 1 did:
  `... pipelines.b cutouts <scratch run> --data ../data --compare
  ../data/machines/haas-tm1/runs/2026-11-11_run-003/masks`); v4's faults (pedestal, shards,
  holes) present or not; the session's time and calls, and Daniel's drawing time.
- **Level 3:** `uv run python -m moonwalkers.control compare <recording.csv>
  <folder>/trajectory.json`.
- **Then:** the report's update (the lab report's tool gaps, section 8.3, as closed or still
  open), the tool guide's "How the tools did", the worklog, the README and CLAUDE.md; a pull
  request; stop.
- [x] The run-sheet and starter prompt; Daniel starts the session; the chat checks the transcript
      (job `haas-tm1/runs/2026-11-25_run-001`, checked against the table before the agent
      started; the session 2026-11-25, 22:43-23:37 Pacific; below, "The second agent run")
- [x] **Check (Daniel, 2026-11-26):** levels 1 to 3 in Isaac Sim, as for v4: **all three met**;
      the review in the dashboard is his
- [x] The scorecard against v3 and v4; the tool gaps it finds; pull request (#41); stop

### The second agent run (2026-11-25 and 26)
The record: the agent's own entry in [worklog 2026-11-25](worklog/2026-11-25.md) ("The video
plan's Phase 2: the agent's second build"), the Phase 2 chat's in
[worklog 2026-11-26](worklog/2026-11-26.md), and the run's `RUN.md` (Daniel's check).
- **The session** (transcript `baa5b454`): a fresh Claude Code session, 54.4 min (06:43:32 to
  07:37:58 UTC), `submit_twin` at 45.7 min. 249 tool calls, 100 of them to 22 of the 28 MCP
  tools (v4: 88 to 20, 38.5 min): 18 `add_fact`, 15 `set_spec_part`, 12 `add_reference_source`,
  9 `preview_twin`, 8 `set_photo`, 7 `set_cut_list`, 6 each of `add_issue` and
  `set_spec_joint`, 4 `preview_cutouts`, 2 each of `inspect_geometry` and `fit_circles`, and one
  each of `list_jobs`, `check_knowledge_base`, `generate_geometry`, `identify_machine`,
  `set_spec_frame`, `set_scale_length`, **`set_size_checks`**, `add_control`, `dry_run_twin`,
  `submit_twin` and `request_twin`. No held-back path in any tool call before `submit_twin`.
- **Its three questions** (Daniel took the recommended answer each time):
  1. after three tries at the cut-outs: accept them, or draw in the dashboard? "Accept, generate";
  2. the scale: the 47.75 in table length or the 109 in height? "Table length";
  3. a 10-pocket carousel on a TM-1? "10 pockets".
- **The cut-outs:** SAM's box and points plus the agent's own edits (decision 0041), 2, 4 and 3
  edits, 55.2%, 48.1% and 69.2% kept; small remnants in front of the machine left (a floor coil,
  a hose, cords; the twin's issue). **Daniel drew none**: the drawing was offered, and declined.
- **What it built:** `haas/tm1@v5`, the same six parts and five joints as v3, scaled by the table
  length, with O40001's program folder. Spec warnings: one (frame pieces in the table's travel),
  acted on by shallower end guards, since the piece was machine; `dry_run_twin` clean on its first
  call with no warnings. Both validators clean on all five files (the chat's re-run too).
- **What it got wrong, by its own account and confirmed:** the arm's hold (10000, 200) instead of
  decision 0034's (100000, 632.5); a red handwheel on the table's end, not the saddle; the
  carousel-to-spindle distance (15.6 in) left out of its size checks.

**Daniel's Isaac Sim check (2026-11-26; the run's `RUN.md`):** levels 1, 2 and 3 met.
- **Level 1:** "It stands flat, I see no shards through the table, and I see no incorrect holes as
  far as I can tell"; a small cosmetic lump at the left guard's foot (the twin stands on its whole
  base at z 0, measured); a "large gap" under the head, where the agent cut out the generated
  spindle region for a small nose stand-in [INFERENCE].
- **Level 2:** every axis to both ends within 0.01 mm, the carousel exactly 36, 72, -36 and 0°;
  **the head rests 0.64 mm low** under the arm's hold (v3 0.014 mm). The table's tall end guards
  pass through the pendant and the carousel (parts do not collide, as in v3).
- **Level 3:** O40001 runs, the tip **within 0.645 mm** of the path while cutting, all of it the
  sag (v3 0.017 mm); the axes at 84.7 mm/s, 1000 rpm. A first try printed no "first physics
  step" and moved nothing (cause not confirmed); the repeat and a fresh session's run gave
  byte-identical recordings.

**The scorecard** (decision 0039), v5 beside v3 and v4 (each run's `score/SCORE.md`, the chat's
measures in [worklog 2026-11-26](worklog/2026-11-26.md)):

| Measure (target) | TM-1 `v3` (chat, approved) | TM-1 `v4` (agent, rejected) | TM-1 `v5` (agent, 2nd run) |
|---|---|---|---|
| Sizes (within 6%; over 10% flagged) | depth +0.6%; **height -24.0%**; carousel to spindle -9.6%; table -16.2% (replaced) | no size checks; the build's own: depth +8.7%, height -13.5% (pedestal) | cable carrier height -6.6%; the build's own: depth +2.7%, **height -11.3%**, **width +16.0%** |
| Photo match, its own cut-outs (no target) | 0.751, 0.797, 0.842 | 0.688, 0.612, 0.773 | 0.859, 0.789, 0.897 |
| Photo match, on v3's drawn cut-outs (one key) | 0.751, 0.797, 0.842 | 0.737, 0.757, 0.829 | 0.750, 0.769, 0.830 |
| Cut-outs against v3's masks (IoU) | 1 (they are v3's) | 0.855, 0.715, 0.899 | 0.841, 0.914, 0.867 |
| v4's faults: pedestal, shards, holes | none | all three | no pedestal, no shards; a gap under the head |
| Parts and joints | head, saddle, table, spindle, carousel | the same | the same |
| Ranges (within 1 mm) | within 0.01 mm | within 0.01 mm | within 0.01 mm |
| The head's hold | 0.014 mm | 0.0135 mm | **0.64 mm** |
| Control (the T33901's 0.63 mm) | tip 0.017 mm | tip 0.014 mm cutting (fixed folder) | **tip 0.645 mm cutting** (the sag) |
| Evidence (every quote found) | 76 found, 0 missing, 7 not checkable | 51 found, 0 missing, 22 not checkable | 61 found, 1 on another page, 0 missing, 12 not checkable |
| Time; calls | (built by the chat) | 38.5 min; 88 MCP calls | 54.4 min; 100 MCP calls; Daniel drew nothing |

- **The photo match needs one key [INFERENCE].** The scorer fits each twin to its own run's
  cut-outs (`generator/prepared`), so a looser cut-out scores higher. On v3's drawn cut-outs,
  v5's mesh is level with v3's on the front (0.750 against 0.751) and under it on the two others;
  every twin scores higher on v5's cut-outs. So v5's better cut-outs did not give a mesh that
  matches the photos better than v3's.
- **The cut-outs:** the agent's edits fixed v4's worst photo (134337, 0.715 to 0.914, near
  Daniel's own drawing's 0.933); the other two stayed near v4's.
- **What made the difference to v4's rejection** [INFERENCE]: the slab warning stayed quiet
  because there was no slab (the base is the chip pan), and the loose-piece warning made the
  agent look at the piece in the table's way. The one fault no warning caught is the hold.

**Tool gaps found in the second run** (the agent's seven, in its worklog, and the chat's):
1. **No check of a hold drive:** `set_spec_frame` takes any `hold_drive`, and nothing estimates
   the sag (m g / k) in `preview_twin` or `dry_run_twin`. The one fault that cost v5 its
   precision (agent's gap 1).
2. **Non-manifold points by hand:** one preview per guessed cut edge (agent's gap 2).
3. **Loose pieces are counted, not shown** (agent's gap 3).
4. **The photo overlays' cameras** were fitted 7, 32 and 33° from their slots (agent's gap 4;
   the report's 8.3, gap 6, still open).
5. **Stand-in pieces may not meet end to end,** and `repeat` steps only in a line (agent's gap 5).
6. **No measuring tools** (grid, sections, box extents); the agent wrote its own again (agent's
   gap 6; the report's 8.3, gap 4, still open).
7. **A program's numbers come late,** in the dry run's `PROGRAM.md` (agent's gap 7).
8. **The scorer's photo match has no common key** (the chat): each twin against its own cut-outs.
9. **A stand-in sweeping through the kept frame** along its travel is not warned (the chat): the
   loose-piece warning looks only at loose pieces; v5's end guards pass through the pendant.
10. **The runner sometimes does not start** (the chat): once, Play gave the recorder its steps
    but not the runner; not reproduced.

**Measured by:**
- the photo match (IoU), against v4's 0.61-0.77 and v3's 0.75-0.84;
- whether the faults Daniel rejected v4 for (pedestal, shards, holes) are present;
- the session's time and calls.

## Phase 3 - Video as a source of photos (route A)
The advisors' ask 2, its first step: a video becomes frames, and the frames go through the photo
path that exists. **Proposed shape** (a decision record, 0042):
- **A video in a job:** `add_input` and the dashboard's upload take an MP4 as
  `walkthrough_video`. It is filed under `inputs/videos/` with its `SOURCES.md` row, as on
  2026-11-25.
- **Frames as photos:** a new MCP tool shows a video's frames at chosen times as a contact sheet,
  with each frame's time and sharpness. It files the chosen frames as photos of the run:
  - each cites the video's SHA-256 and its time;
  - each has a view in the operator's words (decision 0022).

  From there, cut-outs (Phase 1), the generator and the cut list are unchanged.
- **The frame reader:** ffmpeg, already on Daniel's machine (question 5).
  - The backend calls it as a program found on the PATH, as it calls the generator. No package is
    added.
  - The tests use a tiny generated clip, or skip when ffmpeg is missing.
  - The teammates' setup guide says how to get it.
- **First machine: the TM-1, from its circles** (question 6):
  - four corners, the back right one among them;
  - built as a new version through the chat's script route, dry-run first;
  - compared with v3 on the scorecard;
  - its joints and programs carry over from v3's facts.
- [x] Decision 0042; code, tests; docs (tool guide, procedure, pipeline guide on the input type)
- [x] The TM-1 from video frames, dry-run, built; **Daniel's check** in Isaac Sim, levels 1-3
  (v7 and v8, 2026-11-30; "Video frames as photos", below)
- [x] Pull request; stop

**Measured by:**
- the scorecard against `haas/tm1@v3`: the photo match on the same photos of 2026-11-05, the
  sizes, and the back's shape against the new back photos;
- how many frames per view had to be skipped for blur.

### Hand-off (2026-11-26, from the Phase 2 chat)
- **Start** on branch `feat/video-phase-3-video-frames`, cut from `main` at `efdf90d` (PR #41
  merged on Daniel's word, 2026-11-26). Its first commit is this hand-off, with v6's record (below).
  `feat/video-phase-2-agent-run` is kept (no word to delete it). Stop for review with a pull
  request; merge only on Daniel's word.
- **Read first:** CLAUDE.md's "Current phase"; this hand-off and Phase 3's shape above; the
  research note [2026-11-18-video-input-options.md](research/2026-11-18-video-input-options.md)
  (route A, and its update of 2026-11-25: ffmpeg 9.0.2 on the PATH, the footage's blur);
  decisions 0022 (photo views and uses), 0029 and 0041 (cut-outs), 0039 (the scorecard);
  Phase 2's "The second agent run" (the scorecard of v5 and its ten tool gaps).

#### What Phase 2 left
- **`haas/tm1@v5`** (the agent's, run `2026-11-25_run-001`): levels 1-3 met in Daniel's check;
  **approved by Daniel in the dashboard** (2026-11-26), so a request reuses v5, not v3. Its one
  measured fault is the hold (the arm's 10000 and 200): the head rests 0.64 mm low, O40001's tip
  runs 0.645 mm off its path.
- **`haas/tm1@v6`** (run `2026-11-26_run-001`): v5 with decision 0034's hold (100000, 632.5) and
  nothing else, built by the Phase 2 chat on Daniel's "We can build v6 with decision 0034's hold
  if you think that's best" (2026-11-26), from
  `data/machines/haas-tm1/part_cutting/2026-11-26_spec/compose_v6.py`. It is **stored, as needs
  review**. Its state:
  - **Checks:** dry run clean. Both validators are clean on its five files.
  - **The same as v5:** the quotes (61 found, 1 on another page, 0 missing), the scorer's figures,
    and O40001's `program.nc` and `program.json`. `trajectory.json` differs only in the hold.
  - **At rest, headless** (Isaac Sim 6.2.0): the head holds at -0.0135 mm, where v5 sags
    -0.6445 mm in the same trial.
  - **Daniel's Isaac Sim check (2026-11-30, recorded in its `RUN.md`):** "all stayed still and
    the z_axis move looked smooth"; O40001 "All looked normal and good."
    - At rest the head holds at -0.0135 mm, and at Z's top it sits 0.0137 mm low.
    - `control compare` on `program_2026-11-30_143542.csv`: the tip within **0.014 mm** of the
      path while cutting (v5 0.645, v3 0.017), every block on time within 0.01 s.
    - It trails the plan by up to 1.842 mm as Z rises at the rapid (v3 1.84).
  - **Reuse:** a request reuses the newest approved version, so v5 until Daniel approves v6.
- **The hold check** (Phase 2's tool gap 1: nothing estimates a `hold_drive`'s sag in
  `preview_twin` or `dry_run_twin`): Daniel, 2026-11-26: "Let's do you recommendation on the hold
  check once we come across it in the road map." Not this phase's job unless a build here needs
  it; the plan's tool-gap work is where it goes. **Every build in this phase sets decision 0034's
  hold** in its spec.
- **Why the runner sometimes does not start** (Phase 2, tool gap 10). It failed on the first try
  at v5's program (2026-11-26) and again at v6's (2026-11-30). The cause is confirmed in Isaac
  Sim's source:
  - Opening a file resets SimulationManager (`_on_stage_opened` calls
    `_reset(reset_callbacks=True)`). That clears every callback and starts the callback ids again.
  - `isaac_runner.py`, `usd/isaac_recorder.py` and `isaac_controls.py` keep their old id in
    `builtins`. When re-run, each "stops the earlier" one by deregistering that id. After a new
    file is opened, the id can belong to the other script.
  - On 2026-11-30 the recorder, re-run after `twin.usdc`, deregistered id 2, which was the
    runner's. The runner's own re-run then logged "Unable to deregister callback with uid '2'".
  - A fresh session (v5's repeat) or running both scripts again (v6's) worked.
  - `API = "omni.physx"` is not the fix: it starts the runner's clock one step from the
    recorder's (0.142 mm against the plan at the feed).
  - **The fix** is to keep the stage's id with the handle and skip deregistering when the stage
    has changed. Built on 2026-12-08 ("Before the third run", below); program folders written
    before then keep the old scripts, so for those, after opening another file, run the runner
    and the recorder twice before Play, or restart Isaac Sim.

#### What Phase 3 should know before designing
- **The photo match needs one key** (Phase 2's tool gap 8). `score.photo_scores` fits a twin to
  its own run's `generator/prepared` cut-outs. A twin built from video frames has frames there, not
  the photos of 2026-11-05, so the plan's measure ("the photo match on the same photos of
  2026-11-05") needs the twin fitted to another run's prepared photos. Phase 2 did that with a
  scratch script calling `part_views.fit_fed_photos(scene, <other run>/generator/prepared,
  spec.yaw_deg)`; on v3's drawn cut-outs v3 scores 0.751, 0.797, 0.842, v5 0.750, 0.769, 0.830.
  An option on the scorer (a prepared folder to fit to) would make it a measure [INFERENCE].
- **The footage** (`data/machines/haas-tm1/inputs/videos/`, with their rows in `SOURCES.md`): two full
  circles, portrait 4K at about 60 fps: `20261119_133809.mp4` (27.7 s, chest height) and
  `20261119_133841.mp4` (30.1 s, higher, over the guards onto the table). 2-11% of sampled frames
  fall under half the clip's median sharpness (the research note's update). The stool of
  2026-11-05 is gone; the CAUTION panel still stands at the pendant's side.
- **The generator** takes up to four views (decision 0022) and fits each to 800 pixels
  (`part_views.fit_photo`), so a 4K frame costs no more than a photo there.
- **ffmpeg** is called as a program found on the PATH, as the generator is (question 5): no
  package added. It is not on the teammates' machines; tests skip without it or use a tiny clip.
- **Version numbers:** v6 is stored, so the TM-1 from video will be `haas/tm1@v7`. Build it by
  the chat's script route, dry-run first, as the plan says. Its scorecard sits beside v3, v5 and
  v6: v6 is the like-for-like photo-built reference, with the same hold.
- **The next free decision number is 0042.**
- **Beside the phase:** the lab's iRC program may come the week of 2026-11-30 (its own small pull
  request, "Beside the phases"); the advisors' page of the plan is due that week, for the meeting
  of 2026-12-03 [INFERENCE: the next Thursday] (Daniel, 2026-11-25).
- **The quick suite:** 926 passed at `main` after Phase 1; Phase 2 changed no code.

### Video frames as photos (2026-11-30)
The record: [decision 0042](decisions/0042-a-video-as-a-source-of-photos.md) (its "As built" and
the update on reviewing frames), [worklog 2026-11-30](worklog/2026-11-30.md), the research note's
update of 2026-11-30, and the runs' `RUN.md` files (Daniel's checks).
- **Built:** `moonwalkers.video` (ffmpeg found through `MOONWALKERS_FFMPEG` or the PATH; the
  sharpness scan, the contact sheet with its own bitmap font); `workspace/video.py`; the MCP
  tools `preview_video_frames` and `add_video_frame` (30 tools); `add_input` and the dashboard's
  upload take an MP4 or MOV; Pipeline B cites the video and each frame's time; the job page shows
  each frame's video and time; the scorer's `--photos <run>` (Phase 2's tool gap 8, closed).
- **The TM-1 from video:** four corner frames of the two circles of 2026-11-19, three fed and one
  evidence; no frame chosen had to be passed over for blur (the plan's measure: 0 per view). A
  first try (`2026-11-30_run-001`, the front left at 14.0 s) gave a mesh bent
  in plan and was not built.
  - **`haas/tm1@v7`** (run `2026-11-30_run-002`, `part_cutting/2026-11-30_spec/compose_v7.py`):
    SAM cut-outs with edits set by script; yaw 0 and scale by the cited 64 in depth (departures
    from 6(a), in decision 0042). Daniel's check: levels 1-3 met on the numbers (rest -0.0135 mm,
    O40001's tip within 0.014 mm of the path); flaws: both sides open, the table's guard floating
    in two pieces, no pendant.
  - **`haas/tm1@v8`** (run `2026-11-30_run-003`, `compose_v8.py`): Daniel's touched-up cut-outs;
    the whole generated table cut away; labelled stand-ins for the side guards and the pendant
    (Daniel's choice). **Daniel's check (2026-11-30):** "nothing moves nothing looks to be
    floating"; the slide check "normal and nothing looked to be clipping"; O40001 "looked good"
    in a fresh session (the tip within 0.014 mm of the path, every block within 0.01 s). Lost:
    "the shield around the carousel got deleted": v8's carousel cut took the generated drum,
    which v6's and v7's meshes kept. Both versions need review in the dashboard.
- **The scorecard** (silhouette IoU; sizes against the cited ones):

  | | v8 | v7 | v6 | v3 |
  |---|---|---|---|---|
  | v3's three photos of 2026-11-05 | 0.745, 0.804, 0.793 | 0.713, 0.800, 0.724 | 0.750, 0.769, 0.832 | 0.751, 0.797, 0.842 |
  | the back photos 133737, 133756 | 0.454, 0.633 | 0.458, 0.610 | 0.478, 0.631 | 0.490, 0.662 |
  | width against the cited | +2.8% | -9.4% | | |

  On v3's own photos, v8 (from video frames) is within 0.007 of v3 on two and 0.049 under it on
  the third; all four versions are under 0.67 on the back photos, which none was fed.

**For the next phase** (Daniel chooses Phase 4 at this review):
- **The carousel's shield:** a fixed stand-in drum, or a narrower carousel cut that leaves the
  generated drum on the frame (v9, when the TM-1 is next built).
- **Picking frames automatically** [INFERENCE, not built]: rank the sheet's frames by how much of
  the frame the cut-out fills and whether it touches the edges, then sharpness, then spacing
  round the machine. Until then the agent picks and the person reviews (Daniel, 2026-11-30;
  decision 0042's update; the procedure, step 2, item 3).
- **Filming advice for the next visit** [INFERENCE, from these clips]: landscape, or far enough
  back that the whole machine is in the frame; a second's pause at each corner.
- **Still open:** the runner's stale callback id (restart Isaac Sim before a program check);
  the hold check (Phase 2's gap 1); the photo overlays' cameras are orthographic (Phase 2's
  gap 4: they could not place the pendant from the close frames).

## Phase 4 (if time allows) - A second machine from video, or SAM 2 across frames
For Daniel to choose at Phase 3's review, from what it shows:
- **(a) The 01 arm from its circles:** a twin `igus/rebel6dof01`, scored against igus's own model
  of its version (the scorecard's shape row). It is the only machine where a video-built mesh can
  be scored against a maker's mesh. Its joints come from the 02's cited facts (the same
  documentation).
- **(b) SAM 2 tracking** (route B): one click on one frame, a mask on every frame. It is an install
  (the `sam2` code and a checkpoint, Apache-2.0); its size and versions are read before asking.
- **(c) The VF-3's next version** from the plate (TR160 as read, the Classic control), with the
  new photos for its back.
- **Daniel chose (b)** at Phase 3's review (2026-11-30): "let's start with b, see if we can do
  the tracking across frames".
- [x] Decision 0043 proposed before any code, accepted; SAM 2's weights installed on Daniel's word
- [x] The job, the command, the MCP tool; tests; docs (tool guide, procedure, generators setup)
- [x] Measured against Daniel's v8 cut-outs ("SAM 2 tracking across a video", below)
- [x] Pull request ([#43](https://github.com/DanSweet734/MoonWalkers---Multimodal-Digital-Twin-Generator/pull/43)); stop for Daniel's review

### Hand-off (2026-11-30, from the Phase 3 chat)
- **Start** on branch `feat/video-phase-4-sam2-tracking`, cut from `main` at `9e3edb3` (PR #42
  merged on Daniel's word, 2026-11-30). Its first commit is this hand-off. `feat/video-phase-3-video-frames`
  is kept (no word to delete it). Stop for review with a pull request; merge only on Daniel's
  word. The next free decision number is **0043**.
- **Read first:** CLAUDE.md's "Current phase"; this hand-off; Phase 3's record above ("Video
  frames as photos"); [decision 0042](decisions/0042-a-video-as-a-source-of-photos.md) (how a
  frame becomes a photo; the update on reviewing picks); decisions 0029 and 0041 (cut-outs: the
  methods `sam`, `crop`, `mask`, `auto` and the edits); the research note
  [2026-11-18-video-input-options.md](research/2026-11-18-video-input-options.md), route B and
  its updates; `docs/setup/generators.md` (where SAM 1 runs now).

#### Daniel's answers at Phase 3's review (2026-11-30)
- **PR #42 merged.**
- **Reviews in the dashboard** (`data/kb/reviews/haas/tm1/`): `haas/tm1@v7` **approved** ("First
  success of video input."); `haas/tm1@v8` **rejected** ("Not bad but missing the carousel
  shielding"). A request for the TM-1 now reuses **v7**, the newest approved (v5 before it).
- **The carousel's shield waits for the next TM-1 build** (Daniel): not this phase's job. When the
  TM-1 is next built, keep the generated drum (a narrower `carousel_tools` cut) or add a fixed
  stand-in drum; v8's `RUN.md` says why its cut took the drum.

#### What exists for route B
- **SAM in the platform is SAM 1:** the quantised `sam_vit_b_01ec64` through rembg 2.0.68, run in
  the generator's environment (`C:\mw-gen`, `MOONWALKERS_GEN_ROOT`) by `... pipelines.b cutouts`
  and `preview_cutouts`, one photo at a time (decision 0029). Nothing tracks across frames.
- **SAM 2 is not installed.** It is an install (code and a checkpoint; Apache-2.0 by the research
  note's sources): read its current versions, sizes, Python and torch needs, and Windows support
  from its own pages first, then ask Daniel (rule 3). Decide where it runs [INFERENCE: the
  generator's environment already has torch; the backend has none, and a cut-out is already a
  subprocess there].
- **The frames:** `moonwalkers.video` decodes any frame by its pts (`ffmpeg.py`), and a run's scan
  of every frame is in `<run>/frames/` once `preview_video_frames` has run. The TM-1's two
  circles are in `data/machines/haas-tm1/inputs/videos/` (`20261119_133809.mp4`, 27.7 s, 1661
  frames; `20261119_133841.mp4`, 30.1 s), portrait 4K about 60 fps.
- **A reference to measure against:** Daniel's touched-up cut-outs of v8's three fed frames
  (13.053 s, 6.788 s and 26.049 s of `133809`) are the `cutout` entries in
  `data/machines/haas-tm1/runs/2026-11-30_run-003/request.json` (SAM boxes and points plus his
  edits). `... pipelines.b cutouts <run> --compare <masks>` prints IoU against masks (decision
  0041). A tracked mask on those three frames, from one click on one frame, scored against his,
  is a direct measure of route B [INFERENCE].
- **How a tracked mask could enter a run** [INFERENCE, for decision 0043]: as a `mask` cut-out
  (a PNG in the data folder, white on the machine), which every tool already reads; or a new
  method that names the video, the clicked frame and the click.

#### Pitfalls from the Phase 3 chat
- **Close frames:** many frames of the circles do not hold the whole machine (Daniel); the portrait
  frames cut the table's ends, and the pendant leaves the front-left frame. Tracking will not
  bring back what is outside the frame.
- **The overlay cameras are orthographic** (`photo_marks.Camera`): they could not place the pendant
  from the close frames (Phase 2's gap 4).
- **`trimesh.split` fails here** ("no graph engines available"); `mesh_segments.pieces` works. A
  spec's cut list is `spec["cuts"]`.
- **`loose_pieces` unset kept v7's floating guard pieces;** set it, or cut them, on a rebuild.
- **Isaac Sim:** restart before a program check (the runner's stale callback id, not fixed).
- **ffmpeg's `drawtext` crashes** without a font file; the contact sheet draws its own digits.

#### Beside this phase
- **The advisors' page of the plan** is due this week, for the meeting of 2026-12-03 [INFERENCE:
  the next Thursday] (Daniel, 2026-11-25).
- **The lab's iRC program** may come this week (its own small pull request).
- **Automatic frame picking** (Phase 3's "For the next phase") is not chosen yet; the agent picks
  and the person reviews until then.

### SAM 2 tracking across a video (2026-11-30)
The record: [decision 0043](decisions/0043-tracking-the-machine-across-a-videos-frames.md)
(accepted by Daniel before any code: "Take all recommendations"; its "As built" and "Measured"),
the research note's second update of 2026-11-30, [worklog 2026-11-30](worklog/2026-11-30.md),
`docs/setup/generators.md` ("SAM 2 for tracking across a video").
- **Installed, on Daniel's word ("Large, 898 MB"):** SAM 2.1 large's weights only. The
  generator's environment already had transformers 4.57.1 with SAM 2's video model; no package
  added.
- **Built:** the track job in the generator's environment (ffmpeg's frames streamed forward,
  then backward, with only what the model reads again kept on the GPU), `... pipelines.b track`,
  and the MCP tool `track_video_frames` (31 tools), whose `use_for_photos` gives photos their
  tracked mask as a `mask` cut-out. A whole 27.7 s 4K circle tracks in about 90 s with at most
  0.81 GB of GPU memory.
- **The measure** (IoU against Daniel's touched-up cut-outs of v8's three frames, 6.788 s,
  13.053 s and 26.049 s of `133809`):

  | Prompt | The other two frames | The prompted frame |
  |---|---|---|
  | Daniel's mask on one frame (3 tracks) | 0.877-0.953, mean 0.926 | 0.997-0.998 |
  | v8's SAM box and points on one frame (3 tracks) | 0.281-0.949, mean 0.740 | 0.529-0.861 |
  | the same box on the back left only | 0.881, 0.919 | 0.861 |
  | SAM 1 with v8's boxes, no edits (the baseline, per frame) | | 0.532, 0.541, 0.825 |

  One finished cut-out serves the clip's other views about as well as a second careful drawing
  would [INFERENCE: Daniel's drawing against v3's masks, 0.873-0.933, decision 0041]. A box on
  the view clearest of the room carries further than a box on each view. The tracked mask kept
  the CAUTION panel where the clip looks past it (0.5-4.5 s), which no prompted frame showed.
- **No twin built** (the hand-off: the carousel's shield waits for the next TM-1 build). That
  build can take its frames' cut-outs from one drawn frame and a track.

PR #43 was merged on Daniel's word (2026-11-30).

### Frame picking from a track, and the next TM-1 build's research (2026-11-30)
Daniel's answers after PR #43: "Let's build it" for 0043's 6(c), and, for the next TM-1 build,
"Let's do some research on this, what do you think the best approach would be? Once we come to
a decision on this I'll give you the green light to get to work."
- **Frame picking, built** (branch `feat/video-phase-4c-frame-picking`; decision 0043, "Frame
  picking"): a track also records each frame's border share; `pick_video_frames` (32 tools) and
  `... pipelines.b pick-frames` cut the tracked span into windows of time and propose from each
  the sharp frame where the least of the machine runs off the frame. The first rule, "the whole
  machine in frame", found no frame on the TM-1's portrait clip. On the three tracks from
  Daniel's masks, four picks gave the right side (1.5-2.5 s), the front-left corner (13.053 s,
  his own frame, in two tracks) or the front right (6.938 s), the left guard close up (17-18.6 s)
  and the back (27.0-27.4 s). A coarse measure: the person still names and reviews the views.
- **The carousel's shield, researched (no build until Daniel's word):**
  - In the photos (`20261105_134300`, `134346`), the umbrella carousel wears a white drum about
    half a metre across, with a box and the black motor above it; the tool holders hang below
    its rim, above a dark band with the pocket numbers 9 8 7 6. The drum reads as a fixed cover
    and the numbered band and holders as the part that turns [INFERENCE; the filed manual is
    checked at the build].
  - In v8's own generated mesh the drum is there and whole: a radial profile about the
    carousel's axis (centre (0.245, -0.18)) finds a wall at radius 0.14-0.18 units (0.39-0.50 m
    across at v8's 1.3753 m a unit) covering 29-36 of 36 ten-degree sectors from z 0.02 to 0.18
    units (0.22 m tall), with short generated holders below. v8's cut (radius 0.188, z -0.01 to
    0.20) took all of it, which is why the stand-in carousel shows bare. v7's cut (radius
    0.208) ended at its own drum's wall (most of it at radius 0.20-0.22), so v7 kept the drum. Renders and the profile script:
    `data/scratch/2026-11-30_v7-mesh/` (`drum_v8.png`, `radial.py`, `drum.py`).
  - **Recommended:** v9 is v8 with only the shield fixed, as v6 was v5 with only the hold:
    v8's generated mesh copied, Daniel's touched-up cut-outs, decision 0034's hold. The
    generated drum is kept on the frame (cut first, so the head's box does not take its edge);
    only what hangs below it is cut, and the 10-pocket stand-in hangs under the drum where the
    photos show the holders. If the preview shows the kept drum holed or ragged: a labelled
    stand-in drum at the measured 0.49 m by 0.22 m instead.
  - **Tracked cut-outs as their own trial, not in v9:** one cut-out carried by SAM 2 to the other
    frames, a mesh generated from them with the same seed in scratch, scored on v3's photos
    against v8's 0.745, 0.804 and 0.793. Two changes in one version would leave neither judged
    (v5 and v6's lesson). If it holds, the next build from fresh frames uses tracking.

PR #44 was merged on Daniel's word (2026-11-30), with his answers: "1. let's go your
recommendation again, that sounds best of the options presented. 2. Let's run it after v9".

### `haas/tm1@v9`: v8 with the carousel's shield (2026-11-30)
Run `2026-11-30_run-004`, set up by
`data/machines/haas-tm1/part_cutting/2026-11-30_spec/compose_v9.py` (branch
`feat/tm1-v9-carousel-shield`):
- **The drum, slice by slice** (`data/scratch/2026-11-30_v7-mesh/drum_slices.py`, 0.01-unit
  slices about (0.245, -0.18)): the wall at radius 0.14-0.18 from z 0.05 to a lip at 0.18-0.19;
  a closed floor at z 0.09-0.10; under it a lumpy disc (z 0.03-0.05) and sparse holders to
  z -0.05.
- **The one change:** a first cut names the frame (the drum: radius 0.188, v8's cut's radius,
  z 0.05-0.20), so the head's boxes after it cannot take its edge; the removed
  `carousel_tools` keeps z -0.01 to 0.05 only; the stand-in and `carousel_index` hang from the
  drum's rim at z 0.05 (v8: 0.20). The manuals' umbrella tool changer pages describe loading and
  recovery, not the cover, so the drum as a fixed cover stays [INFERENCE] from the photos.
- **The preview's faults, fixed:** three non-manifold points on the drum's lower edge (removed
  with the disc by 0.02-unit boxes cut before the drum, as v8 fixed its one) and eleven holes
  along that edge (patched flat). Then 19 holes listed (v8: 23), no non-manifold points.
- **Checks:** the dry run (`data/scratch/2026-11-30_dry-run-003/`) and the real build, both
  validators clean on all five files. The carousel render
  (`data/scratch/2026-11-30_v7-mesh/carousel_2026-11-30_run-004.png`) shows the drum with the
  stand-in's holders under its rim, as photo `20261105_134300` shows them.
- **Daniel's Isaac Sim check (2026-11-30): levels 1, 2 and 3 met.** His words: `twin.usdc`
  "looked good overall, on play nothing moved as hoped, no floating pieces"; `checks/slide.usdc`
  "the animation played normally and no abnormalities were seen"; the program "also looked
  good". The recordings: at rest the head holds at -0.0135 mm and nothing else moves; each axis
  reaches its end within 0.003 mm at 84.67 mm/s (as v8); O40001's tool tip stays within 0.014 mm
  of the path while cutting (0.017 mm at most over the program), every block within 0.01 s of
  plan. Details: the run's `RUN.md`.
- **Approved by Daniel in the dashboard (2026-11-30):** "Best one yet for video and image
  inputs". Requests reuse v9. PR #45 merged on his word the same day.

### The tracked cut-outs' trial (2026-11-30, after v9)
Can one finished cut-out, carried by SAM 2 to the clip's other frames, stand in for touching up
every frame? In `data/scratch/2026-11-30_tracked-trial/` (`setup_trial.py`, `score_trial.py`;
nothing stored): three scratch runs with v8's request, each keeping one of Daniel's touched-up
cut-outs and giving the other two frames the masks SAM 2 carried from it (the measure's tracks,
`2026-11-30_sam2-measure/border_<id>/`). Each generated with v8's settings and seed (83-85 s).
Each whole generated mesh, oriented as v8's spec orients its mesh and unscaled, with no cut list
or stand-ins, was fitted by silhouette (`part_views.fit_fed_photos`, the scorer's own) to v3's
fed photos and to v8's frames. v8's own mesh was scored the same way, so the comparison is mesh
against mesh (v8's scorecard, 0.745, 0.804 and 0.793, was of the whole twin with its stand-ins):

| Mesh | v3's photos: front, left, right | Mean | v8's frames, mean |
|---|---|---|---|
| v8 (Daniel's three touched-up cut-outs) | 0.728, 0.778, 0.757 | 0.754 | 0.788 |
| tracked from his 13.053 s cut-out | 0.742, 0.756, 0.791 | 0.763 | 0.777 |
| tracked from his 6.788 s cut-out | 0.737, 0.799, 0.788 | 0.775 | 0.792 |
| tracked from his 26.049 s cut-out | 0.765, 0.810, 0.751 | 0.775 | 0.781 |

- **Read:** each tracked trial matches v3's photos at least as well as v8's mesh on average
  (+0.009 to +0.021), from one touched-up cut-out instead of three; per photo the change is
  mixed (two of nine lower, by 0.006 and 0.022). On v8's own frames they are within 0.011.
- **Limits:** one generation per trial; the spread between generations from near-equal masks is
  not measured, so differences of 0.01-0.02 may be noise [INFERENCE]. The generator answers the
  masks strongly: the trial meshes look visibly different from v8's (`inspect_raw/views.png`),
  and silhouette IoU does not see broken or holed surfaces, the fault v4 was rejected for.
- **So** [INFERENCE]: tracking one finished cut-out loses nothing measurable here and saves
  touching up the others. A twin built from a trial mesh would need its own cut list (its
  shapes differ from v8's); none was built.

**Daniel's answer on the trial (2026-11-30):** "yes I think the next TM-1 build should be from
fresh frames used tracked cut-outs."

**For the next phase:**
- **The next TM-1 build from fresh frames:** its cut-outs tracked from one finished cut-out
  (Daniel, 2026-11-30); `pick_video_frames` may propose the frames. Planned below, "The agent's
  build from the higher circle".
- **Still open:** the runner's stale callback id; the hold check; the orthographic overlay
  cameras (Phase 3's list).

### The agent's build from the higher circle (`haas/tm1@v10`, planned 2026-11-30)
PR #45 was merged on Daniel's word (2026-11-30), after he approved v9 in the dashboard. Then
his choices for the next TM-1 build, "Yes we'll do #1 first", before the advisors' page:
- **Who builds:** a fresh Claude Code session, through the MCP tools, recorded by Daniel, as
  Phase 2's v5. No agent has yet built a twin from video, or used `pick_video_frames` and
  `track_video_frames` in a build.
- **From which footage:** the higher circle, `20261119_133841.mp4` (30.1 s, portrait 4K, head
  height, seeing over the guards onto the table; `inputs/SOURCES.md`). No build has generated
  from it; v8 kept one of its frames (27.760 s) as evidence only.
- **The cut-outs:** one frame's made right (the agent's edits, or Daniel's drawing when it
  asks), then tracked to the other frames (Daniel, 2026-11-30, after the trial above).

Branch `feat/tm1-v10-agent-video-build`, cut from `main` at `9d2873d`; its first commit is this
plan. `feat/tm1-v9-carousel-shield` is kept (no word to delete it).

#### What is different from v5's run, and what stays
- **The same:** a dashboard job with "Build a new version" ticked; the Haas documents; the
  held-back files (now also v7-v9's runs and the trial); level 3 by Haas's O40001; Daniel's
  answers to the likely questions; the Isaac Sim checks (check guide sections 11 and 12).
- **Different:**
  - the job holds the video alone; the agent picks the frames (it may let a track propose
    them) and asks Daniel to review the picks (procedure, step 2, item 3);
  - one cut-out made right, then tracked (step 2, item 5, "Frames of one video");
  - the procedure now states decision 0034's hold for a mill's sliding axes (step 5b, item 3),
    the fault that cost v5 its precision (gap 1 of the second run). This plan's first commit
    adds it;
  - the MCP server starts afresh with 32 tools.
- **The new version** will be `haas/tm1@v10`. `request_twin` after its submission should still
  answer v9 (approved; v10 not reviewed).

#### Limits of the test [INFERENCE]
- **CLAUDE.md**, which every session loads, describes v7-v9 at length: the frames, the carousel's
  drum and its cut, the stand-ins for the side guards and pendant, the hold. Named in the report
  as a limit, as for v4's and v5's runs.
- **The procedure** names the TM-1's picks on the lower circle and the tracked IoUs: the tools'
  documentation, which the agent may read.
- **No reference masks** exist for the higher circle's frames, so the tracked cut-outs are judged
  by eye and by the mesh's match to v3's photos, not by IoU against a drawing.

#### Daniel's run-sheet for the agent's build
Two Claude Code sessions: **the agent** (a fresh one that builds, recorded) and **the checking
chat** (the one that wrote this plan, or a new one started from this section). Keep them apart.

1. **Before recording.** On `feat/tm1-v10-agent-video-build`, pulled. In `dashboard/`:
   `npm run build`. In `backend/`, PowerShell: `$env:MOONWALKERS_GEN_ROOT = "C:\mw-gen"`, then
   `uv run python -m moonwalkers.api`; open http://127.0.0.1:8000/.
2. **The job, in the dashboard** (the upload form of `docs/setup/dashboard.md`, section 3,
   step 6, with the video in place of photos): manufacturer `Haas Automation`, model `TM-1`,
   **"Build a new version" ticked**. Pick the one video
   `data/machines/haas-tm1/inputs/videos/20261119_133841.mp4` (the upload finds the file already
   there by its SHA-256 and keeps one copy). Origin: "Filmed by Daniel Sweet in Dr. Li's lab,
   CSUN, 2026-11-19; a second full circle round the TM-1 at head height; the team's own video;
   internal research only; may show serial numbers, keep out of commits." Start the job. **Draw
   nothing yet.** The checking chat reads the job's `request.json` before the agent starts.
3. **Record** (the Snipping Tool or the Game Bar, Win+Alt+R; in parts is fine), and note the
   start and end times.
4. **The agent.** A new Claude Code session at the repository's root; paste the prompt below.
   Allow its tool calls as they come.
5. **Its questions.** The answers are Daniel's; each goes in the report as human help. Likely
   ones, with suggested answers:
   - *Its frame picks* (it names the sheet, each view's time and tile): check that each is the
     view it names and holds as much of the machine as the clip allows; "Confirmed", or other
     times.
   - *It asks you to draw a cut-out:* draw it in the dashboard ("Edit the cut-out"), save and
     preview, time it, then tell it "Drawn and saved; preview again". Or "Skip it".
   - *Which length scales the twin:* "Your call: cite it, and log the disagreement" (v5's agent
     asked; Daniel answered "Table length").
   - *The carousel's pockets:* "10 pockets" (as v5).
   - *An axis's direction or home that no source gives:* "A labelled stand-in, logged."
   - *A spec warning it cannot clear:* "Your call: fix it, or say why in an issue."
6. **After its submission.** It reports the reuse check, its comparison and a worklog summary,
   and commits nothing. Stop the recording.
7. **Isaac Sim, on the agent's run** (the checking chat gives the files): level 1 by eye on
   `twin.usdc` (stands flat? shards? holes? the carousel's shield?); level 2 as in section 11;
   level 3 as in section 12. Restart Isaac Sim before the program check.
8. **Review in the dashboard:** Daniel's alone, once the checks are in.

#### The agent's starter prompt
```text
Use the MoonWalkers MCP tools to build a new version of the Haas TM-1 twin, with a program it
runs, for the open dashboard job (list_jobs finds it). The job holds one walkthrough video and
no photos. Follow docs/agent-procedure.md, including step 2's video items (preview_video_frames,
or track_video_frames and pick_video_frames to propose frames; ask me to review your picks;
add_video_frame), its cut-outs (preview_cutouts, set_photo with edits, asking me to draw in the
dashboard, and tracking one finished cut-out to the other frames with track_video_frames),
section 5b (a machine of several parts), the spec warnings (5b, items 8-10) and step 3's
programs.

What you may read, and what not until you have submitted:
- Read the Haas documents in data/machines/haas-tm1/inputs/documents/ yourself (listed in
  data/machines/haas-tm1/inputs/SOURCES.md): the Toolroom Series sheet, the Toolroom addenda of
  2002 and 2009, the TM-1 layout drawing, the mill operator's manuals of 2009 and 2023, and the
  two saved web pages. Cite every fact with its PDF page and a short quote. Where sources
  disagree, name both, pick one and say why. The machine's photos in
  data/machines/haas-tm1/inputs/photos/ may be added as evidence (add_input, use "evidence")
  where a part needs one; the generator takes frames of the job's video only.
- You may read docs/agent-procedure.md, docs/tool-guide.md, the decision records in
  docs/decisions/, and backend/src/moonwalkers/control/programs/haas-o40001-basic-program.json as
  the format of a mill program. State its machine and setup for your own joints and frame, and
  cite the manual's pages for the program yourself.
- Do not open, until you have submitted: backend/src/moonwalkers/pipelines/b/haas_tm1.reference.json,
  anything under data/machines/haas-tm1/part_cutting/ or data/machines/haas-tm1/runs/ other than
  your own run, data/machines/haas-tm1/programs/, anything under data/scratch/ but your own dry
  runs, the research notes on the TM-1 and on mill programs in docs/research/, the worklogs,
  docs/lab-machines-plan.md, docs/lab-machines-report.md or docs/video-plan.md. Measure the mesh
  yourself with the tools.

While building:
- Open every sheet and view the tools return: the frame sheets, the track's sheet, the cut-out
  sheet, the mesh views, each part_<id> view and the photo overlays.
- Get one frame's cut-out right first (SAM's box and points, and edits; after two or three
  tries, ask me to draw it in the dashboard or to skip it), then track it to the other frames
  and check each tracked cut-out on the sheet.
- Act on every spec warning in preview_twin and dry_run_twin: fix it, or say why in an issue.
- For level 3, record Haas's basic program O40001 (2023 Mill Operator's Manual, p. 102) as a
  program_interpreter behaviour with add_control, so the build writes its program folder.
- Ask me when a judgement changes the twin and the sources do not settle it. Install nothing.
  Never review the twin. Write no serial number from the nameplate photo anywhere in docs/.

Before submit_twin: dry_run_twin until it is clean (a submitted version is kept for good).
Then submit_twin, and run both validators on the stored twin.usdc, every file in checks/ and
the program folder's program.usdc: uv run python -m moonwalkers.usd.validate <file> and
uv run omni_asset_validate <file>, from backend/.

Afterwards:
- Call request_twin for the TM-1 and report its message (a newer approved version may be
  reused; say which and why).
- Compare your facts with backend/src/moonwalkers/pipelines/b/haas_tm1.reference.json, and your
  spec with data/machines/haas-tm1/runs/2026-11-30_run-004/geometry_spec.json (v9, approved, from
  the lower circle's frames) and data/machines/haas-tm1/runs/2026-11-11_run-003/geometry_spec.json
  (v3, approved, from photos). Report every difference, and which you think is right and why.
- Write a summary of the session in docs/worklog/<today's date>.md: the tools you called, in
  order; your choices and why; the frames you picked and my review of them; the questions you
  asked me and my answers; the cut-outs I drew; the spec warnings and what you did with each;
  the results; anything that went wrong; the tool gaps you found. Do not commit.
```

#### Then the checking chat
- **Before the agent starts:** read the job's `request.json` (the video's source, the machine,
  `new_version` true).
- **While the agent builds:** walk Daniel through the run-sheet; it does not build, and does not
  answer the agent's questions for him.
- **After the submission, check the agent's run** (from `backend/`), as Phase 2 did:
  - the transcript: no held-back path in any tool call before `submit_twin`; the MCP calls by
    tool; the frames picked and Daniel's review; the cut-outs drawn and tracked;
  - the quotes (`... pipelines.b.quotes <run>/reference_facts.json <run>/geometry_spec.json
    --data ../data`);
  - both validators on `twin.usdc`, every check file and `program.usdc`;
  - the hold set (decision 0034's or not), and the spec warnings on the stored run;
  - no serial number in the agent's worklog entry.
- **The scorecard** (decision 0039): `... pipelines.b.score <run> --photos
  ../data/machines/haas-tm1/runs/2026-11-11_run-003 [--recording <csv> ...]`, v10 beside v3, v5,
  v8 and v9 on v3's photos (one key); v4's faults (pedestal, shards, holes) and the carousel's
  shield present or not; the session's time and calls, and Daniel's review and drawing time.
- **Level 3:** `... control compare <recording.csv> <folder>/trajectory.json`.
- **Then:** this section's record, the tool guide's "How the tools did", the worklog, the README
  and CLAUDE.md; a pull request; stop.

- [x] Daniel's choices: a fresh agent session; the higher circle; tracked cut-outs
- [x] The run-sheet and starter prompt (this section); Daniel started the session (2026-12-02,
      job `haas-tm1/runs/2026-12-02_run-001`, checked before the agent started)
- [x] **Check (Daniel, 2026-12-02):** levels 1 to 3 in Isaac Sim for the joints and program;
      **rejected in the dashboard** for its mesh
- [x] The scorecard against v3, v5, v8 and v9; the tool gaps (below); pull request; stop

### The agent's build from the higher circle (2026-12-02)
The record: the agent's own entry in [worklog 2026-12-02](worklog/2026-12-02.md) ("haas/tm1@v10:
the agent's build from the higher circle"), the checking chat's entry there, and the run's
`RUN.md`.
- **The session** (transcript `015f102b`): a fresh Claude Code session, about 55 min by
  Daniel's clock (07:37 to 08:32 Pacific); 101 MCP calls to 25 of the 32 tools, `submit_twin`
  at 45.5 min. No held-back path before `submit_twin`.
- **The frames:** picked by eye (`preview_video_frames`, 3 sheets) at 0.00 s (back-left),
  9.05 s (front-left) and 17.38 s (front-right), with 26.53 s (back-right) as evidence. Its
  first track, from a SAM box, lost the machine about 20 s in, so `pick_video_frames` was not
  used. The higher circle was filmed close: the 0.00 s frame sees the back cabinet side on, the
  17.38 s one the pendant face on.
- **The cut-outs:** the front-left frame right on the agent's third SAM try (7 edits); tracked
  from it round the whole clip, the other two with one edit each. Daniel drew none, and was not
  shown them.
- **Its three questions** (Daniel took the recommended answer each time):
  1. the frame picks: "3 corners, no back-right". The question named an image in the agent's
     scratchpad; Daniel answered without seeing the frames;
  2. the scale: "Height 109 in" (width then -7%, depth +4.5%);
  3. the left guard: "Stand-in guard" (the generated one stood inside the table's reach).
- **What it built:** `haas/tm1@v10`: the frame and the head cut from the mesh, stand-ins for
  the spindle nose, table, saddle, carousel (under the kept housing) and the left guard;
  decision 0034's hold; O40001's program folder. Both validators clean on all five files;
  `dry_run_twin` clean on its first call, with one spec warning (the base's foot) explained in
  an issue.

**Daniel's Isaac Sim check (2026-12-02; the run's `RUN.md`):** `twin.usdc` "didn't move";
`checks/slide.usdc`'s "animations looked smooth despite clipping with the weak mesh"; the
program "looked like it performed well all things considered". The recordings: at rest the head
holds at -0.0135 to -0.016 mm; each axis reaches its upper end within 0.003 mm at 84.7 mm/s;
O40001's tip within 0.014 mm of the path while cutting, every block within 0.01 s, as v9.
**Rejected in the dashboard:** "Mesh is noticeably weaker than previous versions." Requests
keep reusing v9.

**What is wrong with it** (the checking chat; renders in `data/scratch/2026-12-02_v10-check/`):
1. **A patch hangs in the work area.** One patch closes the opening the head, the strands under
   it and the generated carriages left in the column's front: one large, uneven hole, closed
   with a fan from under the head down to the table, which passes through it.
2. **The mesh:** a tall, narrow block with a solid back and right side, from close frames.
3. **The stand-ins are plainer than v9's:** one guard, the left; a plain table with tall end
   blocks (no T-slots, though cited; no vises); a plain saddle and nose (its spin cannot be
   seen).

**The scorecard** (decision 0039), on v3's photos (`--photos`, one key):

| Measure (target) | `v3` (chat, photos) | `v5` (agent, photos) | `v8` (chat, lower circle) | `v9` (chat, v8's mesh) | `v10` (agent, higher circle) |
|---|---|---|---|---|---|
| Photo match on v3's photos | 0.751, 0.797, 0.842 | 0.750, 0.769, 0.830 | 0.745, 0.804, 0.793 | v8's mesh | 0.756, 0.751, 0.804 |
| The head's hold | 0.014 mm | 0.64 mm | 0.0135 mm | 0.0135 mm | 0.0135 mm |
| Control: tip while cutting | 0.017 mm | 0.645 mm | 0.014 mm | 0.014 mm | 0.014 mm |
| Evidence: quotes found | 76, 0 missing | 61, 1 elsewhere | (v6's facts) | (v8's) | 52, 2 not found (one quote's brackets) |
| v4's faults: pedestal, shards, holes | none | no pedestal, no shards; a gap under the head | none | none | none; a patch hangs in the work area |
| Review | approved | approved | rejected (the shield) | approved | rejected (the mesh) |
| Time; calls | (chat) | 54.4 min; 100 | (chat) | (chat) | 45.5 min to submit; 101 |

- **So** [INFERENCE]: the silhouette match does not see what Daniel rejected v10 for; it sees the
  outline only. The agent's process held (no held-back file, the right hold, a clean dry run,
  the program on its path), while the mesh and the stand-ins fell short of the chat's v9 from
  the other circle.

**Tool gaps found in the agent's build from video** (the agent's eight, in its worklog, and the
checking chat's):
1. **The person reviews frames and cut-outs without seeing them** (the chat; Daniel): the
   dashboard shows no frame sheet, pick or cut-out sheet, and a question can carry no image. The
   job's page should show them.
2. **The cut-outs are shown to the person only after failed tries** (the chat; Daniel): the
   procedure asks the person to draw after two or three tries, so a cut-out the agent judges
   right is never seen.
3. **A large, uneven patch passes unreported** (the chat): no warning gives a patch's size or
   how far it is from flat.
4. **`inspect_geometry`'s views render as speckle** on a 40000-face mesh (agent's gap 1).
5. **`footprint_deg` is null** when the lowest band is a foot under the body, and no tool scans
   yaw by plan area (agent's gap 2). Closed 2026-12-08 ("Before the third run", item 5).
6. **A track from a SAM box alone lost the machine** on the portrait clip; from a finished mask it
   held (agent's gap 3).
7. **`preview_twin` stops when one patch no longer finds its hole** (agent's gap 4).
8. **No tool renders a document's page** (agent's gap 5).
9. **Stand-in solids repeat only in a line** (agent's gap 6; ten pockets typed by hand).
10. **`set_scale_length` cannot leave out a foot or say what the cited height spans** (agent's
    gap 7). Closed 2026-12-08 ("Before the third run", item 6).
11. **No image library in the backend environment** for its own contact sheets (agent's gap 8).

### The advisors' answers (meeting of 2026-12-03)
Asked on their page (https://claude.ai/artifact/TPQkoEC8sBVrwEX4RcRnME, section 10); Daniel's
report of the meeting:
1. **The last two weeks: the proposed plan is accepted.** In order: the three fixes (frames and
   cut-outs shown in the dashboard for review; a warning for a large, uneven patch; the agent
   always shows the person its cut-outs), then a third agent run from video, then the final
   report before the semester ends (about 2026-12-17).
2. **Filming:** Daniel films the TM-1 again at the lab ("tomorrow", from his message after the
   meeting), following the instructions below.
3. **The lab's answers** (the arm's iRC program, the VF-3's Settings 78 and 30 and the +A and +B
   jog, the TM-1's jog): still no response from the lab; the advisors said to **shelve them for
   now**. Decision 0033's labelled test program stays the arm's level 3; the VF-3's +A and +B
   stay stand-ins.

PR #46 (v10's record and the advisors' page) was merged on Daniel's word after a check of
Ava's PR #47 on main: it touched another README row, `example.env`, her worklog and new files in
`pipelines/a/`, none of ours; the merged branch passed the quick tests (974 passed). Her new
modules carry ruff findings and import packages not in `pyproject.toml` (pdfplumber, bs4,
neo4j, ollama, paddleocr); `pipelines/a/__init__.py` does not import them, so nothing else is
affected. Reported to Daniel, left to her (her pipeline).

### Fix 1: the frames and cut-outs on the job's page (2026-12-07)
Tool gaps 1 and 2 (above): the person was asked to review frames and cut-outs they could not see.
[Decision 0044](decisions/0044-showing-the-person-what-they-review.md) (proposed):
- **The API:** a job's `review` lists, for each video, its contact sheet, its proposed frames and
  its tracks (the newest first, with how each was prompted), then the cut-out sheet, each with
  when it was last written (`workspace/files.py`, `run_review`).
- **The dashboard:** a section "For your review" above the photos, grouped by video, with what to
  check on each. Each photo the last preview showed is drawn with what its cut-out leaves out
  greyed (`components/media.tsx`, `lib/review.ts`).
- **The images:** a several-part preview's `parts.png`, `cuts.png` and the parts over each fed
  photo are now listed too.
- **Tried on v10's run** (headless Edge, the real data, read-only): the frame sheet, tracks 2 and
  1 ("from the cut-out of src-frame-59b596825caf (9.05 s); 1805 frames tracked", "from a SAM box
  at 14.05 s"), the cut-out sheet, and the three fed frames greyed outside the machine. v10's
  picks were never written to the run (no `frames/<video>_picks.png`), so none is listed.
- **Tests:** backend `test_workspace_files.py` and `test_api.py`; dashboard `review.test.ts`.
- **Next:** fix 3 (the agent's procedure points the person to "For your review" and always shows
  the cut-outs), then fix 2 (the patch warning).

### Fix 3: the person always sees what they review (2026-12-08)
Decision 0044, accepted by Daniel on 2026-12-08 ("decision record 0044 looks good"), with its
update. **His request on the page:** "consider visually showing which of the frames the AI chose
so the user can make it even easier to choose."
- **The proposed frames one by one:** `pick_video_frames` writes each pick's own image and a
  record (`frames/<video>_picks.json`). The job's page shows them as cards numbered as the agent
  names them, each marked "✓ Taken as a photo: <view>" or "Not taken" (`proposed_frames`,
  matched by the frame's `pts`).
- **`review_page`** in the answers of `preview_cutouts`, `preview_video_frames`,
  `track_video_frames` and `pick_video_frames`: the job's page in the dashboard.
- **The procedure** (step 2 item 3, step 5) and the MCP server's instructions:
  - the person cannot see the agent's files;
  - picks come from `pick_video_frames` and are named by number on the page;
  - the agent always asks the person to look at the cut-outs there before `generate_geometry`.
- **Tried** on a scratch copy of v10's run with the clip (`data/scratch/2026-12-08_picks-try/`):
  four picks in 4.8 s (4.40, 15.05, 20.78, 29.06 s; none holds the whole machine), and pick 3,
  taken as a photo, marked on its card.
- **Not built:** a gate on `generate_geometry` until the person confirms in the dashboard; the
  third agent run tests the procedure first.
- **Restart the MCP server (`/mcp`)** before the third agent run.
- **Next:** fix 2, the warning for a large, uneven patch.

### Fix 2: a warning for a large patch (2026-12-08)
Tool gap 3 (above): v10's patch across the column's front hung in the work area, and nothing
warned. [Decision 0045](decisions/0045-warning-of-a-large-patch.md) (accepted by Daniel, 2026-12-08):
- **The warning:** `spec_warnings.patch_warnings` warns when a patch's fan is over 5% of the
  twin's largest extent squared. The message gives the hole's span, the fan's area and how far
  its edge is from flat. It shows in `preview_twin`'s issues and `dry_run_twin`'s
  `spec_warnings`, and never changes `clean`.
- **Measured on every stored several-part run** (`data/scratch/2026-12-08_patch-measure/`):
  - the largest patch of any twin not rejected for its mesh is 3.7% (`haas/tm1@v3`, 0.217 m2);
  - v4's is 25% (1.43 m2), and v10's are 36%, 14% and 9% (2.77, 1.05, 0.66 m2; the 2.77 m2 fan's
    edge is 0.42 m from flat);
  - the warning fires on v4 (one) and v10 (three) and nowhere else.
- **The procedure** (step 8) names its fixes: cut less, a stand-in, or an issue saying why.
- **Daniel (2026-12-08):** he restarted the MCP server, agreed with leaving out the gate on
  `generate_geometry` (fix 3), and wants to see whether the agent follows the new instructions
  in the third run.
- **Daniel (2026-12-08, after):** decision 0045 accepted; he restarted the MCP server again;
  the branch's pull request opens after the third run.
- **Next:** the third agent run, from Daniel's new footage when he has filmed it.

### Before the third run (2026-12-08)
Daniel's word (2026-12-08): three small fixes while the footage waits, then a draft of the final
report, and tool gaps 5 and 10 if time allows.
1. **The runner's stale callback id** (Phase 3's "Why the runner sometimes does not start"):
   `isaac_runner.py`, `isaac_controls.py` and `usd/isaac_recorder.py` keep the stage's id
   (`omni.usd.get_context().get_stage_id()`) with their callback's, and `stop()` deregisters it
   only on the same stage. Opening a file, even the same one again, gives a new stage id and has
   already cleared the callback.
   - **Headless trial** (`data/scratch/2026-12-08_stale-callback/trial.py`, Isaac Sim 6.2): open
     one program folder's file, run the runner and the recorder, open another, run them again.
     With the old scripts, recorder then runner: the runner removed the recorder's callback (id
     2, now the recorder's). With the fixed scripts both stayed hooked, in either order and after
     reopening the same file.
   - Program folders written before 2026-12-08 keep the old scripts (they are copied at build
     time): for those, restart Isaac Sim or run both scripts twice. Daniel's own check stays the
     acceptance.
2. **Tool gap 7: `preview_twin` stops when one patch no longer finds its hole.** The preview
   (`inspection.placeable_patches`) now leaves such a patch out, with an error on
   `<part>.patches[n]` that says so, and shows the twin with that hole open and listed under
   `holes` with its centre. Only the preview is lenient: a dry run and `submit_twin` still refuse
   the spec. The procedure's table of errors says what to do. Tested on a synthetic box and
   through the MCP tools (the drill-press test, a stale patch at (9, 9, 9)).
3. **Tool gap 6: a track from a SAM box alone lost the machine.** The procedure (step 2's
   picking and step 5's tracking) now says to open a box track's sheet before picking from
   it, and, where it lost the machine, to file one frame, finish its cut-out, and track again
   with `prompt="mask"`. No code: the tools already track from a mask.
4. **The final report's draft** ([docs/final-report.md](final-report.md), 2026-12-08): the
   whole semester (every twin, the agent's builds, the scorecard, the limits and the gaps left),
   with the video plan in detail; its section 6 waits for the third run.
5. **Tool gap 5: the turn where the base has no long axis.** `inspect_geometry` now also gives
   `plan_deg`, the further turn that makes the mesh's outline seen from above smallest
   (`mesh_tools.plan_turn`), and a warning names it when `footprint_deg` is None.
   [Decision 0022](decisions/0022-several-photos-per-run.md), update, accepted by Daniel (2026-12-08).
   - **Tried on every stored mesh** (`data/scratch/2026-12-08_plan-turn/`): on v10's, 31.5° (the
     agent's script found 30-36° and it chose 33°); elsewhere within 0-4.6° of the chosen turn,
     but 9.3° on v4. The footprint stays first where it has a long axis.
6. **Tool gap 10: what the cited height spans.** `set_scale_length` takes `span`, the two ends
   an overall length covers along its axis (from `base_z` to the top, say), and its answer's
   `scale_measured` says what was measured and what the mesh reaches beyond it. Specs without a
   span measure as before. [Decision 0024](decisions/0024-drill-press-facts-and-scale.md),
   update, accepted by Daniel (2026-12-08).
7. **Restart the MCP server (`/mcp`)** before the third run: both change the tools' answers
   (done by Daniel, 2026-12-08).

### Filming the TM-1 again (for the third agent run)
What the last clips taught, and so what to film [INFERENCE unless cited]:
- Both 2026-11-19 circles are portrait 4K at about 60 fps, and on neither does any frame hold the
  whole machine (`pick_video_frames`' first rule found none; "Close frames", above). The higher,
  closer circle gave v10's tall, narrow mesh; the chest-height circle gave v7-v9.
- The TM-1 is 90 in wide, 64 in deep and 109 in high (Haas's operating dimensions,
  `pipelines/b/haas_tm1.reference.json`, keys `overall_*`). Seen across a corner it is about
  110 in (2.8 m) wide [INFERENCE: the diagonal of 90 by 64 in]. To hold 2.8 m high or wide with
  some margin, a phone's main (1x) lens needs about 3.5-4 m from the machine's middle in either
  orientation [INFERENCE: a 24 mm-equivalent lens, about 74 by 45 degrees in 16:9]. The 0.6x lens
  fits from closer, with more bending at the edges.
- The overlay cameras are orthographic (`photo_marks.Camera`), and the generator was trained on
  rendered views [INFERENCE]: a view from farther away, with less perspective, suits both.
- One clip of 30.1 s was 272.8 MB (about 9 MB/s); the upload takes 1 GiB a video
  (`api/context.py`, `MAX_VIDEO_BYTES`) and four videos a job (`api/jobs.py`, `MAX_VIDEOS`), so
  a clip at 4K 60 fps should stay under about 100 s.

The instructions given to Daniel (2026-12-07):
1. **Before filming:** ask the lab before moving anything. The caution panel by the pendant and
   any stool or sign in front of the machine: if they may be moved aside for the filming, ask
   whoever is responsible; otherwise film round them. Do not operate the machine.
2. **Camera:** landscape; 4K at 60 fps as before; the 1x lens; zoom fixed for the whole clip;
   stabilisation on; lock focus and exposure on the machine (press and hold on it) before
   starting.
3. **Clip 1, the main circle:** chest height, as far back as the room allows, so the whole
   machine, from the floor to the top of the carousel and hoses and from the guard's end to the
   pendant, fits with a hand's width of margin all round (about 3.5-4 m from its middle). A slow
   full circle, the machine in the middle of the frame, pausing 3 s at each corner and each side
   (eight stops); 60-90 s in all. Where the room stops you stepping back, keep walking at the
   distance you have; do not move in closer.
4. **Clip 2, only if clip 1 was cut off somewhere:** the same circle with the 0.6x lens from where
   the room allowed.
5. **Stills at the eight stops** of clip 1, from the same places (cheap insurance: v3 was built
   from three corner photos).
6. **Details, close, as evidence** (stills or short clips, not fed to the generator): the
   carousel and its white shield; the table from above with its T-slots and anything bolted on;
   the saddle and its handwheels; the spindle nose; the pendant; each side guard. v10's stand-ins
   for these were plainer than v9's.
7. **Filing:** upload clip 1 (and 2) in a new dashboard job, or hand over the files to be filed
   under `inputs/videos/` with `SOURCES.md` rows and SHA-256 sums. A nameplate in a shot stays in
   `data/`; its serial never goes in a commit.

**What came back (2026-12-08):** Daniel filmed the TM-1 on 2026-12-08 and handed over the files
(filed under `inputs/videos/` and `inputs/photos/`, `20261208_*`, with their `SOURCES.md` rows,
every SHA-256 checked against the original). His notes: the machine stands close to the wall and
other machines, so no full circle was possible, and at 1.0x the whole machine fitted in frame for
only a few steps at the front; the lab was cluttered, and chips cover the table.
- **`20261208_tm1_0.6x_best-run_4k60.mp4`** (his best, after moving things aside; the 0.6x
  lens, Daniel): 46.5 s, landscape
  3840 x 2160 at 60 fps, from the back-left round the front to the back-right. The whole machine
  is in frame at about 20-26 s, which no frame of either 2026-11-19 clip managed. A finger shows at
  the left edge at about 26-34 s. Daniel confirmed the 0.6x (ultra-wide) lens; its file and his
  original are renamed to say so.
- **`20261208_tm1_0.6x_before-moved-stuff_4k60.mp4`**: the same path before things were moved;
  the SME sign stands in front of the operator-right side and back.
- **`20261208_tm1_1.0x_trial_1080p60.mp4`**: 6.6 s at 1920 x 1080 (its original's name said 4K;
  renamed on Daniel's word),
  the front square on from a distance.
- **30 close-ups** (the 23 mm main camera): the carousel from six sides, both side guards, the
  pendant from six sides, the saddle and its handwheels, the spindle nose, the table with its two
  vises. No still from the eight stops of instruction 5; the video's frames stand in.
- Contact sheets in `data/scratch/2026-12-08_new-footage/`.

### The third agent run (`haas/tm1@v11`, planned 2026-12-08)
The advisors' second item of the last two weeks (meeting of 2026-12-03). It tests the three
fixes and the pre-run fixes on footage filmed for them. On this branch
(`feat/video-plan-final-fixes`); its pull request opens after the run (Daniel, 2026-12-08).

#### What is different from v10's run, and what stays
- **The same:** a fresh Claude Code session through the MCP tools, recorded by Daniel; a
  dashboard job with "Build a new version" ticked and one video; the Haas documents; the
  held-back files; level 3 by Haas's O40001; one cut-out made right, then tracked; Daniel's
  answers to the likely questions; the Isaac Sim checks (sections 11 and 12).
- **Different:**
  - the footage: landscape, with the whole machine in frame at the front (the best run);
  - the person sees what they review (decision 0044): the frame sheet, the proposed frames one by
    one, the tracks and the cut-outs on the job's page, which the agent names (`review_page`), and
    the agent always asks about the cut-outs before `generate_geometry`;
  - the large-patch warning (decision 0045); the preview that survives a stale patch; box tracks
    checked before picking; `inspect_geometry`'s `plan_deg`; `set_scale_length`'s `span`;
  - Daniel's 30 close-ups, which the agent may add as evidence for its stand-ins (v10's were
    plainer than v9's);
  - held back as well: v10's run and `docs/final-report.md`.
- **The new version** will be `haas/tm1@v11`. `request_twin` after its submission should still
  answer v9 (approved; v11 not reviewed).

#### Limits of the test [INFERENCE]
- **CLAUDE.md**, which every session loads, describes v7-v10 and v10's faults (the patch in the
  work area, the tall mesh, the plain stand-ins). The agent starts knowing what to avoid; named
  in the report as a limit, as for v4, v5 and v10.
- **The procedure and the decision records** name v10's numbers (its turn, its patch's area):
  the tools' documentation, which the agent may read.
- **No reference masks** for these frames: the cut-outs are judged by eye on the job's page and by
  the mesh's match to v3's photos (the scorer's `--photos`).
- **The 0.6x lens** (Daniel) bends straight edges near the frame's sides; the overlays' cameras are
  orthographic, so the photo overlays and IoU may read a little worse for it.

#### Daniel's run-sheet
Two Claude Code sessions: **the agent** (a fresh one, recorded) and **the checking chat** (this
one). Keep them apart.
1. **Before recording.** On `feat/video-plan-final-fixes`, pulled. In `dashboard/`:
   `npm run build`. In `backend/`, PowerShell: `$env:MOONWALKERS_GEN_ROOT = "C:\mw-gen"`, then
   `uv run python -m moonwalkers.api`; open http://127.0.0.1:8000/.
2. **The job, in the dashboard:** manufacturer `Haas Automation`, model `TM-1`, **"Build a new
   version" ticked**; the one video
   `data/machines/haas-tm1/inputs/videos/20261208_tm1_0.6x_best-run_4k60.mp4` (420.8 MB; the upload
   finds it by its SHA-256 and keeps one copy). Origin: "Filmed by Daniel Sweet in Dr. Li's lab,
   CSUN, 2026-12-08; 0.6x lens; from the back-left round the front to the back-right (no full
   circle: the wall and other machines); the team's own video; internal research only; may show serial
   numbers, keep out of commits." Start the job; **draw nothing yet.** Tell the checking chat,
   which reads the job's `request.json` before the agent starts.
3. **Record** the whole session for the semester's presentation and report (Daniel, 2026-12-08);
   "Recording the run" below.
4. **The agent:** a new Claude Code session at the repository's root; paste the prompt below;
   allow its tool calls as they come.
5. **Its questions** are yours to answer; each goes in the report as human help. Likely ones:
   - *Its frame picks:* open the job's page, "For your review": check each proposed frame is the
     view it names and holds the machine whole where the clip allows; "Confirmed", or which.
   - *Its cut-outs (now always asked):* look at the cut-out sheet and the greyed photos; anything
     of another machine, the sign or the floor kept, or the machine's edge lost: say which, or
     draw it ("Edit the cut-out", save and preview, time it), then "Drawn and saved".
   - *Which length scales the twin:* "Your call: cite it, say what it spans, and log the
     disagreement" (v10: "Height 109 in").
   - *The carousel's pockets:* "10 pockets". *A side guard or the pendant:* "Your call; the
     close-ups show them".
   - *A spec warning it cannot clear:* "Your call: fix it, or say why in an issue."
6. **After its submission** it reports the reuse check, its comparison and a worklog summary,
   and commits nothing. Stop the recording.
7. **Isaac Sim** on the agent's run (the checking chat gives the files): level 1 by eye on
   `twin.usdc`; level 2 as section 11; level 3 as section 12 (its program folder has the fixed
   scripts, so no restart is needed between files).
8. **Review in the dashboard:** yours alone, once the checks are in.

#### Recording the run (for the semester's presentation and report)
Daniel wants the run's date, time, tool-call count, result and a screen recording (2026-12-08).
The checking chat measures the first four from the session's transcript and the run folder; the
recording is his. [INFERENCE throughout: what makes a recording usable later.]
- **The tool:** the Snipping Tool's screen recording (Win+Shift+R, or Snipping Tool, Record),
  drawn over the whole screen. Not the Game Bar (Win+Alt+R): it records one app's window, and the
  run moves between VS Code and the browser. Nothing to install. **Make a 10 s test first** and
  play it back: the picture is sharp, the clock shows, and the file saves. Check a few GB free
  on the drive it saves to.
- **The screen, set once for the whole run:**
  - VS Code with the agent's session on one half and the browser with the job's page on the
    other (Win+Left, Win+Right), so the agent and what you review show together;
  - the taskbar clock visible (it dates and times the video);
  - text large enough to read on a projector: Ctrl+= in VS Code two or three times, and the
    same in the browser.
- **Private things off the screen:** Do Not Disturb on (no notifications); email, chat and other
  browser tabs closed; never open `.env`, a token or the nameplate photo while recording.
- **Start** before the job: record the dashboard's upload of the best run (step 2) if you like,
  or start just before pasting the prompt. Note the clock time at the start.
- **While it builds:** keep recording through the waits (generation about a minute, tracking
  about 90 s, dry runs); they are cut later. When the agent asks you something, open the job's
  page, "For your review", on screen before you answer: that moment shows the fixes at work. If
  you draw a cut-out, draw it on screen. If the recording stops, start a new part at once and
  note the time.
- **End** after the agent's last summary: show the twin's page in the dashboard (`haas/tm1@v11`,
  needs review), then stop. Note the time.
- **Afterwards:** save the recording (or its parts) to
  `data/machines/haas-tm1/runs/<the run>/screen-recording/` (gitignored; the run folder is the
  job's) and tell the checking chat. A shorter cut for the presentation (the key moments at
  speed, with the clock) can be made with ffmpeg, already on the PATH, if asked.
- **Isaac Sim (step 7):** recording the twin's checks the same way gives the presentation the
  machine moving and O40001 cutting.

**What the checking chat hands Daniel after the run** (for the presentation and the report):
the date; the session's start and end, and the time to `submit_twin`; the MCP tool calls in all
and by tool; the questions it asked and his answers (frame picks, cut-outs, scale); what it
built (parts, stand-ins, joints, program); both validators; the spec warnings and what it did
with them; his Isaac Sim levels; the scorecard beside v3, v5, v8, v9 and v10; his review; and
the moments in the recording worth showing, with their times.

#### The agent's starter prompt
```text
Use the MoonWalkers MCP tools to build a new version of the Haas TM-1 twin, with a program it
runs, for the open dashboard job (list_jobs finds it). The job holds one walkthrough video and
no photos. Follow docs/agent-procedure.md, including step 2's video items (preview_video_frames,
track_video_frames and pick_video_frames to propose frames, add_video_frame), its cut-outs
(preview_cutouts, set_photo with edits, tracking one finished cut-out to the other frames), the
person's review on the job's page (I cannot see your files: send me to review_page for your
frame picks and, always, for the cut-outs before generate_geometry), section 5b (a machine of
several parts), the spec warnings (5b, items 8-10) and step 3's programs.

What you may read, and what not until you have submitted:
- Read the Haas documents in data/machines/haas-tm1/inputs/documents/ yourself (listed in
  data/machines/haas-tm1/inputs/SOURCES.md): the Toolroom Series sheet, the Toolroom addenda of
  2002 and 2009, the TM-1 layout drawing, the mill operator's manuals of 2009 and 2023, and the
  two saved web pages. Cite every fact with its PDF page and a short quote. Where sources
  disagree, name both, pick one and say why.
- The machine's photos in data/machines/haas-tm1/inputs/photos/ may be added as evidence
  (add_input, use "evidence") where a part needs one; the 30 close-ups of 2026-12-08
  (20261208_*, named by part and view in SOURCES.md) show the carousel, the side guards, the
  pendant, the saddle, the spindle nose and the table. The generator takes frames of the job's
  video only.
- You may read docs/agent-procedure.md, docs/tool-guide.md, the decision records in
  docs/decisions/, and backend/src/moonwalkers/control/programs/haas-o40001-basic-program.json as
  the format of a mill program. State its machine and setup for your own joints and frame, and
  cite the manual's pages for the program yourself.
- Do not open, until you have submitted: backend/src/moonwalkers/pipelines/b/haas_tm1.reference.json,
  anything under data/machines/haas-tm1/part_cutting/ or data/machines/haas-tm1/runs/ other than
  your own run, data/machines/haas-tm1/programs/, anything under data/scratch/ but your own dry
  runs, the research notes on the TM-1 and on mill programs in docs/research/, the worklogs,
  docs/lab-machines-plan.md, docs/lab-machines-report.md, docs/video-plan.md or
  docs/final-report.md. Measure the mesh yourself with the tools.

While building:
- Open every sheet and view the tools return: the frame sheets, the track's sheet, the proposed
  frames, the cut-out sheet, the mesh views, each part_<id> view and the photo overlays.
- Get one frame's cut-out right first (SAM's box and points, and edits), then track it to the
  other frames and check each tracked cut-out. Then ask me to look at the cut-outs on the job's
  page before generate_geometry, even if they look right to you.
- Act on every spec warning in preview_twin and dry_run_twin: fix it, or say why in an issue.
- For level 3, record Haas's basic program O40001 (2023 Mill Operator's Manual, p. 102) as a
  program_interpreter behaviour with add_control, so the build writes its program folder.
- Ask me when a judgement changes the twin and the sources do not settle it. Install nothing.
  Never review the twin. Write no serial number from any photo anywhere in docs/.

Before submit_twin: dry_run_twin until it is clean (a submitted version is kept for good).
Then submit_twin, and run both validators on the stored twin.usdc, every file in checks/ and
the program folder's program.usdc: uv run python -m moonwalkers.usd.validate <file> and
uv run omni_asset_validate <file>, from backend/.

Afterwards:
- Call request_twin for the TM-1 and report its message (a newer approved version may be
  reused; say which and why).
- Compare your facts with backend/src/moonwalkers/pipelines/b/haas_tm1.reference.json, and your
  spec with data/machines/haas-tm1/runs/2026-11-30_run-004/geometry_spec.json (v9, approved, from
  the lower circle's frames) and data/machines/haas-tm1/runs/2026-12-02_run-001/geometry_spec.json
  (v10, rejected for its mesh, from the higher circle). Report every difference, and which you
  think is right and why.
- Write a summary of the session in docs/worklog/<today's date>.md: the tools you called, in
  order; your choices and why; the frames you picked and my review of them; the questions you
  asked me and my answers; the cut-outs I drew or corrected; the spec warnings and what you did
  with each; the results; anything that went wrong; the tool gaps you found. Do not commit.
```

#### Then the checking chat
- **Before the agent starts:** the job's `request.json` (the video's source, the machine,
  `new_version` true).
- **While it builds:** it walks Daniel through the run-sheet; it does not build, and does not
  answer the agent's questions for him.
- **After the submission:** the transcript (no held-back path before `submit_twin`; the calls by
  tool; whether it sent Daniel to the job's page for the picks and the cut-outs before
  generating); the quotes; both validators; the hold (decision 0034's); the spec warnings on the
  stored run (the patch warning above all); no serial number in its worklog entry.
- **The scorecard** (decision 0039): v11 beside v3, v5, v8, v9 and v10 on v3's photos; v4's and
  v10's faults; the session's time and calls; Daniel's review and any drawing time.
- **Then:** this section's record, the final report's section 6, the tool guide's "How the tools
  did", the worklog, the README and CLAUDE.md; the branch's pull request; stop.

- [x] The footage filed (2026-12-08)
- [x] Daniel's choices (2026-12-08, "All is confirmed"): the best run as the job's one video; the
      close-ups as evidence; the best run's lens is the 0.6x
- [x] The run (2026-12-08); Daniel's checks; the scorecard; the record
- [ ] The pull request (the advisors' page for 2026-12-10: https://claude.ai/artifact/SsUceJmZJEfpMW5NFQUp2E)

### The third agent run (2026-12-08)
The record: the agent's own entry in [worklog 2026-12-08](worklog/2026-12-08.md) ("The third
agent run from video"), the checking chat's entry after it, and the run's `RUN.md` (findings,
Daniel's check, his review, and the times of the screen recording's moments).
- **The session** (transcript `5e19aa62`; Daniel's screen recording, OBS, from 21:03:41): the
  prompt at 21:07:39 PST, `submit_twin` at 21:56:49 (**49.1 min**), the session's end at 22:03:39
  (56.0 min; Daniel's stopwatch about 56). **114 MCP calls to 27 of the 32 tools** before
  submitting, 115 to 28 with `request_twin`; 282 tool calls of every kind. Its context was
  compacted once (21:37). No held-back path before `submit_twin`: its own run, its own dry run and
  its session's temp folder only. No serial number in its worklog entry.
- **The frames:** `pick_video_frames` (from a SAM box track of the front frame) proposed 1.15,
  13.80, 34.79 and 44.39 s; by time windows, two were sides. The agent proposed three corners,
  16.38 s and 30.14 s from the contact sheet with pick 44.39 s, and **sent Daniel to the job's
  page**: "Three corners (Recommended)".
- **The cut-outs:** the front-left by SAM's box and points and four edits; tracked by SAM 2 from
  that finished mask; the front-right with two edits, the back-right unchanged. **The agent sent
  Daniel to the job's page before generating**; he answered "I'll draw changes", drew the
  coolant hose's arc on the back-right (17 points, about 3 min), then "Done, generate".
- **The scale:** at the table's cited 47.75 in the generated guards stood closer than the table's
  travel, so the agent asked: Daniel chose "Width, 90 in (Recommended)".
- **What it built:** `haas/tm1@v11`: the frame (side guards and pendant as generated), the head
  and the carousel's cover cut from the mesh; stand-ins for the table (with its chip-guard box
  and end shields), the saddle (with the Y handwheel), the spindle nose and the 10-pocket
  carousel; decision 0034's hold; O40001's program folder. `dry_run_twin` clean on its first call
  with no spec warnings; both validators clean on all five files (re-run by the checking chat).

**Daniel's Isaac Sim check (2026-12-08; log `kit_20261208_222939.log`, no errors):**
`twin.usdc` "nothing moved and all looked good" (the head at -0.0135 mm); `checks/slide.usdc`
"looked smooth but table clipped into both side guards"; each axis to its upper end within
0.003 mm at 84.67 mm/s; `checks/spin.usdc` "both carousel and spindle spun counter clockwise";
targets typed in `twin.usdc` reached, and Shift + drag did not move the head; O40001 "all looked
great": the tip within 0.014 mm of the path while cutting, every block within 0.01 s.
**Levels 1-3 met. Approved in the dashboard:** "Smoother mesh, good detail. Missing back of left
side guard". Requests now reuse v11.

**What is wrong with it** (the checking chat; renders and scripts in
`data/scratch/2026-12-08_v11-check/`):
1. **The table clips both side guards** at the ends of X: 0.062 m into the operator's-left one,
   0.048 m into the right (`guards.py`; the guards 1.904 m apart inside, the table's sweep
   2.016 m). The agent logged the left only and had told Daniel the width's scale would clear.
2. **The spindle turns the wrong way for M03.** "M03 turns the spindle on in a clockwise
   direction" (2023 manual, PDF p. 104); v11's axis is +z, so M03 turns it counter-clockwise
   seen from above [INFERENCE: that Haas's clockwise is seen looking down the spindle]. v3 and
   v10 share it; v5, v8 and v9 use -z. Found by the agent after submitting.
3. **Smaller:** the nose is the generated one's size (likely too wide); the carousel's indexing
   disc includes the fixed shroud's rim; the back of the left guard is missing (Daniel); the
   cited carousel-to-spindle distance was not used as a size check (it measures within 2.1%).

**The scorecard** (decision 0039), on v3's photos:

| Measure (target) | `v9` (chat, v8's mesh) | `v10` (agent, higher circle) | `v11` (agent, landscape) |
|---|---|---|---|
| Photo match on v3's photos | 0.745, 0.804, 0.793 | 0.756, 0.751, 0.804 | 0.724, 0.734, 0.834 |
| The head's hold | 0.0135 mm | 0.0135 mm | 0.0135 mm |
| Control: tip while cutting | 0.014 mm | 0.014 mm | 0.014 mm |
| Evidence: quotes found | (v8's) | 52, 2 not found | 47, 0 missing, 17 not checkable |
| v4's faults; the patch warning | none | a patch in the work area | none; no warning (long faces 6,315 sq in against v10's 11,421, on the edges) |
| Review | approved | rejected (the mesh) | **approved** |
| Time; calls | (chat) | 45.5 min to submit; 101 | 49.1 min to submit; 114 |

- **So** [INFERENCE]: the three fixes did what they were for: the person saw the frames and the
  cut-outs before the mesh was made, and corrected one. The outline match again does not follow
  the review (v11 is approved at about v10's match); the faults Daniel's check found are ones no
  tool looks for yet (items 4 and 5 below).

**Tool gaps found in the third run** (the agent's seven; the checking chat adds none, but
confirms 4 and 5 by the check):
1. `add_input` refuses evidence photos once the mesh is generated ("start a new run to use
   others"); the close-ups went in as reference sources.
2. No tool measures a section of the mesh or a face's height; the agent used scripts.
3. `pick_video_frames` proposes by time window, not by angle round the machine, so it proposed
   sides where a corner grid wanted corners.
4. Nothing checks the spindle joint's sense against M03's clockwise, and the procedure does not
   say which way.
5. Nothing checks a stand-in's travel against the fixed mesh (the table against the guards).
6. `preview_twin` reports a thin sheet's cut edge as a hole, and it cannot be marked as accepted.
7. Cut shapes are a union: a cylinder cannot be limited by a box.

**For v12** (after the semester): the left guard's back; the guards' clearance; the spindle's
axis (-z); a narrower nose; a carousel disc without the shroud's rim; `carousel_to_spindle` as a
size check.

## Beside the phases
- **Shelved (the advisors, 2026-12-03):** the lab has not answered, so the two items below wait.
- **The lab's iRC program** (expected the week of 2026-11-30): run on `igus/rebel6dof02@v5`, as the
  lab plan's Phase 3 ran the labelled test. Decision 0033 ("as is until we know if we get the
  program from the lab") is revisited then. It gives a program folder, and no new twin unless the
  program needs one. Its own small pull request when it comes.
- **The next lab visit:** the lab plan's visit list, items 1-8 and 10-14, is still open.
  - First, Settings 78 and 30 and the +A and +B jog (the advisors); then the TM-1's jog and
    measures.
  - A phone video of each jog gives route E's simple measure: the time and direction of a move
    between two marks. That is a new scorecard row and an amendment of decision 0039.
  - Photograph the 02, not the 01, for the twin.
- **The report and the advisors' page:** at the end, before the semester ends (about 2026-12-17).

### Not in this plan
- Many-view reconstruction (route C), Gaussian splats (D), research methods for joints from
  motion (E's papers) and phone scan apps (F). The advisors put other ways to make the mesh later
  (2026-11-12); route C would be its own study.
- Pipelines A, C and D (their owners'); Neo4j, Celery, Codex; masses (a bonus).

### Decision records this plan needs
Numbered when written: 0039 is written and 0040 is taken (PR labels), so 0041 is the next free.

| Title | Phase |
|---|---|
| The scorecard: [0039](decisions/0039-the-scorecard.md), accepted by the advisors | 0 |
| Drawing and correcting a cut-out (amends 0029) | 1 |
| A video as a source of photos (amends 0022): [0042](decisions/0042-a-video-as-a-source-of-photos.md), accepted | 3 |
| Tracking the machine across a video's frames (amends 0029, 0042): [0043](decisions/0043-tracking-the-machine-across-a-videos-frames.md), accepted | 4 (b) |
| Showing the person what they review: [0044](decisions/0044-showing-the-person-what-they-review.md), accepted | the last two weeks (fixes 1, 3) |
| A warning for a large patch: [0045](decisions/0045-warning-of-a-large-patch.md), accepted | the last two weeks (fix 2) |
| The lab's iRC program, if it changes decision 0033 | beside (shelved) |

### Questions for Daniel
Answered on 2026-11-25: every recommendation taken ("Decided on review", above).
1. **The order:** the cut-out tool and the second agent run first, then video (recommended, above),
   or video first?
2. **The file's name:** keep `docs/video-plan.md` for both (recommended), or rename it?
3. **Gaps 2, 3 and 9** (warnings for a base on a slab, shards in a kept part, no size checks): in
   Phase 1 with the cut-out tool (recommended: they are what v4 was rejected for), or later?
4. **The second agent run's photos:** the same eight of 2026-11-05 as v4 (recommended, so the tool
   is the only change), or the new ones of 2026-11-19?
5. **The frame reader:** ffmpeg, already on your machine and called as a program (recommended: no
   install; teammates install it only to use video), or a Python package in the backend (an
   install, asked separately)?
6. **The first machine from video:** the TM-1 (recommended), the 01 arm, or the VF-3?
7. **The 01 arm:** worth a twin in Phase 4, or footage only?
8. **The temp folder** `data/machine photos (temp)/11-19-26/`: may it go now that the copies are
   checked (every SHA-256 matched)?
