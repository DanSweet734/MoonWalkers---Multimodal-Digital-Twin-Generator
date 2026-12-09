# MoonWalkers: the semester's final report (Fall 2026)

**Status: draft of 2026-12-08, for Daniel's review,** with the third agent run from video
(section 6) added the same night, after Daniel's check and review of its twin. Written by Claude Code with
Daniel Sweet. As in the earlier reports, each claim names its evidence: a decision record, a
worklog, an earlier report, a run's `RUN.md` or `score/SCORE.md`, or a review in the knowledge
base (run folders and reviews are under `data/`, which is not in the repository). Reasoning that
no source states is labelled [INFERENCE].

This report closes the video plan ([docs/video-plan.md](video-plan.md), 19 November to the end of
the semester) and gathers the whole semester in one place. The earlier plans keep their own
reports, which hold the detail:
[the proof of concept](poc-report.md), [the drill press](drill-press-report.md) and
[the lab's machines](lab-machines-report.md).

**The answer, in short.** Yes: an AI agent, Claude Code working through our platform's tools,
turns photos or a walkthrough video of a machine into a functional digital twin for Isaac Sim,
with every fact cited and a person reviewing it. "Functional" is the advisors' word: moving parts
on joints, and control logic that drives them.
- **Six machines, 32 stored versions.** Every machine has a twin at level 3 (moving parts driven
  by their control logic in Isaac Sim) except the TH240, a second PoC machine left at level 2:
  the Haas HA5C indexer, the Grizzly T33901 drill press, the lab's igus ReBeL arm with its L20
  hand, and the lab's Haas TM-1 and VF-3 mills (section 2).
- **From one photo to a walkthrough video.** The PoC used one photo; the drill press several;
  the lab's machines needed people to draw the cut-outs; the video plan made a 4K walkthrough
  video a source of photos, and Meta's SAM 2 carries one cut-out through the whole clip.
  `haas/tm1@v9`, from video frames, was the best TM-1 by Daniel's review: "Best one yet for video
  and image inputs" (section 4).
- **The agent built seven twins itself,** each from a dashboard job, through the tools, without
  opening our own builds of the same machine first (section 5). Its joints and programs met
  level 3 each time it was checked; its meshes are where it fell short (v4 and v10 rejected).
  **Its third build from video, `haas/tm1@v11`, is approved** (8 December, 49 minutes, 115 calls
  to the tools): with the fixes its last build asked for, it showed Daniel its frames and
  cut-outs before generating, and he found "Smoother mesh, good detail" (section 6).
- **The main limits** (section 9): the generated meshes are bumpy and guessed where no view
  shows the machine; most moving parts of the mills and the whole hand are labelled stand-ins;
  the control is cited from manuals, not observed on the real machines (the lab's answers are
  shelved); masses are placeholders.

## 1. The question
Can an AI agent turn machine information into a functional digital twin, exported as OpenUSD
for NVIDIA Isaac Sim? Our advisors, Dr. Bingbing Li and Dr. Thomas Lu, set what "functional"
means: moving parts (joints) and control logic. Each twin is judged on three success levels,
the same in every plan (PoC report, section 1; the later plans' "Success levels"):
1. a scaled model with cited facts opens in Isaac Sim;
2. its joints move as the sources describe;
3. its control (a program or an operator's controls) drives the joints as the sources describe.

The advisors' standing direction (PoC report, section 7; the drill-press report, 7.1; the lab
report, 8.1): get as close to the real machine as the sources allow, log every inaccuracy, use
Claude Code and Anthropic's tools first, and keep a person in the loop.

## 2. The semester at a glance
| Plan | Dates (2026) | Machines | Its question | The answer | Report |
|---|---|---|---|---|---|
| Proof of concept | 16-22 Oct | Haas HA5C (and TH240) | Can an agent make a functional twin from one photo? | Yes for one joint: levels 1-3 for the HA5C, 2 for the TH240 | [poc-report.md](poc-report.md) |
| The drill press | 22 Oct-4 Nov | Grizzly T33901 | Several parts, sliding joints, coupled motions, a manual machine's control? | Yes: 17-19 parts, levels 1-3; the agent built v9 | [drill-press-report.md](drill-press-report.md) |
| The lab's machines | 5-18 Nov | igus ReBeL arm with its L20 hand, Haas TM-1, Haas VF-3 | Can it be done for real machines in Dr. Li's lab, from photos? | Yes: all three at levels 1-3; the agent's TM-1 (v4) rejected for its mesh | [lab-machines-report.md](lab-machines-report.md) |
| The video | 19 Nov-17 Dec | Haas TM-1 | Can a walkthrough video be the source, and can the agent build from it? | Yes for the source (v7, v9 approved); the agent's first build from video (v10) rejected for its mesh, its second (v11) approved | this report, sections 3-6 |

Every plan ran in phases, each ending in a pull request merged on Daniel's word after his
checks in Isaac Sim 6.2. **Daniel's 45 pull requests** (#1-#46, but #4) were merged between
17 October and 7 December, and the platform's design choices are in **45 decision records**
([docs/decisions/](decisions/), 0001-0045), each proposed by Claude Code and reviewed by Daniel.

### Every twin
From the knowledge base (`data/kb/twins/`, `data/kb/reviews/`), on 2026-12-08. A request reuses
the newest approved version, else the newest not rejected (decision 0015).

| Machine | Versions | Highest level (Daniel's checks) | Reviews in the dashboard | A request gets |
|---|---|---|---|---|
| Haas HA5C rotary indexer | v1-v3 | 3 (PoC) | v3 approved: "Shows mostly accurate surfaces and animations look good too" | v3 |
| Haas TH240 | v1 | 2 (PoC) | v1 approved: "model looks ready for further refinement and testing" | v1 |
| Grizzly T33901 drill press | v1-v11 | 3 (v8 on; the agent's v9) | v2 rejected; v11 approved | v11 |
| igus ReBeL 6-DoF arm 02 with its L20 hand | v1-v5 | 3 for the arm (a labelled test program) and the hand | v5 approved: "Mesh needs work, many gaps and rough faces. Even so satisfactory for current Phase." | v5 |
| Haas TM-1 | v1-v11 | 3 (v3 on) | v3, v5, v7, v9, v11 approved; v4, v8, v10 rejected | v11 |
| Haas VF-3 with a TR160 trunnion | v1 | 3 | v1 approved: "Satisfactory mesh generated, further optimization and refinement planned for later phases." | v1 |

## 3. The video plan: what was built
The advisors' answers of 2026-11-19 (the lab report, 8.1): a tool to draw cut-outs, then a second
agent run, yes; video input approved; the scorecard accepted as is (decision 0039). The plan
was written and approved on 2026-11-25 (PR #39). The advisors' page of 2026-12-02 told its first
two weeks: https://claude.ai/artifact/TPQkoEC8sBVrwEX4RcRnME.

| Dates | Step | What came of it | Decisions | PR |
|---|---|---|---|---|
| 19-25 Nov | The lab visit; the plan | Daniel's 34 photos and 8 videos (4K, about 60 fps) of the lab's machines filed by machine, checked byte for byte. No lab member could meet him, so nothing was operated. The photos settled the VF-3's trunnion (a TR160, its plate) and control (the Classic Haas Control, its keys) | 0039 | #39 |
| 25 Nov | Phase 1: drawing a cut-out | Ordered edits (polygons and lines to add or remove) on any photo's cut-out, drawn in the dashboard or set by the agent; warnings for the faults v4 was rejected for | 0041 | #40 |
| 25-26 Nov | Phase 2: the agent's second build | `haas/tm1@v5` from v4's eight photos, approved; `v6` corrects its hold | - | #41 |
| 30 Nov | Phase 3: video frames as photos | A video in a job, a contact sheet of its frames, a chosen frame filed as a photo citing the video and time; `v7` approved, `v8` rejected | 0042 | #42 |
| 30 Nov | Phase 4: SAM 2 across the video | One cut-out carried through the clip; frames proposed from the track | 0043 | #43, #44 |
| 30 Nov | `v9` | v8 with the carousel's shield kept; approved | - | #45 |
| 2 Dec | The agent's build from video | `v10`, rejected for its mesh; eleven tool gaps | - | #46 |
| 7-8 Dec | Three fixes (the advisors, 2026-12-03) | Frames, picks and cut-outs shown in the dashboard for review; the agent always shows its cut-outs; a warning for a large patch | 0044, 0045 | this branch |
| 8 Dec | Before the third run (Daniel's word) | The Isaac Sim scripts no longer unhook each other; a stale patch no longer stops the preview; box tracks checked before picking; the plan's turn where the base has none; the scale's span | - | this branch |
| 8 Dec | New footage; the third agent run | Daniel's landscape walkthrough and 30 close-ups; `v11` by the agent, approved | - | this branch |

**Drawing a cut-out** (decision 0041). Before a mesh is generated, the machine is cut out of each
photo. In the lab's busy photos the automatic tools keep signs and stools and lose shiny guards.
Daniel drew the TM-1's three corners in "roughly 3 or 4 minutes", matching our script-made masks
of v3 at 0.879, 0.933 and 0.873 (intersection over union, IoU; 1.0 is a perfect match; worklog
2026-11-25).

**A video as a source of photos** (decision 0042). The dashboard's upload and the agent's
`add_input` take an MP4 or MOV; ffmpeg, already on Daniel's machine, reads it; nothing was
installed. From a filed frame on, everything treats it as a photo.

**SAM 2** (decision 0043). Only its weights were added, on Daniel's word: SAM 2.1 large, 898 MB,
Apache-2.0, run by the generator environment's transformers. A 28-second 4K circle tracks in
about 90 s. Against Daniel's own cut-outs of v8's three frames, his cut-out of one frame carried
by SAM 2 matched his own on the other two at 0.877-0.953; SAM 1 alone, with boxes and points,
0.532-0.825 (the video plan, "SAM 2 tracking across a video"). A trial gave meshes from one
drawn and two tracked cut-outs that matched v3's photos at mean IoU 0.763-0.775, against v8's
0.754 from three touched-up ones (one generation each; "The tracked cut-outs' trial").

**The three fixes** (meeting of 2026-12-03; [decision 0044](decisions/0044-showing-the-person-what-they-review.md),
[decision 0045](decisions/0045-warning-of-a-large-patch.md), both accepted by Daniel on
2026-12-08):
1. **The person sees what they review.** A job's page in the dashboard has a "For your review"
   section: each video's contact sheet, each frame the agent proposed on its own card (marked when
   taken as a photo, Daniel's request), each track, and the cut-out sheet; each photo's card greys
   what its cut-out leaves out. Four of the agent's tools return the page's address
   (`review_page`), and the procedure tells the agent to send the person there.
2. **A warning for a large patch.** A patch whose flat fan covers over 5% of the twin's largest
   extent squared is warned of in the preview and the dry run. Measured on every stored build:
   the largest patch of a twin not rejected for its mesh is 3.7% (v3); v4's is 25%, v10's 36%,
   14% and 9%. It fires on v4 and v10 only.
3. **The agent always shows the cut-outs** before generating, even when they look right to it
   (the procedure, step 5). A gate in the tools was left out on Daniel's word (2026-12-08): the
   third run shows whether the agent follows the instructions.

**Before the third run** (Daniel's word, 2026-12-08; the video plan, "Before the third run"):
- Isaac Sim's runner and recorder scripts no longer unhook each other after another file is
  opened, so a program check no longer needs a fresh Isaac Sim session (in program folders
  written from 2026-12-08 on). Reproduced and tested headless in Isaac Sim 6.2.
- A patch that no longer finds its hole leaves `preview_twin` showing the twin, with the patch
  reported and its hole listed (v10's tool gap 7).
- The procedure has the agent open a box-only track's sheet before picking frames from it, and
  track again from a finished cut-out where it lost the machine (v10's tool gap 6).
- `inspect_geometry` gives the turn that makes the mesh's outline seen from above smallest,
  where the base footprint has no long axis (v10's tool gap 5): on v10's mesh 31.5°, where the
  agent's own script found 30-36° and it chose 33° (decision 0022, update).
- `set_scale_length` takes the span a cited overall length covers, such as the floor to the
  top, and says what it measured and what the mesh reaches beyond it (v10's tool gap 10: its
  109 in was measured from a foot under the base; decision 0024, update).

## 4. The TM-1 from video: results
The TM-1 is the machine of this plan: the lab's, photographed on 2026-11-05 and filmed on
2026-11-19 in two portrait circles, at chest height and higher.

| Version | Built by, from | Levels (Daniel's checks) | What he saw | Review |
|---|---|---|---|---|
| `v5` | the agent, v4's eight photos | 1-3 | the head 0.64 mm low under the arm's softer hold; the tip 0.645 mm off O40001's path | approved: "Closest thus far from an agent only clean run." |
| `v6` | Claude Code (script), v5 with decision 0034's hold | 1-3 | the head within 0.014 mm; the tip within 0.014 mm | not reviewed |
| `v7` | Claude Code (script), three frames of the lower circle | 1-3 | both sides open, the table's guard floating, no pendant | approved: "First success of video input." |
| `v8` | Claude Code (script), Daniel's touched-up cut-outs, stand-ins for the side guards and pendant | 1-3 | the carousel's shield cut away with the carousel | rejected: "Not bad but missing the carousel shielding" |
| `v9` | Claude Code (script), v8 with the shield kept | 1-3 | the head at -0.0135 mm at rest; the tip within 0.014 mm while cutting | **approved: "Best one yet for video and image inputs"** |
| `v10` | the agent, the higher circle | 1-3 for the joints and program | a patch hangs in the work area; a tall, narrow mesh; plainer stand-ins | rejected: "Mesh is noticeably weaker than previous versions." |
| `v11` | the agent, Daniel's new landscape walkthrough (section 6) | 1-3 | the table clips both side guards at the ends of X; the spindle turns the wrong way for M03 | **approved: "Smoother mesh, good detail. Missing back of left side guard"** |

### The scorecard
Decision 0039's measures, accepted by the advisors; the photo match on v3's own three photos for
every version, so twins from different inputs are compared on one key (the video plan, "The
agent's build from the higher circle (2026-12-02)").

| Measure (target) | `v3` (us, photos) | `v5` (agent, photos) | `v8` (us, video) | `v9` (us, video) | `v10` (agent, video) | `v11` (agent, video) |
|---|---|---|---|---|---|---|
| Photo match on v3's photos, IoU (none yet) | 0.751, 0.797, 0.842 | 0.750, 0.769, 0.830 | 0.745, 0.804, 0.793 | v8's mesh | 0.756, 0.751, 0.804 | 0.724, 0.734, 0.834 |
| The head holding at rest (within 1 mm) | 0.014 mm | 0.64 mm | 0.0135 mm | 0.0135 mm | 0.0135 mm | 0.0135 mm |
| Control: the tool tip while cutting (the T33901's 0.63 mm) | 0.017 mm | 0.645 mm | 0.014 mm | 0.014 mm | 0.014 mm | 0.014 mm |
| Evidence: quotes found on their pages (every one) | 76, 0 missing | 61, 1 on another page | v6's facts | v8's | 52 of 54 (one quote's brackets) | 47, 0 missing (17 not checkable) |
| v4's faults: pedestal, shards, holes (none) | none | a gap under the head | none | none | a patch in the work area | none |
| Review | approved | approved | rejected | approved | rejected | approved |

- **The photo match does not see what Daniel rejected v10 for, nor what he approved v11 for**
  [INFERENCE]: it measures the outline only. v10's is as close to the photos as v8's, and the
  approved v11's is a little further (mean 0.764 against v10's 0.770). A person's look in Isaac
  Sim stays the deciding check.
- **The hold matters most for the control:** the one wrong setting in v5 moved the tool tip
  0.645 mm; every build since sets decision 0034's hold.

## 5. The agent's builds
Each was a fresh Claude Code session given a dashboard job and the procedure
([docs/agent-procedure.md](agent-procedure.md)), held back from our own builds of the machine
until it had submitted.

| Build | Date | Inputs | Time; calls to the platform's tools | Quotes found on their pages | Levels | Review |
|---|---|---|---|---|---|---|
| `haas/ha5c@v3` (PoC) | 18 Oct | one photo | (not recorded) | every fact cited | 1-3 | approved |
| `haas/th240@v1` (PoC) | 18 Oct | one image, a dashboard job | (not recorded) | every fact cited | 2 | approved |
| `grizzly/t33901@v9` | 4 Nov | five photos | about 1 h; 308 tool calls in all | 140 of 141 | 1-3 (three stand-in faults, fixed by us in v10, v11) | v11 approved |
| `haas/tm1@v4` | 18 Nov | eight photos | 38.5 min; 88 to 20 of 28 tools | 51, 0 missing, 22 not checkable | 2-3 | rejected (the mesh) |
| `haas/tm1@v5` | 25 Nov | the same eight photos, with the cut-out tool | 54.4 min; 100 to 22 of 28 | 61, 1 on another page | 1-3 (a soft hold) | approved |
| `haas/tm1@v10` | 2 Dec | one walkthrough video | 45.5 min; 101 to 25 of 32 | 52 of 54 | 1-3 | rejected (the mesh) |
| `haas/tm1@v11` | 8 Dec | one landscape walkthrough video | 49.1 min; 114 to 27 of 32 (115 with `request_twin`) | 47, 0 missing | 1-3 | **approved** |

- **What held every time:** no held-back file opened before submitting; both validators clean;
  the facts cited with a page or a quote; the joints and the program at level 3 when checked.
- **What fell short:** the mesh, each time the agent's cut-outs or frames were weaker than ours
  (v4: SAM alone; v10: close frames and one large patch), and one setting (v5's hold).
- **What the person gives:** answers to the agent's questions (the scale, a view, the carousel's
  pockets), the review of its frames and cut-outs, and the check in Isaac Sim. In v10's run Daniel
  reviewed its frame picks without seeing them and was never shown a cut-out: the three fixes
  answer that, and in v11's run he saw both on the job's page and drew one correction himself.

## 6. The third agent run from video
**The footage** (2026-12-08; the video plan, "What came back"). Daniel filmed the TM-1 again in
landscape (4K, 60 fps, the phone's 0.6x lens), from the back-left round the front to the
back-right: the machine stands near a wall with other machines beside it, so a full circle was
not possible. The whole machine is in frame for about 20-26 s of the 46.5 s clip. He also took
30 close-ups of the parts the stand-ins draw (the carousel, the saddle, the spindle nose, the
table, the side guards, the pendant).

**The run** (run `2026-12-08_run-001`; its `RUN.md`; the agent's own summary in the worklog of
2026-12-08). A fresh Claude Code session, given a dashboard job holding the one clip and the
starter prompt of the video plan, built `haas/tm1@v11`. Daniel recorded the screen.

| | v10 (2 Dec) | v11 (8 Dec) |
|---|---|---|
| Time to `submit_twin` | 45.5 min | **49.1 min** (21:07-21:56 PST; 56.0 min to the session's end) |
| Calls to the platform's tools | 101 to 25 tools | **114 to 27 tools** before submitting (282 tool calls of every kind) |
| Held-back files opened before submitting | none | none |
| Frames | three close frames of the higher circle, picks reviewed unseen | three corners (16.38, 30.14 and 44.39 s), **reviewed by Daniel on the job's page** |
| Cut-outs | never shown | SAM's box and points and four edits on one frame, carried by SAM 2 to the other two; **shown on the job's page before generating**; Daniel drew the coolant hose's arc on one |
| Questions to Daniel | the scale, the frames | the frames, the cut-outs (twice), the scale |
| Dry run | clean | clean at once; no spec warnings |
| Validators (the twin, three check files, the program) | clean | clean |

- **The fixes worked as meant.** The agent proposed frames with `pick_video_frames`, replaced two
  of them with better corners from the contact sheet, and sent Daniel to "For your review" for the
  frames and, before `generate_geometry`, for the cut-outs. No large-patch warning fired: the
  frame's long, thin patch faces total about 6,300 sq in against v10's 11,400, on the guards' and
  base's edges, none in the work area.
- **The scale.** At the table's cited 47.75 in the generated guards stood closer than the table
  travels, so the agent asked; Daniel chose the cited 90 in operating width (2002 addendum, p. 5).
  The twin is then 13% under the cited height and 11% over the depth; the table's top stands
  32.3 in over the floor against the layout drawing's 32.9 in.
- **The parts.** The head, the frame (with the side guards and pendant as generated) and the
  carousel's fixed cover are cut from the mesh; the table with its chip-guard box and end
  shields, the saddle with its handwheel, the spindle nose and the 10-pocket carousel are labelled
  stand-ins drawn from Daniel's close-ups. Decision 0034's hold was set.

**Daniel's check in Isaac Sim** (2026-12-08; the run's `RUN.md`): at rest the head holds at
-0.0135 mm; every axis reaches its ends within 0.003 mm at the cited 84.7 mm/s; typed targets
are reached and Shift + drag does not move the head; O40001's tool tip stays within 0.014 mm of
its path while cutting, every block on time within 0.01 s. **Levels 1-3 met.** Two faults:
- **The table clips both side guards** at the ends of X: its end shields reach 0.062 m into the
  operator's-left guard and 0.048 m into the right (measured on the meshes). The agent logged
  only the left, and told Daniel the width's scale would clear it.
- **The spindle turns the wrong way for M03.** Haas: "M03 turns the spindle on in a clockwise
  direction" (2023 manual, PDF p. 104); v11's spindle axis points up, so M03 turns it
  counter-clockwise seen from above [INFERENCE: that the clockwise is seen from above, looking
  down the spindle]. v3 and v10 share it; v5, v8 and v9 point the axis down. The agent found it
  itself after submitting.

**Daniel's review: approved** ("Smoother mesh, good detail. Missing back of left side guard"),
so requests now reuse v11. The photo match on v3's photos (0.724, 0.734, 0.834) is about v10's,
so again the outline alone does not decide (section 4).

**What v12 would fix** (the run's `RUN.md`): the back of the left guard; the guards' clearance;
the spindle's axis; a narrower nose (the generated nose's size); a carousel disc without the
shroud's rim; the cited carousel-to-spindle distance as a size check, which the agent missed
(it measures within 2.1% on v11).

**The agent's tool gaps** (its summary): (1) `add_input` refuses evidence photos once the mesh is
generated (the close-ups went in as reference sources); (2) no tool measures a section of the mesh
(it used scripts); (3) `pick_video_frames` proposes by time, not by angle round the machine, so
it proposed sides where corners were wanted; (4) nothing checks the spindle's turn against M03;
(5) nothing checks a stand-in's travel against the fixed mesh (the table against the guards);
(6) a thin sheet's cut edge is reported as a hole and cannot be marked as accepted; (7) cut
shapes only add, so a cylinder cannot be limited by a box.

## 7. The platform at the end of the semester
- **The agent's tools:** 32 MCP tools (`backend/src/moonwalkers/mcp/server.py`), from 15 at the
  PoC: inputs, sources and facts; frames, tracks and cut-outs; generating and inspecting the mesh;
  the spec of parts, joints and stand-ins; previews, dry runs and submitting. Each is described
  by name in [docs/tool-guide.md](tool-guide.md).
- **The dashboard:** upload photos and videos, follow a job, draw a cut-out, see the agent's
  frames, picks, tracks and cut-outs, and approve or reject a twin with a reason.
- **Control logic:** indexing programs (the HA5C), a manual machine's controls (the T33901),
  igus Robot Control programs (the arm), the LinkerBot SDK's commands (the hand), and Haas G and M
  codes with a trunnion's A and B (the mills), each planned on the twin and run in Isaac Sim,
  with `control compare` measuring a recording against the plan.
- **Tests:** 998 backend tests in the quick suite, 8 more marked slow or GPU (2026-12-08), and 41
  dashboard tests.
- **How it works,** for the stakeholders: [docs/how-a-twin-is-built.md](how-a-twin-is-built.md)
  (diagrams) and the tool guide.

## 8. The decisions of the video plan
The earlier reports list decisions 0001-0038. Each record in [docs/decisions/](decisions/) has the
options, sources and costs in full.

| No. | Decision | Status |
|---|---|---|
| [0039](decisions/0039-the-scorecard.md) | The scorecard: its measures and targets | accepted by the advisors, 2026-11-19 |
| [0041](decisions/0041-drawing-and-correcting-a-cut-out.md) | Ordered edits on any cut-out, in the dashboard or by the agent; the spec warnings | accepted, 2026-11-25 |
| [0042](decisions/0042-a-video-as-a-source-of-photos.md) | A video as a source of photos; the person reviews the frames | accepted, 2026-11-30 |
| [0043](decisions/0043-tracking-the-machine-across-a-videos-frames.md) | SAM 2 carries a cut-out through a video; frames proposed from the track | accepted, 2026-11-30 |
| [0044](decisions/0044-showing-the-person-what-they-review.md) | The person sees the frames, picks, tracks and cut-outs they review; the agent always shows its cut-outs | accepted, 2026-12-08 |
| [0045](decisions/0045-warning-of-a-large-patch.md) | A warning for a patch over 5% of the twin's size squared | accepted, 2026-12-08 |

(0040, the pull request labels and release notes, is course work, not the advisors' roadmap.)

## 9. Limits, stated plainly
- **The meshes are bumpy, and guessed where no view shows the machine** (the advisors,
  2026-11-12). The generator takes at most four views; the backs of the T33901 and of v3's TM-1
  are guessed. Better meshes and other ways to make them were put after these plans.
- **Cutting a busy lab photo still needs a person's eye.** SAM's points alone gave the agent's
  rejected v4; the agent's own corrected cut-outs gave the approved v5, and the best twins from
  video (v8, v9) came from Daniel's touched-up cut-outs. The tools now let a person draw a cut-out
  once and carry it through a video, and show the person every cut-out before generating.
- **Most moving parts are stand-ins:** the mills' saddles, tables, noses, carousels and trunnion,
  the TM-1's side guards and pendant from v8 on, and every finger of the hand. They are labelled
  and match the photos and cited sizes, not the real parts' shape.
- **The control is cited, not observed.** Level 3 compares each twin with its own plan at the
  speeds the manuals give. The lab's answers (the arm's own program, the VF-3's Settings 78 and
  30 and a jog of +A and +B, the TM-1's jogs) were shelved on 2026-12-03, as the lab did not
  respond; the arm's program stays a labelled test, and several axes' directions and homes stay
  stand-ins.
- **Placeholder physics:** masses are placeholders (a bonus, Dr. Lu, 2026-11-05); accelerations
  are stand-ins where no source gives them.
- **The photo match measures outlines only** (section 4).
- **People stay in the loop, by design.** Daniel's checks in Isaac Sim found what no validator
  did: v2's sinking head, v4's blown-up hand, v8's missing shield, v10's patch, v11's table
  through the guards.

### Known inaccuracies of the video plan's twins
The earlier tables still stand: the HA5C's (PoC report, section 6), the T33901's (drill-press
report, section 6) and the arm's, hand's, TM-1 v3's and VF-3's (lab report, section 7). For the
video plan's TM-1 versions, each twin's `RUN.md` lists every warning.

| What | How far off, or what it rests on | Evidence |
|---|---|---|
| `v9`'s mesh | v8's, generated from three frames of the lower circle (portrait); width +2.8% against the cited | the video plan, Phase 3; v8's and v9's `RUN.md` |
| `v9`'s stand-ins | the saddle, the table, the spindle nose, the 10-pocket carousel (hanging from the generated drum's rim), both side guards and the pendant | v9's `RUN.md`; decision 0034 |
| `v9`'s drum | the generated drum kept on the frame; its lower edge patched (11 holes) | v9's `RUN.md` |
| The TM-1's axes | +X, +Y and X home are stand-ins; not jogged at the lab (shelved) | decision 0034; the meeting of 2026-12-03 |
| `v5`'s hold | the arm's (10000, 200), not decision 0034's: the head 0.64 mm low; corrected in `v6` | the video plan, Phase 2 |
| `v7` | both sides open, the table's guard floating in two pieces, no pendant | v7's `RUN.md` |
| `v10` | a patch of 2.77 m² hanging from under the head to the table; a solid back and right side; one side guard; a plain table (no T-slots) | the video plan, v10's build; decision 0045 |
| `v11`'s scale | by the cited 90 in operating width: height -13%, depth +11% | v11's `RUN.md` |
| `v11`'s table | clips both side guards at the ends of X (0.062 m, 0.048 m); no T-slots; shields flat | v11's `RUN.md` |
| `v11`'s spindle | turns the wrong way for M03 (its axis +z; also v3's and v10's); the nose the generated one's size, likely too wide | v11's `RUN.md` |
| `v11`'s carousel | its indexing disc includes the fixed shroud's rim; the back of the left guard missing | v11's `RUN.md`; Daniel's review |
| Frame picks | windows of time stand in for the angle round the machine; on the portrait clips no frame holds the whole machine | decision 0043, 6(c) |

## 10. Open questions and the gaps left
**For after the semester** [INFERENCE: what the record leaves open, in the order it would matter]:
1. **Better meshes:** another generator or many-view reconstruction (the video plan's routes C
   and D), which the advisors put after these plans.
2. **The lab's answers,** if the lab responds: the arm's program, the VF-3's settings and jogs,
   the TM-1's jogs, and measures that would replace stand-ins.
3. **A check of a hold drive** (the second agent run's gap 1): the sag a soft hold would give,
   warned before building. Daniel put it after the roadmap's current items; every build sets
   decision 0034's hold until then.
4. **Masses** on a client's request (the advisors, 2026-10-29), a contract change.
5. **Other agents** (Codex) and the integration pieces (Neo4j, Celery), with the pipeline owners.

**The tools the agent's build from video still lacks** (v10's eleven gaps, the video plan):

| Gap | Status |
|---|---|
| 1. The person reviews frames and cut-outs without seeing them | closed (decision 0044) |
| 2. The cut-outs shown only after failed tries | closed (decision 0044) |
| 3. A large, uneven patch passes unreported | closed (decision 0045) |
| 4. `inspect_geometry`'s views are speckle on a 40000-face mesh | open |
| 5. The footprint's angle is empty when the lowest band is a foot | closed (decision 0022, update) |
| 6. A track from a box alone lost the machine | closed (the procedure) |
| 7. A stale patch stops `preview_twin` | closed (2026-12-08) |
| 8. No tool renders a document's page | open |
| 9. Stand-in solids repeat only in a line | open |
| 10. `set_scale_length` cannot leave out a foot | closed (decision 0024, update) |
| 11. No image library in the backend for contact sheets | open (an install, not asked) |

Earlier gaps still open: the photo overlays' cameras are orthographic (the lab report's 8.3, gap
6), and the hold check above. The third run's seven gaps (section 6) are all open; the two its
twin's check found, the spindle's sense and a stand-in's travel against the fixed mesh (gaps 4
and 5), would have caught both of v11's faults before it was built [INFERENCE].

## 11. Next
- The advisors' page of this report, for the last meeting before the semester ends (about
  2026-12-17).
- After the semester: `haas/tm1@v12` with v11's fixes (section 6), and the gaps above.

Sources: the worklogs of 16 October to 8 December 2026 ([docs/worklog/](worklog/)), decision
records 0001-0045, the plans and their reports named above, the tool guide, the knowledge base's
twins and reviews (`data/kb/`), each run's `RUN.md` and `score/SCORE.md` with Daniel's
recordings, and the agent sessions' transcripts and worklogs.
