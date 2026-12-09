# MoonWalkers Multimodal Agentic Digital Twin Generation Platform

CSUN capstone team (Daniel Sweet, Ava Harken, Sarkis Nazaryan, Shankar Kiran Ragavender) building a
platform where an AI agent turns machine information (photos, video, nameplates, brochures, drawings,
catalogs) into **functional digital twins** exported as OpenUSD (`.usd`) for NVIDIA Omniverse / Isaac Sim.
"Functional" = moving parts (joints) **and** control logic, confirmed by our advisors (Dr. Bingbing Li,
Dr. Thomas Lu). Full background: `docs/research/project-context.md` (read sections as needed, don't load it all).

## Current phase: the video plan's last two weeks (from 2026-12-07; branch `feat/video-plan-final-fixes`)
**The advisors (meeting of 2026-12-03): the proposed plan is accepted.** In order: the three fixes
(frames and cut-outs shown in the dashboard for review, a large-uneven-patch warning, the agent
always shows the person its cut-outs), a third agent run from video (Daniel's new landscape
footage of the TM-1; filming instructions in `docs/video-plan.md`, "Filming the TM-1 again"),
then the final report before about 2026-12-17. **The lab's answers are shelved** (no response:
the iRC program, Settings 78 and 30, the jogs). PR #46 merged on Daniel's word (2026-12-07),
after checking Ava's PR #47 on main (no effect on ours; her lint and undeclared imports are hers).
**Fix 1 is built** (decision 0044): the job's page shows "For your review" (each
video's frame sheet, picks and tracks, then the cut-out sheet, from `JobDetail.review`) and
greys what each photo's cut-out leaves out; tried on v10's run. **Fix 3 is built** (0044 accepted
by Daniel 2026-12-08, with its update): each proposed frame shown on its own card, marked when
taken as a photo (his request); `review_page` in four tools' answers; the procedure always shows
the person the cut-outs before generating. Daniel restarted the MCP server (2026-12-08) and agreed
to leave out a gate on `generate_geometry`: the third run shows whether the agent follows the new
instructions. **Fix 2 is built** (decision 0045, accepted by Daniel 2026-12-08): `spec_warnings.patch_warnings` warns
when a patch's fan is over 5% of the twin's largest extent squared (approved twins at most 3.7%;
v4 25%, v10 9-36%; fires on v4 and v10 only). Daniel restarted `/mcp` after it
(2026-12-08). **Before the third run** (Daniel's word, 2026-12-08; the video plan,
"Before the third run"): the Isaac Sim scripts' stale callback id fixed, tool gaps 7 (a stale
patch no longer stops `preview_twin`) and 6 (box tracks) closed; restart `/mcp` again (done). **The final report is drafted** (`docs/final-report.md`, 2026-12-08,
the whole semester, with section 6, the third run), for Daniel's review. **Tool gaps 5 and 10
are closed** (2026-12-08; decisions 0022 and 0024, updates, accepted by Daniel the same day):
`inspect_geometry`'s `plan_deg` (the turn from the outline seen from above) and
`set_scale_length`'s `span`; `/mcp` restarted (done). **The third agent run is done:
`haas/tm1@v11`, approved by Daniel** (run `2026-12-08_run-001`, transcript `5e19aa62`, his screen
recording in the run's `screen-recording/`): from his landscape walkthrough
(`inputs/videos/20261208_tm1_0.6x_best-run_4k60.mp4`; 30 close-ups `inputs/photos/20261208_*`),
49.1 min to `submit_twin`, 114 MCP calls to 27 tools, no held-back file; it sent him to the job's
page for the frames and the cut-outs before generating (he drew the hose's arc); scale by the
cited 90 in width (his choice); dry run clean, no spec warnings. Levels 1-3 (tip 0.014 mm);
"Smoother mesh, good detail. Missing back of left side guard". Known: the table clips both
guards at X's ends; its spindle axis +z turns the wrong way for M03 (v3, v10 too); seven tool
gaps (the video plan, "The third agent run (2026-12-08)"; final report, section 6). The
recording's 7-minute cut is in `screen-recording/`; the advisors' page for Thursday 2026-12-10:
https://claude.ai/artifact/SsUceJmZJEfpMW5NFQUp2E. Next: the branch's PR (merge on Daniel's
word), then the advisors' answers and the final report before about 2026-12-17.
**`haas/tm1@v10`, the agent's first build from video, is done and rejected** (branch
`feat/tm1-v10-agent-video-build`; run `2026-12-02_run-001`, transcript `015f102b`; the higher
circle `20261119_133841.mp4`): 45.5 min to `submit_twin`, 101 MCP calls to 25 tools, no held-back
file, decision 0034's hold (the procedure now states it, step 5b item 3), validators clean.
Daniel's Isaac Sim check: levels 1-3 for the joints and O40001 (tip 0.014 mm cutting);
**rejected** ("Mesh is noticeably weaker than previous versions"): a patch across the column's
front hangs in the work area, a tall narrow mesh from close frames, plainer stand-ins; IoU on
v3's photos 0.756, 0.751, 0.804. Daniel reviewed the frame picks without seeing them and was
never shown a cut-out. Eleven tool gaps: `docs/video-plan.md`, "The agent's build from the
higher circle (2026-12-02)". The advisors' page: https://claude.ai/artifact/TPQkoEC8sBVrwEX4RcRnME.
**`haas/tm1@v9` is done: levels 1-3 met (Daniel's Isaac Sim check), approved by Daniel in the dashboard ("Best one yet for video and image inputs"), so requests reuse it; PR #45 merged on his word (2026-11-30)** (branch
`feat/tm1-v9-carousel-shield`; run `2026-11-30_run-004`, `part_cutting/2026-11-30_spec/
compose_v9.py`; his word: "let's go your recommendation"): v8 with only the carousel's shield
fixed. v8's generated drum is kept on the frame by a first cut (radius 0.188 about (0.245,
-0.18), z 0.05-0.20), only the disc and holders under it are removed, its lower edge is patched
(11 holes), and the 10-pocket stand-in hangs from its rim (z 0.05). v8's mesh copied; decision
0034's hold; dry run and the real build clean in both validators. Check steps: the run's
`RUN.md`, "For Daniel's check". The tracked cut-outs' trial (his word: "after v9") is done, in
`data/scratch/2026-11-30_tracked-trial/`: one of his cut-outs carried by SAM 2 to the other two
frames gave meshes matching v3's photos at mean IoU 0.763-0.775, v8's mesh 0.754 (one
generation each; the video plan, "The tracked cut-outs' trial"). Daniel: the next TM-1 build
from fresh frames uses tracked cut-outs. v9's check: at rest the head holds at -0.0135 mm;
O40001's tip within 0.014 mm of the path while cutting (the run's `RUN.md`).
**Frame picking from a track (0043's 6(c)) is done** (PR #44 merged on Daniel's word,
2026-11-30): tracks record each frame's border share; `... pipelines.b pick-frames` and the MCP
tool `pick_video_frames` (32 tools) propose one sharp frame per window of time, least border
first. "The whole machine in frame" never holds on the TM-1's portrait clip; a coarse measure,
so the person's review stays. The record: `docs/video-plan.md`, "Frame picking from a track, and
the next TM-1 build's research".
**Phase 4 (b) is done** (PR #43 merged on Daniel's word, 2026-11-30): decision 0043 accepted by
Daniel before any code ("Take all recommendations"); SAM 2.1 large's weights only (898 MB, his
word), run by the generator environment's transformers 4.57.1 (`docs/setup/generators.md`); `...
pipelines.b track` and the MCP tool `track_video_frames` (`use_for_photos`), tracks in
`<run>/tracks/<video>_<NNN>/`. Measured against his v8 cut-outs: his mask on one frame carries
0.877-0.953 to the other two; SAM 1 alone 0.532-0.825; the CAUTION panel is kept where no
prompted frame showed it. No twin built. The record: `docs/video-plan.md`, "SAM 2 tracking
across a video".
**Phase 3 is done** (PR #42 merged on Daniel's word, 2026-11-30; decision 0042 accepted, with
its update: the agent asks the person to review its frame picks): `moonwalkers.video` (ffmpeg on
the PATH or `MOONWALKERS_FFMPEG`), the MCP tools `preview_video_frames` and `add_video_frame`
(30 tools), videos in `add_input` and the dashboard's upload, frames filed under
`inputs/frames/<clip>/` citing the video and time, the scorer's `--photos <run>`.
**`haas/tm1@v7`** (run `2026-11-30_run-002`): the first twin from video frames, levels 1-3 met
(sides open, a floating guard, no pendant); **approved by Daniel** ("First success of video
input."), so requests reuse it. **`haas/tm1@v8`** (run `2026-11-30_run-003`, `compose_v8.py`):
his touched-up cut-outs, stand-ins for the side guards and pendant, levels 1-3 met (tip
0.014 mm), IoU on v3's photos 0.745, 0.804, 0.793; **rejected** ("Not bad but missing the
carousel shielding": its carousel cut took the generated drum). The shield waits for the next
TM-1 build (Daniel). The runner's stale callback id is fixed (2026-12-08) in folders built from
then on; an older program folder still wants a fresh Isaac Sim session.
**Phase 2 is done** (PR #41 merged on Daniel's word, 2026-11-26): a fresh agent session built
`haas/tm1@v5` (run `2026-11-25_run-001`, transcript `baa5b454`) from the same eight-photo job as
v4 in 54.4 min, 100 MCP calls to 22 tools, no held-back file opened before `submit_twin`; quotes
61 found, 1 on another page, 0 missing; both validators clean; no spec warnings. It corrected the
three cut-outs with `set_photo` edits (IoU 0.841, 0.914, 0.867 against v3's masks). **Daniel's
Isaac Sim check (2026-11-26): levels 1, 2 and 3 met**, but the agent set the arm's hold (10000,
200), not decision 0034's (100000, 632.5): the head rests 0.64 mm low, O40001's tip 0.645 mm off
the path (v3 0.017 mm). On v3's cut-outs its mesh matches the photos about as v3's (0.750, 0.769,
0.830 against 0.751, 0.797, 0.842); the scorer's own IoU uses each run's cut-outs (a gap).
**Daniel approved v5 in the dashboard** (2026-11-26), so requests reuse it. **`haas/tm1@v6`**
(run `2026-11-26_run-001`, `part_cutting/2026-11-26_spec/compose_v6.py`): v5 with decision
0034's hold and nothing else, built by the Phase 2 chat on Daniel's word; validators clean, at
rest headless -0.0135 mm (v5 -0.6445); needs review. **Daniel's Isaac Sim check (2026-11-30):**
the head holds within 0.014 mm; O40001's tip within 0.014 mm of the path while cutting (v3
0.017). The runner's failed first tries (v5's and v6's) are explained: opening a file resets
SimulationManager's callback ids, and a re-run script deregisters a stale id that is now the
other's (fixed 2026-12-08: the scripts keep the stage's id and skip a stale one). The hold check (a spec warning for a soft hold) waits until the roadmap
reaches it (Daniel); every build sets decision 0034's hold until then.
**Phase 1 is done** (PR #40 merged): decision 0041 accepted by Daniel (2026-11-25): ordered edits
(polygons and lines to add or remove) on any cut-out and an `auto` method, drawn in a job's page
("Edit the cut-out", previewed by the API with `MOONWALKERS_GEN_ROOT`) or set by `set_photo`;
`... pipelines.b cutouts <run> --compare <masks>` prints IoU (v3's masks as edits: 0.999, 0.992,
0.997). `pipelines/b/spec_warnings.py` warns in `preview_twin` and `dry_run_twin`
(`spec_warnings`) of a slab under the twin, shards in a replacing stand-in's travel and no size
checks; never changes `clean` (v4: five; v3, VF-3, arm: none). Daniel drew the TM-1's three
corners in "roughly 3 or 4 minutes", IoU 0.879, 0.933, 0.873 against v3's masks. The T33901's
crank becomes an issue in its next version (Daniel). The weekly meeting of 2026-11-26 is cancelled
(Thanksgiving); the advisors' page of the plan comes next week (Daniel). **The advisors (meeting of 2026-11-19):** the cut-out drawing tool,
then a second agent run: yes; video input: approved; the scorecard accepted as is
([decision 0039](docs/decisions/0039-the-scorecard.md)); the VF-3's Settings 78 and 30 and the
+A/+B jog: ask at the next visit; the lab's iRC program for the arm: "sometime next week" (the
week of 2026-11-30). Proposed order: Phase 1 the cut-out tool (decision 0041), Phase 2 the second
agent run (the TM-1), Phase 3 video frames as photos (decision 0042, ffmpeg found on the PATH),
Phase 4 if time allows. The semester ends about 2026-12-17.
**The lab visit of 2026-11-19:** no lab member could meet Daniel (custodial staff only), so
nothing was operated or answered. His 34 photos and 8 videos (4K, ~60 fps) are filed by machine
(`inputs/photos/`, `inputs/videos/`, `SOURCES.md`, SHA-256 checked) on 2026-11-25. They settle:
the VF-3's trunnion is a **TR160** (its plate) and its control the **Classic Haas Control** (its
keys); the TM-1's back is seen. **The arm's files are of the lab's other ReBeL, the 01**
(plate "REBEL-6DOF-01"; `data/machines/igus-rebel6dof01/`), not the twin's 02 (Daniel,
2026-11-25). The twins are unchanged; what the files settle is noted in the runs' `RUN.md`.
**The lab's machines plan is complete** (PR #35 merged). The record: `docs/lab-machines-report.md`
(section 8.1 now holds the advisors' answers); the advisors' page
https://claude.ai/artifact/3kcdDKCn5AZExqbsF8oJ6B.
Daniel approved `haas/tm1@v3`, `haas/vf3@v1` and `igus/rebel6dof02@v5` in the dashboard
(2026-11-17), so requests reuse them. He **rejected `haas/tm1@v4`** (2026-11-18: "Mesh was broken
in multiple spots, out of place, and holes were present where they shouldn't have been.").
**Phase 8 is done** (2026-11-18; PR #35, merged):
- A fresh agent session built `haas/tm1@v4` (run `2026-11-18_run-001`) from an eight-photo
  dashboard job through the MCP tools, recorded by Daniel: 38.5 min, 88 calls to 20 of the 28
  tools, 51 of 51 checkable quotes found, `dry_run_twin` clean at once. It used SAM alone for
  the cut-outs (no drawn masks), so its mesh matches the photos less than v3's (IoU 0.61-0.77
  against 0.75-0.84), stands on a generated 10 in pedestal (`base_z` unset), and keeps shards
  and holes. **Levels 2 and 3 met** (Daniel's check, 2026-11-18); rejected for its mesh.
  It skipped `set_size_checks`. Ten tool gaps: report, section 8.3.
- Fixed: `mill_export.measure_geometry` puts the tool on the spindle joint's axis when it is
  vertical, not the mean of the nose's lowest face (decision 0035, update, for Daniel's review);
  v3's and the VF-3's programs unchanged; the fixed folder is
  `data/machines/haas-tm1/programs/2026-11-18_haas-o40001-basic-program_v4/`.
- The HA5C v3 and T33901 v11 still build (staged dry runs, clean). `docs/tool-guide.md` says how
  the lab plan's new tools did.
**Phase 7 is done** (PR #34, merged on 2026-11-17 on Daniel's word; decisions 0037 and 0038
accepted by Daniel 2026-11-17; research note `docs/research/2026-11-17-l20-hand-sdk-and-models.md`):
- `igus/rebel6dof02@v5` (run `2026-11-17_run-002`, `compose_v5.py` in
  `part_cutting/2026-11-17_spec/`): the hand as labelled stand-ins on LinkerBot's right L20
  model's frames (the generated hand contradicts the photos; the meshes read for sizes, not
  imported), 21 joints (16 driven, 5 following), 27 moving joints in one articulation; the
  hand's parts pass through each other (the spec's new `collide_apart`). The exporter now writes
  a mimic follower with no speed cap and limits 2° clear of its leader's reach (v4 blew up
  without it). **Level 2 met** (Daniel's check, 2026-11-17): ends within 0.15°.
- `control/linkerhand.py` and `control/hand_export.py`: LinkerBot SDK calls (`set_speed`,
  `finger_move`, `sleep`) as a program, values to angles by the SDK's `mapping.py`, slots bound
  to joints by their cited limits; `... control run linkerhand-l20-test-grasp --twin
  igus/rebel6dof02@v5`. **Level 3 met** (Daniel's check, 2026-11-17): open, fist, open within
  0.86° of the plan; the thumb passes through the fingers (logged; the maker's meshes overlap at
  the fist preset too). Check guide sections 15 and 16.
- Right hand and LinkerBot's model stay [INFERENCE] until the visit list's item 14. The scorer
  compares the arm only; the hand is a second model it does not read (a tool gap).
**Phase 6 is done** (PR #33, merged on 2026-11-17 on Daniel's word; branch
`feat/lab-phase-6-vf3`; decision 0036 accepted by Daniel 2026-11-17). Both Haas mills are at
level 3, as the advisors asked before video. `haas/vf3@v1` (run `2026-11-16_run-001`, spec
by `data/machines/haas-vf3/part_cutting/2026-11-16_spec/compose_spec.py`): the generated
enclosure, scaled by its cited 78.8 in height, with stand-ins inside for the saddle, the table,
the head, the nose and the TR160 trunnion (`a_axis` ±120°, `b_axis` unlimited, 80 °/s). The spec's
`hidden_in_checks` hides the enclosure in check files and program folders, never in `twin.usdc`
(`checks/inside.usdc` is the twin with it hidden). **Level 2 met** (Daniel's check, 2026-11-17):
every limit within 0.01 mm or 0.01°, the head holds within 0.019 mm. A `b_axis` target typed in
Isaac Sim goes a turn at a time (360 from 90 went back to 0). Decision 0036: A and B in the Haas reader (G00 at the top speed, G01 on one rotary axis
at Settings 34 and 79's diameter, simultaneous moves refused as needing G93, M10-M13 logged, an
unlimited joint planned within ±180°), and the stock and path on the platter. Programs
`haas-o40001-basic-program-vf3` and the labelled test `moonwalkers-vf3-test-tilt-and-turn`, in
`data/machines/haas-vf3/programs/2026-11-17_*_v1/`. **Level 3 met for the VF-3** (Daniel's check,
2026-11-17): the tip within 0.021 mm of the path, A and B within 0.004° of the plan; +A's and +B's
directions and homes are stand-ins until the lab's jog (meeting of 2026-11-19 items). The MCP tool
`set_spec_frame` cannot set `hidden_in_checks` yet (a tool gap for Phase 8).
**Phase 5 is done** (PR #32, merged on 2026-11-16 on Daniel's word; branch
`feat/lab-phase-5-mill-programs`): research note
`docs/research/2026-11-16-haas-mill-programs.md` (+X, +Y, +Z, home and the tool tip from the
manuals' pages; X home a stand-in); decision 0035 (accepted by Daniel 2026-11-16): our own
reader of Haas's codes, no library (`control/haas_gcode.py`), program folders by
`control/mill_export.py` with a stand-in tool touched off on the twin, stock and the drawn path;
the runner drives sliding joints and a speed-only spindle; `control compare` measures the tool
tip. Haas's O40001 and O40006 are packaged; their folders are
`data/machines/haas-tm1/programs/2026-11-16_*_v3/`. **Level 3 met for the TM-1** (Daniel's check,
2026-11-16): the tip within 0.017 mm of the path, every block on time within 0.01 s; Z lags up to
1.84 mm along the path while rising at the rapid (the speed cap [INFERENCE], logged).
**Phase 4 is done** (PR #31, merged on 2026-11-11 on Daniel's word; branch `feat/lab-phase-4-tm1`):
sources in `docs/research/2026-11-11-haas-tm1-sources.md` (Y travel 12 in, from Haas's 2002
addendum; today's pages say 16) and `pipelines/b/haas_tm1.reference.json`. `haas/tm1@v3` (run
`2026-11-11_run-003`; spec by `data/machines/haas-tm1/part_cutting/2026-11-11_spec/compose_spec.py`)
is generated from **three** corners (the back right one, hidden by a sign and a stool, pulled the
pendant to the back in a four-corner trial), with the head cut and stand-ins for the saddle, the
table, the spindle nose and the 10-pocket carousel; decision 0034 (accepted by Daniel
2026-11-11). Builds write `checks/slide.usdc` for driven sliding joints; the scorer reads their
ranges in mm; sliding joints now hold with the twin's `hold_drive` (v2's head sank 100 mm without
it). **Level 2 met by v3** (Daniel's check, 2026-11-11): the head holds within 0.014 mm, every
axis reaches both ends within 0.01 mm, the carousel indexes 36 deg. A target stepped by hand
moves an axis up to 224 mm/s, over the cited 84.7 (the stiff hold): programs move the target
along their path (Phase 5's hand-off).
**Phase 3 is done** (PR #30, merged on 2026-11-10 on Daniel's word; branch
`feat/lab-phase-3-rebel-arm-control`): the research note `docs/research/2026-11-10-irc-programs-and-cri.md`;
decision 0033 (accepted by Daniel 2026-11-10 "as is until we know if we get the program from
the lab"): iRC's own XML, read by `control/irc.py` and planned as synchronised
joint moves from the twin's photographed pose, written by `control/arm_export.py`; program and
controls folders now hold and collide as their twin does. The lab shared no program, so a
labelled test program, `rebel-test-joint-moves`, is in
`data/machines/igus-rebel6dof02/programs/2026-11-10_rebel-test-joint-moves_v3/`. **Level 3 met**
(Daniel's Isaac Sim check, 2026-11-10): joints within 0.29° of the plan at 45.00°/s, no
collisions; logged: "some motions cause certain parts of the mesh to move where it shouldn't
have": when joint 2 turns, part of the column comes with it (v3's cut list [INFERENCE]).
**The lab's program for the arm** comes "at a later date", through Dr. Li's assistant (Daniel,
2026-11-16); until then the labelled test program stands as level 3. When it comes, decision
0033 is revisited and the program runs on the twin (the plan, Phase 2's "Waiting, beside this
phase").
The plan was approved on 2026-11-09 (PR #27; Daniel's answers in its "Decided on review").
**Phase 1 is done** (PR #28, merged on 2026-11-09 on Daniel's word):
- **Done in Phase 1:**
  - the photos are filed;
  - Daniel chose SAM for cutting the machine out, with crop boxes and drawn masks as options. The
    per-photo cut-out (decision 0029, accepted), its preview and `set_photo` (tool gap 1) are
    built;
  - tool gaps 2, 4, 5, 6 and 7 are closed (decision 0030, accepted). The MCP server has 28
    tools: `correct_issue`, and `fit_circles` with `within` and a direction; mesh warnings in
    `preview_twin`; `dry_run_twin`. The dashboard's upload adds picks from several folders.
  - Haas's sources are filed: the mill manuals and the Toolroom sheet fetched (its PDFs answer
    scripts), its three web pages saved by Daniel.
- **Phase 2 is done** (PR #29, merged on 2026-11-10 on Daniel's word; branch `feat/lab-phase-2-rebel-arm`):
  - `igus/rebel6dof02@v1` (run `2026-11-09_run-001`): seven parts on six joints, posed as
    photographed; position 0 is that pose and igus's limits are shifted by each joint's angle
    in it (decision 0031, accepted 2026-11-10). Reference facts: `pipelines/b/igus_rebel6dof02.reference.json`.
  - A box-and-cylinder arm (`python -m moonwalkers.usd.primitive_arm <run>`, run
    `moonwalkers-testarm/runs/2026-11-09_run-001`), checked by Daniel on 2026-11-10: every
    joint through its range; the default drive sags 1.1-1.5 degrees, the stiff one 0.06.
  - v1 checked the same day: both ends of every range reached. Its flaws (folds through itself,
    loose bits, extra cable strands, a duplicate thumb) led to decision 0032 (accepted 2026-11-10): a
    per-twin `hold_drive`, `loose_pieces: "remove"` and `self_collision` in the spec.
    `igus/rebel6dof02@v2` (run `2026-11-10_run-001`, set up by
    `part_cutting/2026-11-10_spec/compose_v2.py`) applies them. Daniel's check of v2 was clean
    (it holds; no folding, flying apart or floating dots).
  - `igus/rebel6dof02@v3` (run `2026-11-10_run-002`, `compose_v3.py` there): the strands v2
    left cut by measured boxes, and collisions on in the twin (`self_collision` "on"). Daniel's
    check of v3 (2026-11-10): "in a good spot"; parts no longer pass through each other, and it
    holds within 0.043 degrees. Left for later: a wire or two still attached, and gaps on the
    backs of the joints (likely the cut list's open seams [INFERENCE]).
  - The scorer: `uv run python -m moonwalkers.pipelines.b.score <run> --maker
    src/moonwalkers/pipelines/b/igus_rebel6dof02.score.json [--recording <csv> ...]` writes
    `<run>/score/SCORE.md`.
  - A fed photo is now fitted on a copy of at most 800 pixels (`part_views.fit_photo`): the
    lab's 12-megapixel photos made `dry_run_twin` time out. **Restart the MCP server (`/mcp`)**
    before an agent builds again (it also picks up decision 0032's `set_spec_frame` fields).

The history below is the record of the PoC and the drill-press plan.

- **The PoC is complete.** An agent built a Haas HA5C twin from one photo, and it reached all three
  success levels: a scaled model with cited facts; a spindle joint that rotates; an indexing
  program that drives it. It was presented to the advisors on 2026-10-22, with positive feedback.
  The record is `docs/poc-report.md` (results, decisions 0001-0016, inaccuracies, open questions)
  and `docs/poc-plan.md`. The HA5C remains the reference twin.
- **Next machine, approved by the advisors on 2026-10-22: Grizzly T33901 drill press.** Its goals:
  - several moving parts cut from one model;
  - sliding (prismatic) joints and a chain of joints;
  - motions that move together: the downfeed handles turn as the quill slides;
  - a way to describe a manual machine's control.

  Start from:
  - `docs/poc-report.md`, section 8, the seven decisions it needs;
  - `docs/research/2026-10-19-open-questions-research.md`, section 6, the manual's cited facts.
    The manual is in `data/machines/grizzly-t33901/inputs/`, with Daniel's photos and the
    manual's own in `inputs/photos/` (listed in `inputs/SOURCES.md`).
- **The phase plan:** `docs/drill-press-plan.md`, written and approved on 2026-10-22 (PR #15,
  merged). Daniel's direction: several images per machine and the least guessing, with stand-ins
  (labelled, logged as inaccuracies) allowed on the way.
- **Phase 1 is done** (PR #16, merged on 2026-10-23). A box-and-cylinder drill press
  proves the exporter before any generated mesh: sliding joints, locks, the spring, the depth
  stop, coupled handles. Built and validated on 2026-10-22, with decisions 0017-0019 proposed.
  Daniel checked it in Isaac Sim on 2026-10-23. The mimic coupling and locks by equal limits are
  kept. Three fixes went into run `2026-10-23_run-002`: keep the articulation awake, the rack and
  pinion's sign, and the free table's height. His re-check the same day confirmed all three.
  The fixed joint recorder then made its first recording: the handles track within 1%, and
  the spring returns in 0.83 s. Decisions 0017-0019 are accepted.
- Every twin stays awake by default (PR #17, merged on 2026-10-23; decision 0017).
- **Phase 2 is done** (PR #18, merged on 2026-10-24). Contract v0.2.0 (decision 0020): optional
  `mode`, `adjustable_stop` and `follows` on `Joint`, read by the exporter, shown by the dashboard,
  used by the drill press (run `2026-10-23_run-003`, checked in Isaac Sim by Daniel on
  2026-10-24). Decision 0021: the stubs run only in the tests, `add_input` refuses a document whose
  pipeline is not in, one result per twin carries the geometry, disagreeing facts are listed for
  the reviewer, `python -m moonwalkers.pipelines`, and the owners' guide `docs/pipeline-guide.md`.
  - **Both decisions are accepted by Daniel, with the pipeline owners' review still open:** Daniel
    merged before Ava, Kiran and Sarkis could answer, to start Phase 3. A change they ask for gets
    its own decision record.
  - **Daniel's direction (2026-10-23):** a loosened table drops, as a similar drill press's did
    (decision 0018).
- **Phase 3 is done** (PR #19, merged on 2026-10-24). Decision 0022 (accepted by Daniel): each
  machine photo's view in the operator's words and its use (generator or evidence) live in
  `request.json`; `pipelines/b/photos.py` alone maps them to the generator's slots; one photo
  runs the single-image model, two to four the multi-view model, and corner photos run as a grid
  turned 45°, squared by the spec's `yaw_deg`. The agent's `add_input` and the dashboard's upload
  take several photos. "Grizzly Industrial, Inc." and "Grizzly" give one key, `grizzly/t33901`
  (decision 0009's alias).
  - **Daniel's rule for unknown details (2026-10-24):** a labelled stand-in where the detail is
    visible or needed; left out where it is hidden and unused. So the T33901's belt positions,
    under its closed belt cover, are left out; its twelve speeds are cited.
- **Phase 4 is done** (PR #20, merged on 2026-10-26). Its spike compared four ways to cut the
  T33901 mesh `grizzly-t33901/runs/2026-10-24_run-001` (squared with `--yaw 49.1`) into moving
  parts: `docs/research/2026-10-24-part-cutting-spike.md`, re-run with
  `uv run python -m moonwalkers.pipelines.b.part_spike <out> --t33901 <run>`.
  - **Decision 0023 (accepted by Daniel, 2026-10-26):** an ordered cut list of cited shapes per
    part (`part_cuts`), with each fed photo placed on the mesh by its silhouette
    (`photo_marks.fit_camera`) so a reviewer sees the cuts drawn over it. Nothing was installed.
    Daniel chose to research learned segmenters only (P3-SAM, PartField).
  - **Daniel's answers (2026-10-26):**
    - labelled stand-ins for the chuck (hidden in the guard the generator made solid), and for
      the table and the crank, which the generator got wrong: "We should definitely match it to
      the photos". The column rack too: his "Yes let's merge PR #20" is read as a yes to that
      question as well, to be mentioned in Phase 5's first report;
    - the depth stop's fused ring stays with the head "for now" (replaced by stand-ins in
      Phase 5's v5, on his word);
    - the back stays guessed: no photo of it exists, and there is no T33901 to photograph.
- **Phase 5 is done** (PR #21, merged on 2026-10-28). Pipeline B builds the T33901 as several
  parts on several joints, with labelled stand-ins where the mesh hides or gets wrong a part that
  shows (decisions 0024, 0027 and 0028, accepted).
  - **`grizzly/t33901@v6`** (run `2026-10-28_run-003`; spec
    `part_cutting/2026-10-27_spec/geometry_spec_v5.json`, written by `compose_spec.py` there): 17
    parts (11 stand-ins, among them the balanced downfeed hub and handles, the quill, the depth
    stop's rod, nut and bracket, the table, the chuck), 16 joints (9 fixed), scaled by the cited
    39 in height. Both validators clean. Daniel's Isaac Sim checks of v4 and v5 with recordings:
    level 2. v2 rejected by Daniel; the others are not reviewed, so requests reuse v6.
  - Cut parts' holes are closed by the spec's `patches`; parts fixed to the frame are grey. The
    agent's MCP tools set a several-part spec piece by piece (decision 0028; procedure section
    5b).
  - **Build in a scratch copy of `data/` first** and run both validators before the real build:
    a real build stores a version for good (v2's lesson). Since 2026-11-09 one step does it:
    `... pipelines.b dry-run <run> --reference <file>`, or the MCP tool `dry_run_twin`.
  - Masses stay placeholders: the manual gives only the 108 lb total, and per-part masses need a
    contract change discussed with the pipeline owners first (decision 0024, update). The table
    is locked in every file but `checks/unlocked.usdc`, by design. Daniel's term: "downfeed
    handles". Review PNGs went under `docs/images/` by his exception to rule 5 (2026-10-27,
    review images only).
- **Phase 6 is done** (PR #22, merged on 2026-11-03; decisions 0025 and 0026 accepted by Daniel
  the same day): control logic, level 3, for the drill press and the HA5C.
  - **Daniel's calls (2026-10-30):**
    - work in the proposed order and stop for checks;
    - time a stroke on any benchtop drill press, with stand-ins ready;
    - set the depth stop and its nut where the photos show them (43 mm);
    - live controls in the Property panel;
    - only the drill press is checked in Isaac Sim for now.
  - **Done (2026-10-30):**
    - the research note `docs/research/2026-10-30-control-logic-research.md`;
    - decision 0025: three control behaviours in the T33901's reference file, and one
      controller (`control/isaac_controls.py`) that Isaac Sim runs and `control/manual.py` plans
      with;
    - `grizzly/t33901@v7` (run `2026-10-30_run-001`, spec `geometry_spec_v7.json`), with
      `programs/operator-controls/`.
  - **Daniel's check of v7 (2026-10-31):** the controls work, including the speed list. The quill
    swung about the hand: the stand-in hub's placeholder inertia, reflected through the link, was
    125 times the quill's. He chose option (a): the spring is simulated on the handles' pinion,
    where the T33901 has it (decision 0025, update; `usd/exporter.py`, `springs_on_pinions`).
  - **Level 3 met for the T33901 (Daniel's re-check of `grizzly/t33901@v8`, run
    `2026-10-31_run-001`, 2026-11-02):**
    - the stroke stays within 0.62 mm of the plan, and the quill returns in 0.28 s with no bounce;
    - the return is overdamped, logged in decision 0025;
    - his stroke timing, if he has it, replaces the stand-ins.
  - **The HA5C (decision 0026, 2026-11-02):**
    - the acceleration is a 540 deg/s^2 stand-in, from the manuals' "usually 2X";
    - the CNC relay follows Parameter 1 and the codes;
    - the controller waits for cycle start (a simulated mill, or a tick in the Property panel),
      with a step mode;
    - new v3 program folders under `data/machines/haas-ha5c/programs/2026-11-02_*`. Its Isaac Sim
      check waits until Daniel deems it necessary.
  - **For the stakeholders (2026-11-03, reviewed by Daniel):**
    - `docs/how-a-twin-is-built.md`: eight Mermaid diagrams;
    - `docs/tool-guide.md`: every tool by name, with its purpose, inputs and outputs;
    - both linked from the README.
- **Phase 7 is done** (PR #23, approved by Daniel on 2026-11-04): the plan is complete.
  - **The agent's build:** a fresh Claude Code session built `grizzly/t33901@v9` with its
    controls from a five-photo dashboard job through the MCP tools. 140 of 141 quotes are on their
    pages, and Daniel's Isaac Sim check reached level 3 on 2026-11-04.
  - **v10 and v11:** they fix his three findings in v9's stand-ins (a straight crank, a missing
    table height lock handle, a broken sheet under the table). They were built by the Phase 7
    chat from scripts in `part_cutting/2026-11-04_spec/`, not by the agent, each dry-run first.
    Daniel approved v11 on 2026-11-04, so requests reuse it.
  - **The record:** the plan's report is `docs/drill-press-report.md`: results per level, every
    run, the decisions, the table of inaccuracies and stand-ins, the open questions and the tool
    gaps the agent found. The advisors' page is https://claude.ai/artifact/RttTc4nE7DUYJ6NP2uEziK,
    which Daniel shares for the weekly meeting.
    Logged, not built: the crank passes into the base at the table's lowest setting (an issue for
    the next version), and v10 and v11 carry a stale issue from the agent's notes.
- **Next: the lab's machines** (meeting of 2026-11-05; report, section 7.1). The plan is drafted
  in `docs/lab-machines-plan.md`, below its hand-off, for Daniel's review (2026-11-09).
  - **Found while drafting it:** the hand reads "LINKERBOT", and LinkerBot publishes its own L20
    models; igus's documentation gives the arm's sizes, ranges and zero pose; the VF-3's
    trunnion runs as the mill's own axes [INFERENCE]. Research note, second update.
  - **Daniel photographed three, with nameplates:** a "ReBeL® 6-DoF Cobot with SCHUNK EGP Gripper
    and CobotPump" with a "Realhand L20 Dexterous Robotic Hand" attached, a Haas VF-3 and a Haas
    TM-1. The order is ours to choose. Public sources: `docs/research/2026-11-06-lab-machines.md`.
  - **Daniel's calls (2026-11-09):** all three machines; the order is the arm, the TM-1, the VF-3,
    then the hand; the hand is part of the arm's twin. The photos (2026-11-05, 29 JPEGs) wait in
    `data/machine photos (temp)/` until a plan files them by machine. Their findings are in the
    research note's update: a REBEL-6DOF-02 with no public model of that version, the L20 alone
    on the flange, an open TM-1, and a VF-3 with a Haas trunnion inside. Lab measurements must be
    planned ahead; video is a separate trip.
  - **The repository is public:** keep nameplates' serial numbers in `data/`, out of commits.
  - **Order of work (Daniel, 2026-11-06):** update the record (PR #25, merged 2026-11-09), then a
    setup guide for the teammates (`docs/setup/team-setup.md`), then the machines from photos. Video input for Pipeline B starts once the photo
    results are acceptable.
- **Direction from the advisors** (`docs/poc-report.md`, section 7):
  - build a more complete product before the lab's photos and real-world checks come;
  - get as close to the real machine as the sources allow, and log every inaccuracy;
  - use Claude Code and Anthropic's tools first; compatibility with other agents (Codex) comes
    later;
  - model the HA5C controller's acceleration and mill signals if possible. If not possible,
    record why and bring it back to the stakeholders;
  - **from the meeting of 2026-10-29** (report, section 7.1): an option to carry mass if a client
    requests it; the T33901 was a test machine, so its handle ratio stays a stand-in and its
    guessed back is acceptable for this stage, with that depth kept for a machine we own;
  - **from the meeting of 2026-11-05:** masses are a bonus, not a priority (Dr. Lu); when an agent
    cannot reach a source, the user is prompted, with an option to skip it (Dr. Li,
    `docs/agent-procedure.md`, step 2); the lab has no HA5C, so decision 0026's stand-ins stay;
  - **from the meeting of 2026-11-12** (worklog 2026-11-16): the scorecard accepted, targets
    unchanged, "always shoot for as close as possible"; keep to photos until both Haas mills
    reach level 3, and the order stays (TM-1, VF-3, hand, agent build); the meshes look bumpy
    and less detailed than hoped, so optimising the process and other ways to generate the mesh
    come later; the lab's arm program comes later. **The semester ends about 2026-12-17**;
    meetings stay weekly. Phase 8's machine: the TM-1 (Daniel left it to us).
- **Who owns what.**
  - Pipelines A, C and D belong to their owners (Ava, Kiran, Sarkis). They replace their stubs
    in `pipelines/<a|c|d>/` (`create_pipeline()`) on their own branches. Do not build them, and
    do not change the contract without a decision record.
  - Daniel and Claude Code own Pipeline B and the shared platform: contract, orchestrator,
    knowledge base, exporter, MCP server, API and dashboard.
- **Human review is expected.** Results default to `needs_human_review = true`.
  - People approve or reject a twin version in the dashboard, and reviews are separate
    append-only records.
  - A request reuses the newest approved version, else the newest not rejected.
  - Approving never locks a twin: it can still be rebuilt (decision 0015).
  - The agent never reviews.
- **Work in the phases of the current plan.** Stop at the end of each phase for review.

## Non-negotiable rules
1. **Every fact needs a source.** Spec values, dimensions, version numbers, and tool capabilities must
   cite a URL or file (with a page or quote when possible). Never invent numbers. If unsure, say
   "not confirmed" and ask. Label your own reasoning as `[INFERENCE]` in docs.
2. **Documentation is part of the work.** A task is not done until its docs are updated (see
   "Documentation workflow" below). Methodology matters as much as code.
3. **Ask before installing anything** (pip/uv/npm/winget packages, model weights, system tools).
   Explain what it is, why, its license, and its size first.
4. **Never read, print, or commit secrets.** API keys and tokens live in `.env` (gitignored) or the
   Hugging Face token cache. Use `example.env` for names only (not `.env.example`, which the
   `.env.*` patterns in `.gitignore` and the Claude Code deny rules would catch).
5. **Never commit large or generated files:** test media, model weights, generated meshes and `.usd`
   outputs stay in `data/` (gitignored). Commit only small fixtures under `backend/tests/fixtures/`.
6. **Respect the contract.** Pipelines return `PipelineResult`; only the orchestrator writes to the
   knowledge base. Change the contract only with a decision record and a version bump.

## Architecture (data flow)
Dashboard / AI agent (via MCP) -> Backend API -> Input Router -> Pipeline (A-D) -> `PipelineResult`
-> Agent Orchestrator -> Knowledge Base (store interface) + USD Exporter -> `.usd` -> Isaac Sim.
- **Claude Code is the agent** (decision 0003; the advisors confirmed on 2026-10-22 to use Claude
  Code first): the backend exposes its actions as MCP tools (add source,
  identify machine, check knowledge base, generate geometry, set scale, add joint, export, submit).
  Server: `moonwalkers.mcp`, registered in `.mcp.json` (decision 0013). The agent follows
  `docs/agent-procedure.md`.
- The API (`moonwalkers.api`, FastAPI, decision 0014) serves the dashboard on 127.0.0.1 only. It
  and the MCP server share the data folder through `moonwalkers.workspace` (run folders are the
  jobs). An upload either reuses a stored twin at once or waits for the agent, which finds it with
  the `list_jobs` tool. The API never runs the generator.
- Knowledge base: a simple JSON/SQLite store behind a `KnowledgeBase` interface; Neo4j comes later.
- Contract: `backend/src/moonwalkers/contracts/pipeline_result.py` (Pydantic, SCHEMA_VERSION 0.2.0;
  results that say 0.1.0 stay valid, and may not use 0.2.0's joint fields, decision 0020).
- Units inside the contract are SI (m, rad, s, kg). Convert only at the USD export boundary.

## Repository layout (target)
- `backend/src/moonwalkers/` - Python package: `contracts/`, `pipelines/{a,b,c,d}/`, `orchestrator/`,
  `kb/`, `usd/` (exporter), `generators/` (image-to-3D adapters), `workspace/` (run folders, job
  status, uploads), `control/` (indexing programs), `api/` (FastAPI), `mcp/` (MCP server)
- `backend/tests/` - pytest tests; `backend/tests/fixtures/` - small JSON/image fixtures
- `dashboard/` - React + TypeScript (Vite), barebones
- `data/` - local test data and outputs (gitignored, see `data/README.md`)
- `docs/` - methodology, decisions, worklog, research, setup guides

## Stack and environment
- Windows 11, one NVIDIA GeForce RTX 4090 (24 GB). Prefer cross-platform code (pathlib, no bash-only scripts).
- Python 3.12 managed with `uv`; FastAPI backend; Celery comes in the integration phase, not the PoC.
- OpenUSD via `usd-core` (`pxr`, includes `UsdPhysics`). Joints use standard UsdPhysics schemas:
  `ArticulationRootAPI`, `RevoluteJoint`, `DriveAPI`; body0 = parent, body1 = child. Export layout
  and rules: decision 0010 (`backend/src/moonwalkers/usd/`).
- Target the most recent Isaac Sim (6.2.0 as of Oct 16, 2026) for manual verification.
- Image-to-3D generators run in their **own** environment and are called as a subprocess through an
  adapter in `generators/`. Primary: Hunyuan3D-2mv (multi-view). Fallback, and what the PoC uses while
  there is one photo: Hunyuan3D-2 single-image (decision 0011). Setup: `docs/setup/generators.md`
  (`C:\mw-gen` on Daniel's machine, found through `MOONWALKERS_GEN_ROOT`).
  **The multi-view model is installed** (2026-10-22). Its image order was checked with the
  repository's example images. `left` is the machine's own left: stand facing the front, walk to
  your right, and take the photo. Manuals name sides the other way round, as the operator sees
  them. Fewer than four views work. Details: `docs/setup/generators.md`, "The multi-view model".
- PDF pages (figures, exploded views) render with pypdfium2, a dev dependency added on
  2026-10-22, and the backend's `write_png`. The Read tool cannot render PDFs here (no poppler).
- Twins stay awake by default: the exporter writes PhysX's `physxArticulation:sleepThreshold = 0`
  on the articulation root (decision 0017). Without it, a slow drive stops once PhysX puts the
  twin to sleep.
- Pipeline B method (decision 0012): a cited `geometry_spec.json` per run folder orients, splits and
  scales the generated mesh. One run folder holds one build, and its outputs are never overwritten.
  Twins with generated meshes are written as binary `.usdc`.
- Dashboard: React + TypeScript with Vite and npm; Oxlint for lint (decision 0007).

## Commands
First-time setup for a teammate (clone, tools, tests, branches): `docs/setup/team-setup.md`.
Daniel's machine, with Isaac Sim and the generators: `docs/setup/windows-dev-setup.md`.

Backend (run from `backend/`):
- Install/sync Python deps: `uv sync` (creates `backend/.venv` from `uv.lock`)
- The platform's version and its module commands: `uv run python -m moonwalkers [--version]`
  (the version a release is tagged with; releases and PR labels: `docs/releasing.md`)
- Tests: `uv run pytest`; without GPU/slow tests: `uv run pytest -m "not gpu and not slow"`;
  the real generator test (needs the generator environment, about 70 s):
  `$env:MOONWALKERS_GEN_ROOT = "C:\mw-gen"; uv run pytest -m gpu`
- Lint and format: `uv run ruff check .` and `uv run ruff format .` (check only: `uv run ruff format --check .`)
- Regenerate the contract JSON Schema after a contract change: `uv run python -m moonwalkers.contracts.json_schema`
- Write the box-and-cylinder test twin (Phase 2 check): `uv run python -m moonwalkers.usd.primitive_twin ../data/machines/moonwalkers-testindexer/runs/<run>`
- Write the box-and-cylinder drill press (drill-press plan, Phase 1; ten check files, `RUN.md` and
  the joint recorder `record_joints.py`): `uv run python -m moonwalkers.usd.primitive_drill_press ../data/machines/moonwalkers-testdrillpress/runs/<run>`.
  Its joints state their behaviour in contract v0.2.0 (mode, adjustable stop, link; decision 0020),
  which the exporter turns into drives, locks and couplings (`contract_settings`). A check adds
  only its scenario: contract changes, `JointSettings` (decisions 0017-0019), `starts` or
  `coupling_method`. Check in Isaac Sim: `docs/setup/isaac-sim-check.md`, section 8 (run-003).
- Build a twin from a photo (Pipeline B): the run folder `../data/machines/<machine>/runs/<run>` holds
  `request.json`. Run `uv run python -m moonwalkers.pipelines.b build <run> --reference <facts.json> --gen-root C:\mw-gen`.
  The first build generates the mesh and stops (exit 2) until `geometry_spec.json` exists. The HA5C's
  facts are in `src/moonwalkers/pipelines/b/haas_ha5c.reference.json`.
- Try a build without storing anything: `uv run python -m moonwalkers.pipelines.b dry-run <run> --reference <facts.json>`
  builds a copy in `data/scratch/<date>_dry-run-<NNN>/` and runs both validators on every file.
- Check how the machine is cut out of each photo before generating (decision 0029):
  `uv run python -m moonwalkers.pipelines.b cutouts <run> --gen-root C:\mw-gen` writes
  `<run>/cutouts/sheet.png` in seconds. A photo's `cutout` in `request.json` (SAM box and points,
  crop box, or drawn mask; fractions of the upright photo) replaces the automatic removal.
- Carry one frame's cut-out through a run's video with SAM 2 (decision 0043): `uv run python -m
  moonwalkers.pipelines.b track <run> --video <source id> --from-photo <source id> --prompt mask
  [--compare <masks>]` (or `--at <s> --box X0 Y0 X1 Y1 [--point X Y keep|leave]`) writes
  `<run>/tracks/<video>_<NNN>/` (a mask per frame photo, `sheet.png`, `track.json`); needs
  `MOONWALKERS_GEN_ROOT`. The MCP tool `track_video_frames` does the same.
  Propose frames from a track (decision 0043, 6(c)): `uv run python -m moonwalkers.pipelines.b
  pick-frames <run> --video <source id> [--track <name>] [--count 4]` writes
  `<run>/frames/<video>_picks.png` and adds nothing; the MCP tool `pick_video_frames`.
- Pipelines A, C and D outside their tests (decision 0021): `uv run python -m moonwalkers.pipelines list`
  shows which are in; `... run D --input-type pdf_catalog <file or URL>... --out <file>` runs one and
  writes its checked result, storing nothing. Stubs run only in the tests (`stub_pipelines()`).
  Owners' guide: `docs/pipeline-guide.md`.
- Inspect a generated mesh, or try a spec without storing anything:
  `uv run python -m moonwalkers.pipelines.b inspect <run> --up +y --front +z`, then
  `... inspect <run> --preview --reference <facts.json>`. If the inspection warns that the tip
  slabs are not the spindle (something else is front-most), add `--circle-x X ...` with x positions
  inside the round moving part, taken from its circle scan (decision 0012, "The fix").
- Indexing programs (control logic, level 3, decision 0016): `uv run python -m moonwalkers.control list`
  (the HA5C manual's examples), `... show <program>`, and `... run <program> --twin haas/ha5c[@vN]`,
  which writes `data/machines/<machine>/programs/<date>_<program>_v<N>/` (open its `PROGRAM.md`).
  A build writes `programs/<behaviour>/` into the run when a control behaviour carries `spec["program"]`.
  An arm's program in igus Robot Control's XML (decision 0033):
  `... run rebel-test-joint-moves --twin igus/rebel6dof02@v3 [--override 50] [--acceleration 0]`;
  `... control compare <recording.csv> <folder>/trajectory.json` measures its recording.
  Check in Isaac Sim: `docs/setup/isaac-sim-check.md`, section 10.
  A Haas mill program in G and M codes (decision 0035): `... show haas-o40001-basic-program`;
  `... run haas-o40006-cutter-comp --twin haas/tm1@v3 [--acceleration <mm/s^2, 0 for none>]
  [--pocket-time <s>]`; `... compare <recording.csv> <folder>/trajectory.json` measures the tool
  tip. Check in Isaac Sim: `docs/setup/isaac-sim-check.md`, section 12.
  With a trunnion's A and B (decision 0036): `... run moonwalkers-vf3-test-tilt-and-turn --twin
  haas/vf3@v1`; compare also measures A and B in degrees, unwrapped. Section 14.
  Check in Isaac Sim: `docs/setup/isaac-sim-check.md`, section 7.
- A manual machine's controls (level 3, decision 0025): a switch, a speed table and the operator's
  commands with scenarios, as three control behaviours (the T33901's are in its reference file).
  A build writes `programs/<command set>/` (`controls.usdc` with live controls in the Property
  panel, `run_controls.py`, a plan per scenario). For a stored twin:
  `uv run python -m moonwalkers.control controls --twin grizzly/t33901[@vN] [--file controls.json]`.
  Measure a joint recording against a plan:
  `uv run python -m moonwalkers.control compare <recording.csv> <folder>/trajectory_<scenario>.json`.
  Check in Isaac Sim: `docs/setup/isaac-sim-check.md`, section 9.
- Validate an exported twin (`.usda` or `.usdc`): `uv run python -m moonwalkers.usd.validate <file>`, then NVIDIA's `uv run omni_asset_validate <file>`
- Check a twin by eye in Isaac Sim: `docs/setup/isaac-sim-check.md`
- MCP server for the agent: Claude Code starts it from `.mcp.json` (approve it once per project). To
  start it by hand over stdio: `uv run python -m moonwalkers.mcp`. It needs `MOONWALKERS_GEN_ROOT`
  to generate new meshes.
- API and the built dashboard (127.0.0.1 only): `uv run python -m moonwalkers.api [--data <folder>] [--port 8000]`,
  then http://127.0.0.1:8000/ (API docs at `/api/docs`). With reloading: `uv run uvicorn moonwalkers.api.app:app --reload`.
  Running and checking it by hand: `docs/setup/dashboard.md`.
- Regenerate the dashboard's TypeScript types after changing an API or contract model:
  `uv run python -m moonwalkers.api.typescript` (writes `dashboard/src/api/types.gen.ts`; a test fails when it is stale)

Dashboard (run from `dashboard/`):
- Install deps: `npm ci` (exact versions from `package-lock.json`)
- Dev server: `npm run dev` (http://localhost:5173; forwards `/api` to the API on port 8000)
- Type-check and build: `npm run build` (into `dist/`, which the API serves at `/`)
- Lint (Oxlint): `npm run lint`
- Tests: `npm test` (Node's built-in test runner on `src/**/*.test.ts`; nothing to install)

## Code conventions
- Python: type hints everywhere, ruff for lint and format, pytest for tests, small pure functions.
- Every new module gets tests. Fix failing tests before committing; never delete a test to make it pass.
- No network calls in unit tests; use fixtures. Mark GPU or slow tests `@pytest.mark.gpu` / `slow`.
- TypeScript: strict mode, erasable syntax only; never hand-copy backend types: generate them from the
  API's OpenAPI schema, which includes the contract models (`moonwalkers.api.typescript`, decision 0014).
  Pure logic goes in `dashboard/src/lib/` with a `*.test.ts` beside it.

## Git workflow
- Never commit to `main` directly. One branch per task: `feat/...`, `fix/...`, `docs/...`, `chore/...`.
- Conventional Commits (`feat: add JSON knowledge base store`). Small, focused commits.
- Open a pull request with `gh pr create` when a phase or task is complete. PR description must list:
  what changed, how it was tested, docs updated, open questions.
- Never force-push, never rewrite pushed history. To bring `main` into a feature branch, merge it in
  (`git merge origin/main`) rather than rebasing.
- Keep one open phase PR at a time: start the next phase's branch from an up-to-date `main` after the
  previous PR is merged. GitHub treats a PR whose base is another PR's branch as a stack. A stack
  cannot be merged with `gh pr merge`; it needs the async merge API
  (`gh api --method PUT repos/{owner}/{repo}/pulls/{n}/merge-async -f merge_method=merge -f merge_action=direct_merge -f sha=<head sha>`).
  GitHub then rebases the next PR itself (seen on 2026-10-17; worklog of that date).
- Teammates' pipeline branches and PRs (for example `Sarkis`) run beside the phase PR and are
  theirs: do not commit to, rebase or delete them. A change that touches their pipeline folders
  or the contract is discussed with the owner first.

## Documentation workflow (do this for every task)
- Append a dated entry to `docs/worklog/YYYY-MM-DD.md`: goal, what you did, commands run, results
  (including failures), sources used, next step.
- Record any design choice in `docs/decisions/NNNN-title.md` using `docs/decisions/0000-template.md`.
- New research (a tool, model, or spec) goes in `docs/research/` with sources and access dates.
- Keep the README "Project status" table and `docs/poc-plan.md` checkboxes current.
- Methodology and rules: @docs/methodology.md
