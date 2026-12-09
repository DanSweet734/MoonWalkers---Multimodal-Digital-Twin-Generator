# Running the API and the dashboard (Phase 5)

The dashboard is a web page for people: upload machine photos (one, or several with where each was
taken, decision 0022) or walkthrough videos (decision 0042), follow the job, draw a cut-out,
review the agent's frames and cut-outs, and look at a twin with its sources and reviews. The API behind it (`moonwalkers.api`, decision 0014) works on the
same `data/` folder as the agent's MCP server. Both run only on this computer.

Prerequisites: the backend synced (`uv sync` in `backend/`) and the dashboard's packages installed
(`npm ci` in `dashboard/`), as in `docs/setup/windows-dev-setup.md`.

## 1. Start it
**One server, the usual way.** Build the dashboard once, then let the API serve it:
```
cd dashboard
npm run build
cd ../backend
uv run python -m moonwalkers.api
```
Open http://127.0.0.1:8000/. The API's own documentation is at http://127.0.0.1:8000/api/docs.
Stop it with Ctrl+C.

**While changing the dashboard's code,** run two terminals:
```
# terminal 1, in backend/
uv run python -m moonwalkers.api
# terminal 2, in dashboard/
npm run dev
```
Open http://localhost:5173/. Vite reloads the page on every change and forwards `/api` to port 8000.

Options for `python -m moonwalkers.api`:
- `--data <folder>`: another data folder, for example a scratch copy (section 3). The default is
  the one the MCP server uses: `MOONWALKERS_DATA_DIR`, else the repository's `data/`.
- `--port <n>`: another port. The development server always forwards to 8000.
- Set `MOONWALKERS_GEN_ROOT` (`$env:MOONWALKERS_GEN_ROOT = "C:\mw-gen"` in PowerShell) before
  starting it so a job's page can preview a drawn cut-out (section 3b). The API runs only the
  cut-out step in the generator's environment (seconds), never the 3D model (decision 0041).

The API never listens beyond 127.0.0.1 and has no login. Don't expose it on a network: the input
documents are copyrighted and kept for internal research only (`data/README.md`).

## 2. What to check (read-only, on the real data)
1. **The top bar** shows how many twin versions and open jobs there are, and the data folder.
2. **Jobs:** every run folder with a request, newest first. For example, HA5C
   `2026-10-18_run-001` is Built `haas/ha5c@v3`, and the two from 2026-10-17 built v2 and v1. Open
   `2026-10-18_run-001`:
   - all six steps ticked, most with a detail, such as "hunyuan3d-2 2.0.2 in 46.8 s";
   - the photo, the agent's reading notes with quotes, the images (generator input, mesh views,
     previews) and the files.
3. **Twins:** each machine with its versions and review status, and which version a request
   reuses. Open `haas/ha5c` v3:
   - the facts, each with its source, page and quote;
   - the parts with their sizes, the joint (top speed "5.7596 rad/s (330 °/s)"), the scale, the
     control behaviours and the issues;
   - the sources table, where the two PDFs have a "saved copy" link that opens the local PDF;
   - the USD link downloads `twin.usdc`.
4. **Sources:** the HA5C drawing and manual each listed once, cited by v1, v2 and v3.
5. **Narrow window:** the page stays readable at phone width, and tables scroll sideways.

## 3. Trying uploads and reviews on a scratch copy
Uploads and reviews are permanent records (run folders and the knowledge base are never edited,
`data/README.md`). To try them without adding records to the real data, use a copy. In PowerShell,
from the repository:
```
Copy-Item data "$env:TEMP\mw-data-try" -Recurse
cd backend
uv run python -m moonwalkers.api --data "$env:TEMP\mw-data-try"
```
Then, in the dashboard:
1. **Reuse.** Start a job: manufacturer `Haas`, model `HA5C`, the photo
   `data/machines/haas-ha5c/inputs/photos/haas-uk_HA5C_2011.original.jpg`, and where it came from.
   Leave "new version" unticked. The job opens as **Reused `haas/ha5c@v3`**, with the message
   "Found an existing twin (v3, needs review) for haas/ha5c; reused it.". This is the PoC's reuse
   criterion, from the dashboard. "Download the twin (USD)" gives the reused twin's file.
2. **A job for the agent.** Do the same with "Build a new version" ticked. The job shows **Waiting
   for the agent** and a prompt to copy. (Building it would need Claude Code with its MCP server on
   the same copy, through `MOONWALKERS_DATA_DIR`; that is not needed for this check.)
3. **A review.** Open v3, choose Reject, give a name and a reason, and record it. The badge turns
   to "Rejected", and the twins page now says a request reuses v2. Start another job like step 1:
   it reuses v2 and says "Newer versions were not reused: v3 (rejected)."
4. **Approved first.** Approve v1. The twins page now says a request reuses v1, the newest
   approved version, even though v2 is newer: an unreviewed version never replaces an approved
   one.
5. **Refusals.** Try uploading a PDF (pick "All files" in the file dialog): "the photo must be a
   JPEG or PNG image".
6. **Several photos (decision 0022).** Start a job: manufacturer `Grizzly`, model `T33901`.
   Choose three files from `data/machines/grizzly-t33901/inputs/photos/`:
   `front_operator_left.jpeg`, `front_operator_right.png` and `table_top.png`. Then choose again,
   in `photos/manual/`, `manual_p05_studio_front-operator-left.jpg`.
   - **Each pick adds to the photos chosen** (the lab's machines plan, tool gap 6), and the label
     says how many are chosen. Pick `front_operator_left.jpeg` once more: the form says it is
     already chosen and leaves it out. Each photo has a "Remove" link.
   - One row per photo appears, with a preview and a sketch of where to stand. Until each photo
     has a view, the form says "With several photos, say where you stood for each one." and
     "Start job" stays disabled.
   - Choose the views: front-left corner, front-right corner, a close-up, and front-left corner
     again. The form says two photos are both "Front-left corner (your left)": set the manual's
     one to "Kept as evidence".
   - Give the first photo its origin and use "Use this origin for every photo", then correct the
     others. The form now says the 3D model "sees the front, right and left of the machine. It
     guesses the back".
   - Start the job. Its page lists **Photos (4)**: the two corners "Used to make the 3D model",
     the other two "Kept as evidence", and the first step says "4 photos added".

   - **No copies:** these photos are already in the machine's photo folders, so the job's sources
     point to them, `photos/manual/` included, and `inputs/SOURCES.md` gains no line.

   Checked this way on 2026-10-24, and again with the picks and the removal on 2026-11-09, each
   time with a script driving headless Edge on a scratch data folder (worklogs of those days).

Delete the copy afterwards: `Remove-Item "$env:TEMP\mw-data-try" -Recurse`.

## 3b. Drawing a cut-out (decision 0041)
Before a job's mesh is generated, each photo that feeds the generator has **Edit the cut-out** in
its job's photo list. The editor shows the photo; once previewed, what is cut away is dimmed.
- **Method:** "Automatic removal, with edits" (the default, needs an edit), "SAM, with a box and
  points", "Automatic removal inside a box", or "A mask drawn outside the tools".
- **Tools:** drag a box around the machine; click points to keep or leave out (SAM); click the
  corners of a region to add or cut away, closing it by clicking the first corner, double-clicking
  or pressing Enter; click along a cable or hose to add a line (or cut one away), with its width.
  Escape drops the shape being drawn, Ctrl+Z undoes. Adds are solid outlines, cuts dashed; a later
  edit wins where two overlap.
- **Save** writes the photo's `cutout` into `request.json`. **Save and preview** also cuts every
  fed photo out as the generator will (about 6 to 16 s for three photos) and shows the result; a
  photo's line says "changed since its preview" once its cut-out changes. Without
  `MOONWALKERS_GEN_ROOT` the preview answers with the command to run instead.
- Once the run has generated its mesh, the cut-outs are read-only: start a new run to change them.

**Phase 1's check (Daniel):** a scratch data folder holds a TM-1 job with `haas/tm1@v3`'s three
fed photos and their views, and no cut-outs (made on 2026-11-25; nothing in the real data
changes):
```
cd backend
$env:MOONWALKERS_GEN_ROOT = "C:\mw-gen"
uv run python -m moonwalkers.api --data ../data/scratch/2026-11-25_cutout-tool-check
```
Open http://127.0.0.1:8000/, the job `haas-tm1`, `2026-11-25_run-001`, and draw each photo's
cut-out until it holds the machine and nothing in front of it. Note the time it takes. Then
compare the three with v3's masks, drawn by script on 2026-11-11:
```
uv run python -m moonwalkers.pipelines.b cutouts ../data/scratch/2026-11-25_cutout-tool-check/machines/haas-tm1/runs/2026-11-25_run-001 --data ../data/scratch/2026-11-25_cutout-tool-check --compare ../data/machines/haas-tm1/runs/2026-11-11_run-003/masks
```
It prints each photo's IoU against v3's mask (no target in this phase, the plan says).

## 3c. Reviewing the agent's frames and cut-outs (decision 0044)
When the agent asks about its frame picks or cut-outs, open the job's page:
- **For your review**, above the photos, holds what the agent made before generating, grouped
  by video:
  - the video's contact sheet (every few frames, with each frame's time and sharpness);
  - the frames it proposes (`pick_video_frames`);
  - each track (`track_video_frames`), the newest first, with how it was prompted;
  - then the cut-out sheet, each photo as the 3D generator gets it.

  Each shows when it was made and opens full size. The page fetches a sheet again when the
  agent rewrites it.
- **Frames the agent proposes** (from `pick_video_frames`) come first under their video, one card
  each, numbered as the agent names them in its question (#1, #2 ...), with the frame's time and
  how much of the machine is in frame. A frame taken as a photo is outlined and marked "✓ Taken
  as a photo"; the others say "Not taken".
- **Photos:** each photo the last cut-out preview showed is drawn with what the cut-out leaves
  out greyed, so a wrong cut-out shows at a glance; "Edit the cut-out" changes it.
- The agent's tools give it this page's address (`review_page`), and it sends you here whenever
  it asks about frames or cut-outs; it always asks about the cut-outs before generating.
- Tried on 2026-12-07 on the real `haas-tm1/2026-12-02_run-001` (`haas/tm1@v10`): the frame
  sheet, two tracks and the cut-out sheet listed, and the three fed frames greyed outside the
  machine (headless Edge).

## 4. Real reviews
A review on the real data is a real decision, kept with the twin version (decision 0015). Reviews
are added, never edited: a later review of the same version decides from then on.
- **Approving never locks a twin.** A new version can still be built. It starts as "Needs review",
  and requests keep reusing the approved version until the new one is approved too.
- **Approving an older version changes reuse.** For example, approving HA5C v2 (Daniel's Isaac Sim
  check, level 2) while v3 is unreviewed makes requests reuse v2 instead of v3.
- **Candidates checked in Isaac Sim:** HA5C v2 and TH240 v1, both level 2 (their `RUN.md` files),
  and HA5C v3, level 3 through its Example #5 program file (that folder's `PROGRAM.md`).

## 5. Report back
For the worklog: what you checked in section 2 and 3, the browser and its version, anything that
looked wrong (with a screenshot if you can), and whether the look fits the monochrome wireframe.
