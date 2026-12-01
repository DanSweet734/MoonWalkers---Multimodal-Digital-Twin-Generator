# 0042 - A video as a source of photos

- **Status:** accepted by Daniel on 2026-11-30 ("Go with your recommendations on all six"), on
  the six choices below as Claude Code proposed them in the video plan's Phase 3 the same day,
  before any code
- **Date:** 2026-11-30
- **Decided by:** team (Daniel)
- **Amends:** decision 0022 (a machine photo may be a frame of a video in the same request) and
  decision 0014 (the dashboard's upload takes a video, if 4(a) is chosen)

## Context
- **The advisors approved video input** (meeting of 2026-11-19, [video plan](../video-plan.md),
  "What the advisors decided"). The plan's first step is route A of the
  [research note](../research/2026-11-18-video-input-options.md): a video becomes frames, and the
  frames go through the photo path that exists (views, cut-outs, Hunyuan3D-2mv, the cut list).
  Daniel chose ffmpeg, called as a program found on the PATH, with no package added (the plan's
  question 5, 2026-11-25), and the TM-1 as the first machine (question 6).
- **What exists:** `InputType.WALKTHROUGH_VIDEO` routes to Pipeline B
  (`orchestrator/router.py`), but Pipeline B refuses any source that is not a machine photo
  ("Pipeline B takes machine photos; got [...] too", `pipelines/b/pipeline.py`, `_photos`). The
  dashboard's upload takes JPEG and PNG only, at most 25 MB each (`api/context.py`,
  `MAX_UPLOAD_BYTES`), read into memory.
- **The footage** (`data/machines/haas-tm1/inputs/videos/`, `SOURCES.md` rows 60-61): two full
  circles, H.264, 3840x2160, portrait (display rotation -90), about 60 fps, variable (133841:
  1805 frames, average 18050000/301263 fps, ffprobe), 250 and 273 MB.
- **Measured on 2026-11-30** (scratch, ffmpeg 9.0.2 `full_build` from gyan.dev, on the clip
  `20261119_133809.mp4`):
  - one frame at a time (`-ss <t> -i <clip> -frames:v 1`) takes 0.3-0.7 s and comes out upright,
    2160x3840. This build's help: "-ss start transcoding at specified time", "-accurate_seek
    enable/disable accurate seeking with -ss", "-autorotate ... automatically insert correct
    rotate filters" (`ffmpeg -h full`);
  - the same frame written three times has the same SHA-256, so a frame can be re-made from the
    video and its time;
  - a 4K frame is 5.1 MB as PNG and 0.78 MB as JPEG (`-q:v 2`);
  - every 6th frame of the 27.7 s clip, decoded to a 960-pixel-wide grey copy and piped out, took
    3.5 s (277 frames): a sharpness scan of a whole circle costs seconds;
  - ffmpeg's `drawtext` filter crashed (segmentation fault, "Fontconfig error: Cannot load default
    config file") without a font file, so a contact sheet cannot label its frames through ffmpeg
    on this machine.
- **The TM-1's circles, seen on a scratch sheet of a frame every 2 s** [INFERENCE, by eye]: the
  front and both front corners show the whole machine; the back aisle is narrow (a wall, a ladder,
  a bucket), so from behind the frames are close and may not hold the whole machine; the CAUTION
  panel still stands at the pendant's side.

## Options considered
1. **Where a frame sits in a run.**
   - (a) **The video is a source of the request, and each chosen frame is a machine photo of its
     own** (a file, its SHA-256), whose `photos` entry also says which video and when:
     `"frame": {"video": "<the video's source id>", "time_s": 12.017, "pts": 1081530,
     "time_base": "1/90000", "asked_s": 12.0}`. The frame's own timestamp (`pts`) names it
     exactly; its number in the clip is not kept, since a seek does not count frames (as built). Pipeline B
     takes the video as a source it cites but never feeds; the generator, cut-outs, keys and the
     scorer see photos, as now. The request is the orchestrator's (`JobRequest`), not the
     contract, so the contract is unchanged (decision 0022, 2(a)).
   - (b) Frames only, the video and time named in each frame's title: nothing to change in
     Pipeline B, but the link from frame to video is free text that nothing checks.
   - (c) No frame files: Pipeline B pulls each frame from the video when it builds. Every tool
     that opens a photo (the cut-out preview, the dashboard's editor, the scorer, the generator
     job) would need ffmpeg.
2. **Where frame files go, and in what format.**
   - (a) **`inputs/frames/<clip>/<clip>_t<seconds, 3 decimals>.png`**, PNG, with a `SOURCES.md`
     row: the video's file and SHA-256, the time and timestamp (pts), the ffmpeg version, and the
     video's own licence note carried over. Lossless, so a frame keeps exactly what the video
     held; 5 MB each. A frame filed once is found again by its bytes, as photos are
     (`workspace/inputs.py`).
   - (b) The same, as JPEG at `-q:v 2`: 0.78 MB, a second lossy step on top of H.264. The
     generator fits each view to 800 pixels anyway (`part_views.fit_photo`), so either serves it
     [INFERENCE].
3. **How frames are chosen.**
   - (a) **Two MCP tools and a command:**
     - `preview_video_frames(run, video, every_s=1.0, start_s, end_s)`: a contact sheet
       (`<run>/frames/<clip>.png`) of frames at that spacing, each tile labelled with its number
       and time (a small digit font drawn in numpy, since `drawtext` fails here), and a table of
       times and sharpness. Sharpness is the variance of the Laplacian on a 960-pixel-wide grey
       copy, as in the research note's update, shown as a share of the clip's median; under half
       the median is flagged as blurred (the note's rough count) [INFERENCE: a relative measure,
       not comparable between clips];
     - `add_video_frame(run, video, time_s, view, use, sharpest_within_s=0.25)`: takes the
       sharpest frame within 0.25 s of the time asked [INFERENCE: at a walking pace the view
       moves little in a quarter second], files it, and adds it as a machine photo with its view
       and use. The record keeps the time asked and the time taken;
     - `... pipelines.b frames <video> [--every 1.0]` writes the same sheet from the command
       line.
   - (b) One tool that picks the views itself (from the sheet's sharpness and an estimate of the
     camera's angle): no source or tool here estimates the angle round the machine without a
     reconstruction (route C), so the view would be a guess.
   - (c) Frames at fixed times only, with no sharpness: the plan's measure counts frames skipped
     for blur, which needs the figure.
4. **A video in the dashboard.**
   - (a) **The upload takes an MP4 or MOV as well as photos:** streamed to
     `inputs/videos/` (not read into memory), at most 1 GB a file [INFERENCE: the longest clip of
     2026-11-19 is 38.8 s and about 350 MB], checked by its first bytes (`ftyp`), with a
     `SOURCES.md` row. The job waits for the agent, which picks the frames. The job page shows
     each frame's video and time beside it. The API never runs ffmpeg.
   - (b) No dashboard change this phase: videos are filed by hand (as on 2026-11-25) and added
     with `add_input`; frames show in the job's page once added, as photos do.
   - (c) A frame picker in the dashboard (scrub, pick, name the view): the most use to a person,
     and the most work; Phase 4 at the earliest.
5. **Finding ffmpeg.**
   - (a) **`MOONWALKERS_FFMPEG` if set, else `ffmpeg` and `ffprobe` on the PATH**
     (`shutil.which`), with an error that says how to get it (`winget install Gyan.FFmpeg` on
     Windows; Homebrew on macOS for Ava, not tried). The version line is recorded with every
     frame. Tests: the pure parts (the Laplacian, the sheet's layout and digits, the frame
     record) run everywhere; the ffmpeg parts make a tiny clip with ffmpeg's own test source,
     portrait-rotated, and skip without ffmpeg.
   - (b) PATH only: the same, without a way to point at a second build.
6. **The TM-1 from video (`haas/tm1@v7`).**
   - **Views:** (a) **four corners**, as the plan says, from whichever circle shows each corner
     whole and sharp, the chest-height one first [INFERENCE: closer to the height of the photos
     v3 and v6 were built from]; if no back corner holds the whole machine, three corners as v3
     had, and the reason recorded. (b) Four sides (front, back, both operator sides): a video
     gives any angle, but the back side square on is the narrowest place in the aisle.
   - **Cut-outs:** (a) **Claude Code sets SAM boxes, points and edits by script and shows the
     sheet; Daniel touches them up in the dashboard's "Edit the cut-out" if he wants**, before
     generating. (b) Daniel draws all four in the dashboard from the start (about 3-4 minutes
     for three, Phase 1). (c) SAM alone, as v4 had: v4 was rejected for its mesh.
   - **The rest:** built by the chat's script route (`compose_v7.py`), dry-run first, decision
     0034's hold (100000, 632.5), joints and programs from v6's cited facts, stand-ins re-placed
     on the new mesh. Daniel's Isaac Sim check, levels 1-3.
   - **The measure** (the plan): the scorecard beside v3, v5 and v6. The photo match on the
     photos of 2026-11-05 needs the scorer to fit a twin to another run's prepared photos
     (Phase 2's tool gap 8): a `--photos <run>` option on `... pipelines.b.score`, built in this
     phase. The back's shape is compared with the back photos of 2026-11-19 (`133737`,
     `133756`) cut out in a scratch run. And the count of blurred frames passed over for each
     chosen view.

## Decision
1(a), 2(a), 3(a), 4(a), 5(a) and 6(a), with cut-outs 6(a): Claude Code's recommendations,
accepted by Daniel on 2026-11-30.

### As built (2026-11-30)
- **`moonwalkers.video`:** `ffmpeg.py` finds ffmpeg and ffprobe (`MOONWALKERS_FFMPEG`, else the
  PATH), probes a clip (its upright size and time base), decodes every frame to a grey copy
  960 pixels wide with `showinfo` logging each frame's timestamp, and takes one frame by
  `select=eq(pts,N)` after seeking a second before it, with `-copyts` (the bytes match a frame
  taken without seeking). `frames.py` holds the sharpness and the picking; `sheet.py` the contact
  sheet and its bitmap font. On the TM-1's 27.7 s clip: 1661 frames scanned and a sheet of 28
  in 26 s; 14.0% of all its frames under half the median (the research note counted 10.8% of
  every 15th frame).
- **The request:** `InputPhoto.frame` (`VideoFrame`: `video`, `time_s`, `pts`, `time_base`,
  `asked_s`), written only when set, so other photos are written as before. `JobRequest` refuses
  a frame whose video is not a `walkthrough_video` source of the same request. `set_photo` keeps
  a photo's frame when it changes the view, use or cut-out.
- **Pipeline B** takes `walkthrough_video` sources beside the photos: checked by SHA-256, listed in
  the result's sources and its `input_types`, cited by each part made from a frame ("frame at
  12.017 s"), and named with every frame in an issue for the reviewer. The generator record keeps
  each fed frame's entry; the mesh's key is unchanged (the frames' SHA-256).
- **Filing:** `workspace/video.py` (`preview_video_frames`, `add_video_frame`); the run's sheet and
  scan in `<run>/frames/`; the frame under `inputs/frames/<clip>/<clip>_t012.017s.png`; its row in
  a section "Frames taken from videos (decision 0042)" at the end of `SOURCES.md`. A dashboard
  upload's row now goes above that section, not into it. A frame the run's photos cannot take
  (decision 0022's rules) is refused before ffmpeg runs.
- **The MCP server** has 30 tools: `preview_video_frames` and `add_video_frame`; `add_input` takes
  a video (`walkthrough_video`, checked by its `ftyp` box). The command line: `... pipelines.b
  frames <video> --out <folder>`.
- **The API and dashboard:** `POST /api/jobs` takes `video` files with a `video_origin` each,
  streamed to `inputs/videos/` (at most 1 GB, 413 above; 415 for a file that is not MP4 or MOV),
  with or without photos; a job with a video and no photo waits for the agent ("Waiting for the
  agent to take frames from the video"). The job page lists the videos, and each photo taken
  from one says "Frame at 12.017 s of src-video-...". The SHA-256 of an input is now read in
  pieces, not whole into memory.
- **The scorer:** `--photos <other run>` fits the twin to that run's fed photos, searched for
  around that run's turn (`yaw_deg`).
- **The TM-1 from video (6(a)):** `haas/tm1@v7` (run `2026-11-30_run-002`) and `haas/tm1@v8`
  (`2026-11-30_run-003`), from four corner frames of the two circles, three fed and one evidence;
  set up by `data/machines/haas-tm1/part_cutting/2026-11-30_spec/compose_v7.py` and
  `compose_v8.py`, each dry-run first, decision 0034's hold. Two departures from 6(a), each
  recorded in its run: `yaw_deg` 0, not the corner grid's 45 (the frames were not taken at 45
  degrees; the mesh's front plane is square at 0), and scale by the cited 64 in depth, not the
  table's length (the portrait frames cut off the table's ends). v7's cut-outs were SAM with
  edits set by script; v8's are Daniel's touch-ups of them, in the job's page. v8 adds labelled
  stand-ins for what the frames could not give: the side guards and the pendant (Daniel's choice,
  2026-11-30). Both reached levels 1-3 (Daniel's checks, 2026-11-30); the scores are in the video
  plan, Phase 3.

### Update, 2026-11-30: the person reviews the frame picks
- **Daniel's call:** "Picking frames automatically would be best but we can also prompt the user
  for review just like how we should prompt them if they wish to cut out the photos." The v7
  and v8 frames often did not hold the whole machine (Daniel, 2026-11-30: "Most of then don't
  include the machine full machine in the shot", as typed).
- **What changes:** the agent procedure (step 2, item 3, "A video"): after `preview_video_frames`
  the agent names its pick for each view (time, tile, what it saw) and asks the person to
  confirm, give other times, or skip the review, before `add_video_frame`. No tool changes:
  the sheet and the picks are what the person reviews.
- **Picking frames automatically** stays open [INFERENCE: the cut-out's fill and whether it
  touches the frame's edges, then sharpness, then spacing]; the video plan's hand-off.

## Consequences
- **A frame is a photo everywhere after it is filed:** cut-outs (decisions 0029, 0041), the
  generator's slots and keys (0022), the scorer and the dashboard need nothing new to read it.
- **Every frame can be traced and re-made:** its video's SHA-256, its time and timestamp (pts),
  and the ffmpeg version; the same build gives the same bytes (measured).
- **ffmpeg becomes a tool the platform calls,** as the generator is: on Daniel's machine now,
  and an optional step in the teammates' setup guide, needed only for video.
- **Frames cost space:** about 5 MB each in `data/` (gitignored), a handful per run.
- **Reversing it:** drop the `frame` entry and the two tools; frames already filed stay valid
  photos.
