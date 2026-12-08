# 0044 - Showing the person the frames and cut-outs they review

- **Status:** proposed (Claude Code, 2026-12-07), for Daniel's review with the fix's pull request
- **Date:** 2026-12-07
- **Decided by:** team (Daniel), within the plan the advisors accepted on 2026-12-03
- **Amends:** decision 0014 (what the dashboard's job page shows), decision 0042 (the person
  reviews the agent's frame picks) and decision 0041 (a cut-out's preview)

## Context
- **In the agent's first build from video** (`haas/tm1@v10`, run `2026-12-02_run-001`), the agent
  asked Daniel to review its frame picks. The image it named was a file on its side, and the
  dashboard showed no frames, so he followed its recommendation without seeing them. He never
  saw a cut-out either. These are tool gaps 1 and 2 in `docs/video-plan.md`, "The agent's build
  from the higher circle (2026-12-02)".
- **The advisors accepted the fix on 2026-12-03:** the first of three fixes for the last two
  weeks (the video plan, "The advisors' answers").
- **What exists:**
  - the run folder already holds every sheet the agent looked at: `frames/<video>.png` (the
    contact sheet), `frames/<video>_picks.png` (`pick_video_frames`), `tracks/<video>_<NNN>/sheet.png`
    (`track_video_frames`, with `track.json`) and `cutouts/sheet.png` (`preview_cutouts`);
  - the API already serves those files (`api/files.py`);
  - each photo already carries its last preview's mask (`JobPhoto.mask`), but only the cut-out
    editor drew it;
  - a several-part spec's previews (`preview_parts/parts.png`, `cuts.png`,
    `on_<slot>_photo.png`) were not listed under the job's images either.
- **A question in Claude Code cannot carry an image.** So the page the person already has open,
  the job's page, is where the images go.

## Options considered
1. **List the sheets under the job's Images.** This is the least code, but the sheets would come
   after the photos and the reading notes, with no word on what to check or when each was
   written. The agent overwrites them as it works, so a stale image could be cached.
2. **A "For your review" section on the job's page, and the cut-out on each photo's card**
   (chosen):
   - the API lists the sheets with their kind, video, a line on how a track was prompted, and
     when each file was last written (`JobDetail.review`);
   - the page groups them by video, says what to check on each, and fetches a rewritten sheet
     again (its URL carries the time);
   - each photo the last preview showed is drawn with what its cut-out leaves out greyed, the
     grey the generator's own sheet uses.
3. **The agent sends images somewhere else** (an artifact page, a file it opens). This is
   outside the platform: the dashboard is where people review (decision 0014).

## Decision
Option 2. The API stays read-only here: it never runs ffmpeg, SAM 2 or the generator for this.
The job's page lists the review sheets above its photos, and the photo cards show their
cut-outs. The part previews join the job's images.

Still to come, as updates of this decision:
- the agent's procedure tells the person to look at the job's page, "For your review", whenever
  it asks about frames or cut-outs;
- it always shows the person the cut-outs before generating (the third fix).

## Consequences
- A person reviewing the agent's picks or cut-outs sees what it saw, with when it was made, on
  the page the dashboard already follows every 2 s while the job is open.
- The page grows with every track (one sheet each, the newest first). v10's run has two.
- The cut-out on a photo's card is the last preview's mask. When the cut-out has changed since,
  the card says so; the editor stays the place to change it.
- Reversing it means removing `review` from `JobDetail` (an optional field, so old clients
  keep working) and the section from the page.
