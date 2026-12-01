# 0043 - Tracking the machine across a video's frames (SAM 2)

- **Status:** accepted by Daniel on 2026-11-30 ("Take all recommendations"), on the options as
  Claude Code proposed them in the video plan's Phase 4 (b) the same day, before any code; the
  download of `sam2.1-hiera-large` (898 MB) approved by him the same day ("Large, 898 MB")
- **Date:** 2026-11-30
- **Decided by:** team (Daniel)
- **Amends:** decision 0029 (a `mask` cut-out may be a tracked mask, with its record) and decision
  0042 (a frame's cut-out may come from a track of its video)

## Context
- **Daniel chose route B** at Phase 3's review (2026-11-30): "let's start with b, see if we can do
  the tracking across frames" ([video plan](../video-plan.md), Phase 4). Route B of the
  [research note](../research/2026-11-18-video-input-options.md): one click on one frame, a mask
  on every frame.
- **What a cut-out costs now:** SAM 1 (`sam_vit_b_01ec64`, quantised, rembg 2.0.68; decision 0029)
  cuts one photo at a time from a box and points; where it keeps a neighbour or loses a part, a
  person draws edits (decision 0041). v8's three frames needed 6, 8 and 3 edits over SAM
  (`data/machines/haas-tm1/runs/2026-11-30_run-003/request.json`), Daniel's touch-ups of the
  script's.
- **The reference to measure against:** Daniel's touched-up cut-outs of v8's three fed frames
  (13.053 s, 6.788 s and 26.049 s of `20261119_133809.mp4`), as the masks the job made from them:
  `run-003/cutouts/masks/<photo>.png`, 2160 x 3840, upright. Checked on 2026-11-30: each photo's
  cut-out settings in `cutouts/job.json` are the same as in `generator/job.json`, so these masks
  are the ones v8 was generated from.
- **What is on Daniel's machine** (checked 2026-11-30, nothing installed):
  - the generator's environment (`C:\mw-gen`, `docs/setup/generators.md`): Python 3.12.15, torch
    2.8.0+cu126 (CUDA available), **transformers 4.57.1 (Apache 2.0, its `METADATA`), which
    already holds SAM 2's video model**: `transformers.models.sam2_video` with `Sam2VideoModel`,
    `Sam2VideoProcessor`, `init_video_session(video=None, ..., video_storage_device=...)`,
    `add_inputs_to_inference_session(..., input_points, input_labels, input_boxes, input_masks)`,
    `propagate_in_video_iterator(..., start_frame_idx, max_frame_num_to_track, reverse)`, and
    `forward(..., frame=...)`, whose docstring says "The frame to process. Provide when
    streaming." Its video processor resizes to `{"height": 1024, "width": 1024}`. No SAM 2
    weights are on the machine;
  - Meta's own `sam2` package is not installed, nor its `hydra-core` and `iopath`, nor `decord`;
  - RTX 4090, 24,564 MiB; 31.8 GB of RAM; 90 GB free on C: (2026-11-30).
- **SAM 2's own pages** (read 2026-11-30; quotes in the research note's update of 2026-11-30):
  - the latest release is SAM 2.1 (checkpoints "released on September 29, 2024"); the last
    entry in `RELEASE_NOTES.md` is 12/11/2024 (`vos_optimized`, a new `SAM2VideoPredictor`);
  - requirements: "`python>=3.10`, as well as `torch>=2.5.1` and `torchvision>=0.20.1`";
    `install_requires` adds `hydra-core>=1.3.2`, `iopath>=0.1.10`, numpy, tqdm, pillow;
  - Windows: "If you are installing on Windows, it's strongly recommended to use Windows
    Subsystem for Linux (WSL) with Ubuntu" (INSTALL.md). Its CUDA extension may be skipped
    (`SAM2_BUILD_CUDA=0`), which skips only the "post-processing step ... removing small holes
    and sprinkles", and "shouldn't affect the results in most cases";
  - its video predictor reads "MP4 video and JPEG folder" only, an MP4 through `decord`; frames
    are held as float32 at 1024 x 1024 (12 MiB a frame [INFERENCE: 3 x 1024 x 1024 x 4 bytes],
    so a whole 1661-frame clip is about 19.5 GiB) unless loaded asynchronously from JPEGs;
  - licence: "The SAM 2 model checkpoints, SAM 2 demo code ..., and SAM 2 training code are
    licensed under Apache 2.0" (README); each Hugging Face model repo is tagged `apache-2.0`,
    with no access gate seen;
  - SAM 2.1's sizes (README table, "Speed measured on an A100"), and the Hugging Face repos'
    `model.safetensors` (the transformers weights):

    | Model | Parameters (M) | FPS (A100) | SA-V test J&F | MOSE val J&F | `model.safetensors` |
    |---|---|---|---|---|---|
    | `facebook/sam2.1-hiera-tiny` | 38.9 | 91.2 | 76.5 | 71.8 | 156 MB |
    | `facebook/sam2.1-hiera-small` | 46 | 84.8 | 76.6 | 73.5 | 184 MB |
    | `facebook/sam2.1-hiera-base-plus` | 80.8 | 64.1 | 78.2 | 73.7 | 323 MB |
    | `facebook/sam2.1-hiera-large` | 224.4 | 39.5 | 79.5 | 74.6 | 898 MB |
- **SAM 3** (Meta, 2025; SAM 3.1 on 03/27/2026) also tracks from points and boxes ("a drop-in
  replacement for SAM2 Video workflows", its model card). It is **gated** ("You need to agree to
  share your Hugging Face information"), under the custom **"SAM License"**, not Apache-2.0, its
  checkpoint is 3.45 GB, its README installs torch 2.10.0 (cu128), and transformers 4.57.1 has no
  `sam3_tracker_video` (checked). Using it would change the generator's environment.

## Options considered
1. **What runs SAM 2.**
   - (a) **transformers' `Sam2VideoModel`, already in `C:\mw-gen`:** the install is the weights
     only (one model's `model.safetensors` and four small JSON files from its Hugging Face repo,
     into `C:\mw-gen\models\facebook\<repo>\`, by the installed `huggingface-hub`). No package is
     added or upgraded, so the Hunyuan generator's environment is unchanged. Its streaming mode
     takes one frame at a time, so no clip has to sit in memory. [INFERENCE: transformers' port
     may differ in small ways from Meta's code; the measure below is what counts.]
   - (b) Meta's `sam2` from GitHub, `pip install -e .` with `SAM2_BUILD_CUDA=0`, in `C:\mw-gen`:
     the reference code, but it adds `hydra-core` and `iopath`, Windows is not its supported
     platform (WSL "strongly recommended"), its MP4 reader needs `decord`, and its JPEG route
     wants every frame written as a numbered JPEG (a second lossy step).
   - (c) SAM 3's tracker: gated weights, the SAM License, 3.45 GB, and a newer transformers or
     torch in the generator's environment. Not recommended now.
2. **Which model size.**
   - (a) **`sam2.1-hiera-large` (898 MB):** the best of the four on every accuracy column. Speed
     is not the bottleneck [INFERENCE: 39.5 FPS on an A100 is under a minute for a 30 s clip at
     60 fps, beside about a minute of generation].
   - (b) `sam2.1-hiera-tiny` (156 MB): 2.3x the speed, 3 points lower on SA-V.
   - (c) Both, to measure the gap on our footage (1.05 GB).
3. **What the person or agent gives as the prompt.**
   - (a) **Both, measured:** (i) a SAM box and points on one frame, in the same fractions as
     decision 0029's `sam` cut-out (route B's "one click"); (ii) a finished mask on one frame
     (a photo's cut-out with its edits, decision 0041) carried to the others (`input_masks`).
     (ii) tests whether one person's touch-up can serve every frame.
   - (b) Box and points only.
4. **How the frames reach SAM 2.**
   - (a) **Streaming from ffmpeg** (decision 0042's reader, `moonwalkers.video.ffmpeg`): every
     frame of the span decoded upright at a reduced size (portrait 1080 x 1920 [INFERENCE: SAM 2
     works at 1024 x 1024 anyway]), fed one at a time forward from the prompted frame, then a
     second pass backward over the earlier frames, decoded in chunks of a few seconds and
     reversed. Each frame named by its pts, as filed frames are. Masks kept only at the times
     asked for (and a sparse sheet), each scaled up to the frame's full size.
   - (b) Every frame into the session at once: about 19.5 GiB of float32 for one clip, over the
     GPU's memory, and most of the RAM if moved to the CPU.
   - (c) Every Nth frame only: less work, but a bigger jump between frames for the tracker.
5. **How a tracked mask enters a run.**
   - (a) **As a `mask` cut-out (decision 0029), with a record beside it:** the masks go in
     `<run>/tracks/<clip>_<NNN>/` (`<photo or time>.png`, white on the machine, plus
     `track.json`: the video's SHA-256, the prompted frame's pts, the prompt, the model, its
     weights' SHA-256, transformers' version, the span and times). The photo's cut-out is
     `method: "mask"` with that PNG, so edits can still go on top (decision 0041), and the mask's
     SHA-256 already enters the reuse key. The generator job never runs SAM 2.
   - (b) A new method `track` naming the video, the frame and the prompt; the generator job
     re-runs the track before it generates. Repeatable from the request alone, but SAM 2 loads
     in every generation, and the request schema and the key change.
6. **The tools, and this phase's scope.**
   - (a) **Measure first, then the tools:**
     1. a job script in the generator's environment (`generators/scripts/sam2_track_job.py`,
        called as a subprocess, as the cut-out job is) and a command,
        `... pipelines.b track <run> --video <source> --at <s> (--box/--points | --from-photo
        <source id>) [--keep <s> ...] [--compare <masks>]`, which writes the track folder and a
        sheet, and prints IoU against masks;
     2. the measure (below);
     3. then, if the measure is worth it, the MCP tool `track_video_frames` (the same inputs,
        returns the sheet and the track's masks), and `add_video_frame` with
        `cutout_from_track` (the filed frame gets the tracked mask as its `mask` cut-out); the
        dashboard shows a tracked mask as it shows any `mask` cut-out (nothing new there).
   - (b) The tools only, without the measure: the plan's success would be untested.
   - (c) Also pick frames by the tracked masks (the share of the frame the machine fills,
     whether it touches the edges; Phase 3's "For the next phase"). It needs a mask on every
     frame, which (a) makes [INFERENCE]; Phase 4's time allowing, as its own step after the
     measure.

### The measure (proposed)
- **Against Daniel's three masks** (`run-003/cutouts/masks/`), IoU on the full 2160 x 3840 frame,
  each tracked mask with `min_piece` 0.02 applied as v8's were:
  - prompt (i), v8's own box and points (no edits) on each of the three frames in turn, tracked
    to the other two: 3 tracks, 9 IoUs (the prompted frame's own IoU is SAM 2's single-frame
    cut-out);
  - prompt (ii), Daniel's mask on each frame in turn, tracked to the other two: 3 tracks, 6 IoUs;
  - the baseline, no install: SAM 1 with the same boxes and points and no edits (the cut-out
    preview of a scratch copy of run-003), 3 IoUs.
- **And:** time per track, GPU memory, the frames where the mask is lost or leaks onto the room
  (a sparse sheet over the clip, by eye).
- The three frames span 6.788 s to 26.049 s of one circle, so a track crosses about two thirds
  of the way round the machine [INFERENCE: from the views, front left, front right and back
  left]. This is a harder test than a mask on neighbouring frames.
- **No twin is built in this phase** unless Daniel asks for one: the carousel's shield waits for
  the next TM-1 build (Daniel, 2026-11-30), and that build may use tracked masks. If one is built,
  it sets decision 0034's hold.

## Decision
1(a), 2(a), 3(a), 4(a), 5(a) and 6(a), with 6(c) only if time allows after the measure: Claude
Code's recommendations, accepted by Daniel on 2026-11-30.

### As built (2026-11-30)
- **The weights:** `facebook/sam2.1-hiera-large` at revision
  `665f8e2ad61cf5f53d65644ff27c8ee525124610`, five files into
  `C:\mw-gen\models\facebook\sam2.1-hiera-large\`, with `DOWNLOAD.json`; `model.safetensors`
  897,897,416 bytes, SHA-256
  `dc407dce21301fd94abb395c5099b4f2c455fdc8a8f261ac3d0ea6d4cd197230`, matching Hugging Face's listing
  (`docs/setup/generators.md`, "SAM 2 for tracking across a video"). No package installed.
- **The job** (`generators/scripts/sam2_track_job.py`, in the generator's environment): ffmpeg
  decodes the clip upright at 1024 pixels wide, one frame at a time, each named by its pts. A
  first session streams forward from the prompted frame to the span's end; a second starts again
  at the prompted frame and is fed the earlier frames newest first, decoded 2 s at a time. Masks
  for the frames asked for are scaled to the full frame by transformers' own
  `post_process_masks`, then `min_piece` is applied as a cut-out's is. Every frame's share covered
  and the edges it reaches go to `frames.json`; a tile a second to `sheet.png`.
- **Two findings in transformers' streaming mode,** measured on 240 frames:
  - a streamed frame's index defaults to the number of frames the session holds, so dropping old
    frames gave every new frame the same index and changed 236 of 240 masks; the job passes each
    frame's index itself;
  - the model reads back only the prompted frame and the last 16 frames' outputs
    (`num_maskmem` 7, `max_object_pointers_in_encoder` 16 in the weights' `config.json`;
    `_gather_memory_frame_outputs`) and only the current frame's pixels, so the job drops the
    rest after each frame. The masks are identical with and without dropping, and the GPU's peak
    falls from 1.70 to 0.81 GB (8.86 GB on a 1157-frame first try that dropped nothing).
- **The workspace and the command:** `workspace/track.py` (`track_video`, `use_tracked_masks`),
  `generators/sam2_track.py` (`Sam2Config`), `... pipelines.b track`. A track's folder is
  `<run>/tracks/<video>_<NNN>/`, never overwritten, inside the data folder. A mask prompt must be
  the photo's current preview (`workspace.status.current_mask`), so what is carried is what the
  person saw.
- **The MCP tool** `track_video_frames` (31 tools), with `use_for_photos`: the photos named get
  their tracked mask as a `mask` cut-out. **A departure from 6(a), step 3:** not
  `add_video_frame` with `cutout_from_track`. The frames are filed before a track can be made
  from one of them (a mask prompt needs a photo already cut out, and the person reviews the
  picks first, decision 0042's update), so the masks are given to photos already in the run
  [INFERENCE: the order the procedure already has]. `set_photo` with method `mask` does the same
  by hand.
- **6(c) was built after the merge** (Daniel, 2026-11-30: "Let's build it"): "Frame picking",
  below.
- **Tests:** `tests/test_sam2_track.py`, 15 (14 quick: the job's helpers, its ffmpeg reader on the
  test clip, the weights' record, the track folder, its refusals, the masks as cut-outs, the MCP
  tool; 1 GPU: the real job on the test clip, 5.6 s).

### Measured (2026-11-30)
Against Daniel's three touched-up cut-outs of v8's frames (copied with their SHA-256 to
`data/scratch/2026-11-30_sam2-measure/reference_masks/`), IoU on the full 2160 x 3840 frame,
`min_piece` 0.02. Each SAM 2 track ran over the whole 27.7 s clip (1661 frames) in 87-96 s, at
most 0.81 GB of GPU memory. Bold: the prompted frame itself.

| Prompt | 6.788 s (front right) | 13.053 s (front left) | 26.049 s (back left) |
|---|---|---|---|
| SAM 1, v8's boxes and points, no edits (the baseline) | 0.541 | 0.532 | 0.825 |
| SAM 2, v8's box and points on 6.788 s | **0.750** | 0.532 | 0.875 |
| SAM 2, v8's box on 13.053 s | 0.281 | **0.529** | 0.949 |
| SAM 2, v8's box and points on 26.049 s | 0.919 | 0.881 | **0.861** |
| SAM 2, Daniel's mask on 6.788 s | **0.997** | 0.953 | 0.946 |
| SAM 2, Daniel's mask on 13.053 s | 0.941 | **0.997** | 0.941 |
| SAM 2, Daniel's mask on 26.049 s | 0.897 | 0.877 | **0.998** |

- **One finished cut-out serves the other views:** carried from any one of Daniel's masks, the
  other frames score 0.877-0.953 (mean 0.926), where SAM 1 with v8's boxes scored 0.532-0.825.
  For scale, Daniel's own dashboard drawing scored 0.873-0.933 against v3's script-made masks
  (decision 0041) [INFERENCE: two careful cut-outs of one photo differ about this much].
- **A box alone, on the clearest view, beats a box on each view:** v8's box on the back-left
  frame, where the machine stands clear of the room, carried 0.881 and 0.919 to the front
  frames, better than SAM 2 (0.750, 0.529) or SAM 1 (0.541, 0.532) given a box on those frames
  [INFERENCE: what SAM 2 learns of the machine on a clear view is kept in its memory]. A box on
  the front-left frame, where SAM loses the left guard, carried its fault (0.281 at 6.788 s).
- **On the prompted frame,** SAM 2 with a box is not better than SAM 1 by much (0.750 against
  0.541, 0.529 against 0.532, 0.861 against 0.825): the shiny guards are lost by both.
- **What tracking cannot fix** (the sheets, by eye): from 0.5 s to 4.5 s the clip looks at the
  machine past the CAUTION panel at the pendant's side, and the tracked mask keeps the panel; no
  prompted frame showed it. A tracked mask on such a frame needs a remove edit.

### Frame picking (6(c), update of 2026-11-30)
Daniel asked for 6(c) after PR #43's merge ("sounds feasible and it's good it's already saved.
Let's build it"). Built on `feat/video-phase-4c-frame-picking`:
- **What a track now records:** besides the share covered and the edges reached, each row of
  `frames.json` holds `border`, the share of the frame's border (its outer 1%, the band the edges
  were already judged in) that the mask covers. Older tracks lack it and still load.
- **The first rule failed on the TM-1's clip.** The plan's rule ("the whole machine in frame,
  then the largest share") found no frame: the clip is portrait 4K and the TM-1 is wider than
  the frame, so the mask reaches an edge on all 1661 frames of each of the three tracks made from
  Daniel's cut-outs. Ranking by share instead chose close-ups that cut the machine off most.
- **The rule built** (`video/mask_picks.py`): the tracked span is cut into `count` equal windows
  of time (4 by default, the multi-view model's views); each window gives one frame: of its
  sharp frames (at least half the clip's median, decision 0042) whose share is at least 0.02
  (less is a lost track), those within 0.02 of the window's least border, and of them the
  sharpest, then the largest share [INFERENCE: frames this close in border cut off about as
  much]. A pick is at least half a window after the one before. A track without `border` ranks
  by the number of edges reached, then the share. Windows of time stand in for the angle round
  the machine: the clip has no camera pose [INFERENCE: an even walking pace].
- **The tools:** `pick_track_frames` (`workspace/track.py`), the command `... pipelines.b
  pick-frames <run> --video <id> [--track <name>] [--count N] [--start S] [--end S]`, and the MCP
  tool `pick_video_frames` (32 tools). They write `<run>/frames/<video>_picks.png` (overwritten
  freely, as the frame previews are) and add nothing to the request: the agent names the views,
  the person reviews the picks (decision 0042's update), then `add_video_frame` takes each at
  its time with `sharpest_within_s` 0. A frame filed after a track has no mask in it: a second
  track from one of the filed frames gives them their masks.
- **Measured on the three tracks from Daniel's masks** (the 133809 circle, re-run with the
  border; IoU as before, 0.877-0.953 on the frames not prompted; 87-95 s each), four picks each:

  | Track prompted on | 0-6.9 s | 6.9-13.9 s | 13.9-20.8 s | 20.8-27.7 s |
  |---|---|---|---|---|
  | 26.049 s (back left) | 2.473 s | **13.053 s** | 18.051 s | 27.365 s |
  | 6.788 s (front right) | 2.056 s | 6.938 s | 18.568 s | 27.049 s |
  | 13.053 s (front left) | 1.523 s | **13.053 s** | 17.052 s | 27.049 s |

  Bold: a frame Daniel chose for v8. The 6.788 s track's second pick, 6.938 s, is 0.15 s from
  his 6.788 s; with five windows, the 26.049 s track picks 6.805 s. By eye (the sheet of the
  first row): the operator's right side with the caution sign, the front-left corner, the left
  side guard close up, and the back. Across the tracks the picks agree within about 1 s.
- **A coarse measure, said plainly:** the frame a track is prompted on carries the person's own
  cut-out, which ends tight at the frame's edges, so it has the least border within 3 s in each
  track. Daniel's other frames, tracked rather than prompted, had less border than 55% to 95% of
  the frames within 3 s. The border tells a cut-off frame from a whole one; it does not choose a
  view. The picks are proposals, and the person's review stays (decision 0042's update).
- **Tests:** `tests/test_mask_picks.py` (8: the windows, the border slack, lost and blurred
  frames, spacing, old tracks, the span, reading `frames.json`); in `tests/test_sam2_track.py`,
  the border in the job's coverage, the newest or a named track, the sheet, the refusals, and
  the MCP tool.

## Consequences (if the recommendations are taken)
- **Easier:** a person or the agent prompts once per clip instead of per frame; a touched-up
  mask may carry to the other views; every frame gets a mask, which automatic frame picking can
  read later.
- **Harder:** a second model in the generator's environment (898 MB on disk); a track takes a
  GPU, so the API does not run it (decision 0014, as the 3D generator); tracked masks are files
  to keep beside the request, as drawn masks are.
- **Not changed:** the pipeline contract; the generator's settings and fingerprint; SAM 1's
  cut-outs; the request's schema (a tracked mask is a `mask` cut-out).
- **To reverse it:** delete the weights and the track tool; a run fed tracked masks keeps them
  as ordinary drawn masks.
