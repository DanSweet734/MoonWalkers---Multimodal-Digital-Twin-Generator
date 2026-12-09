# MoonWalkers Multimodal Agentic Digital Twin Generation Platform

A multimodal AI-agent platform that turns everyday facility and equipment information (walkthrough video, photos, nameplates, brochures, drawings, catalogs) into **functional digital twins** exported as **NVIDIA Omniverse-compatible `.usd`** scenes, and stores what it learns in a shared knowledge base so a machine's twin never has to be rebuilt from scratch.

A capstone contribution to the **MoonWalkers collaborative platform** at CSUN's **ARCS** (Autonomy Research Center for STEAHM), built by a four-person team with guidance from faculty and NASA JPL advisors.

**How it works today:** [How a twin is built](docs/how-a-twin-is-built.md) shows each step in
diagrams, from photos and documents to a controlled twin in Isaac Sim, with what goes into and
comes out of each. The [tool guide](docs/tool-guide.md) explains every tool by name: the outside
software, our own modules, the agent's 32 MCP tools and the commands, with each one's purpose,
inputs and outputs.

**Working on the code:** start with [team-setup.md](docs/setup/team-setup.md), from a fresh
machine to passing tests on your own branch. Pipeline owners then follow the
[pipeline guide](docs/pipeline-guide.md).

---

## Project status

**Proof of concept: all three success levels met in Isaac Sim, and Phases 0-6 are done**
(scaffold; knowledge base and orchestrator core; USD export; Pipeline B; agent via MCP; API and
dashboard; control logic). Phase 6 reached level 3 on Oct 19, 2026 and was merged on Oct 20, 2026
(PR #11). It was presented to the advisors on Oct 22, 2026, with positive feedback, and the
integration phase has started with the next machine they approved, the Grizzly T33901 drill press.
The orchestrator stores twin records, reuses a stored twin on a
second request, and re-versions on request. The USD exporter writes simulatable twins (rigid bodies,
a driven revolute joint, cited provenance) that pass two validators. A synthetic box-and-cylinder
test twin opened and moved as expected in Isaac Sim 6.2.0 on Oct 17, 2026. Phase 3 built the first
HA5C twin from one Haas photo:
- Hunyuan3D-2 generates the mesh, and a cited geometry spec splits off the spindle;
- the 4.000 in centre height sets the scale;
- facts come from Haas documents;
- both validators pass.

In Isaac Sim 6.2.0 on Oct 18, 2026 the twin opened at the right size and its spindle turned:
success level 2. Phase 4 exposes these steps as MCP tools for Claude Code, the PoC's agent. On
Oct 18 a fresh Claude Code session used them to build twin v3 with its own cited facts, and showed
that a second request reuses it. Phase 5 adds a FastAPI backend and a barebones dashboard:
- **Jobs:** upload a photo, then follow the job as the agent builds it. A machine that already has
  a twin gets it reused at once.
- **Twins:** see a twin with every fact's source and quote.
- **Reviews:** approve or reject a twin version. Requests reuse the newest approved version, and
  never a rejected one.

On Oct 18 the dashboard also took a photo of a second machine, the Haas TH240 rotary table. Claude
Code built `haas/th240@v1` from it, and its platter turned cleanly in Isaac Sim 6.2.0 (success
level 2).

Phase 6 adds control logic for success level 3. An indexing program, written as the 2006 HA5C
manual's step table (absolute and incremental steps, loops, circle division, subroutines), runs
through an interpreter. A runner then drives the twin's spindle with it in Isaac Sim. On Oct 19,
2026 the manual's Example #5 drove the HA5C v3 spindle in Isaac Sim 6.2.0 as planned (success
level 3). A second file, with the motion stored as time samples on the drive's target, did the
same with no script. The proof of concept's report, with the decisions behind it, is
[docs/poc-report.md](docs/poc-report.md).

| Area | Status |
|---|---|
| Background research (digital twins, image-to-3D models, agents, prior MoonWalkers work) | Done |
| Scope and goals | Defined (see [What it does](#what-it-does)) |
| Architecture design, surveys, sketches and Figma wireframes | Done |
| Software Requirements Specification (SRS) | Complete as of October 8th, 2026, written section by section by the team and turned in. No explicit approval yet; we treat it as approved unless the stakeholders say otherwise (Oct 19, 2026) |
| Technology stack | **Decided (Oct 16, 2026):** see [Technology stack](#technology-stack) |
| Proof of concept | **Complete.** Success levels 1-3 met; Phases 0-6 done (Phase 6 merged Oct 20, 2026, PR #11). The report was checked against the repository on Oct 21, 2026 (PR #12) and presented to the advisors on Oct 22, 2026, with positive feedback. Phases 0-5: the HA5C twin, built from one photo, reached success level 2 in Isaac Sim 6.2.0 on Oct 18, 2026; a fresh Claude Code session built HA5C v3 through the MCP tools and showed reuse; the dashboard took a second machine (TH240, level 2). Phase 6: the manual's Example #5 drove HA5C v3's spindle in Isaac Sim 6.2.0 on Oct 19, 2026 (level 3). See [docs/poc-plan.md](docs/poc-plan.md) and [docs/poc-report.md](docs/poc-report.md) |
| Integration phase: the Grizzly T33901 drill press | **Phase 1 of [docs/drill-press-plan.md](docs/drill-press-plan.md) is done** (PR #16, merged Oct 23, 2026). A box-and-cylinder drill press with eight parts on seven joints proved the exporter in Isaac Sim 6.2.0: sliding joints, a chain of joints, a spring return, a depth stop, locks by equal limits, and handles that follow the quill through a mimic joint (with a rack and pinion as a working fallback). A joint recorder measured it: the handles track within 1%, and the spring returns the quill in 0.83 s. Decisions 0017-0019 are accepted. **Phase 2 is done** (PR #18, merged Oct 24, 2026): contract v0.2.0 (joint modes, adjustable stops and linked joints, decision 0020), which the exporter, the dashboard and the drill press now use, with stored v0.1.0 results still valid; and how Pipelines A, C and D run (decision 0021): the stubs only in tests, a command line for the owners, and [a guide](docs/pipeline-guide.md). Daniel's Isaac Sim re-check (Oct 24) confirmed the drill press's new behaviour. Both decisions are accepted, with the pipeline owners' review still open. **Phase 3 is done** (PR #19, merged Oct 24, 2026): several photos per run, each with its view in the operator's words and its use (decision 0022), through Pipeline B, the agent's `add_input` and the dashboard's upload; the multi-view model takes corner photos as a grid turned 45°. The T33901's first mesh comes from its two front corners, with the back guessed and its proportions within 5% of the data sheet. **Phase 4 is done** (PR #20, merged Oct 26, 2026): four ways to cut one mesh into moving parts, scored on a labelled synthetic drill press and tried on the T33901. Decision 0023 (accepted Oct 26, 2026): an ordered list of cited cut shapes per part (0.996 of a fused test mesh's area in the right part; eight T33901 parts in five passes), with each fed photo placed on the mesh by its silhouette so a reviewer sees the cuts drawn over it. Nothing was installed; learned segmenters were researched only ([research note](docs/research/2026-10-24-part-cutting-spike.md)). **Phase 5 is done** (PR #21, merged Oct 28, 2026): Pipeline B now builds a twin of several parts and joints from one generated mesh. `grizzly/t33901@v1` (Oct 27, 2026) has 11 parts on 10 joints, scaled by the cited 39 in height, with four labelled stand-ins matched to the photos (the chuck, the table, the crank, the column rack), and the cuts drawn over each photo for review. Decisions 0024 and 0027 are accepted. Daniel's Isaac Sim check (Oct 27): the table and its locks work; the quill sags and the downfeed handles are wrong. `grizzly/t33901@v3` (Oct 27) adds a balanced stand-in for the downfeed handles and one for the table pivot lock handle, and closes the holes cut parts had (decision 0027, updates); Daniel's re-check with recordings (Oct 28): **the quill rests at the top** and the handles follow it (level 2 for the quill and its handles). `@v4` (Oct 28) fixes his two leftovers with a stand-in depth stop rod, and his check of it with recordings reached level 2 for the quill, its depth stop and the table's locks. `@v5` (Oct 28) adds stand-ins for the quill, the column inside the table bracket and the depth stop nut with its bracket, so no gap opens when parts move; both validators are clean, and Daniel's check of it with recordings reached level 2 for the quill and the whole table. `@v6` colours the parts fixed to the frame grey. The agent's MCP tools now write a spec of several parts piece by piece (decision 0028, accepted). **Phase 6, control logic (level 3), is done** (PR #22, merged Nov 3, 2026, with decisions 0025 and 0026 accepted). Decision 0025 describes the T33901's control from its manual as three behaviours: the keyed switch, the twelve speeds, and the operator's commands in two scenarios, a drilling stroke and the manual's no-key test. One controller runs them in Isaac Sim and plans them in the tests. `grizzly/t33901@v7` (Oct 30) carries them, with live controls in Isaac Sim's Property panel and its depth stop at 43 mm, where the photos set it; both validators are clean. Daniel's Isaac Sim check of v7 (Oct 31): the switch, the speeds, both scenarios and the live controls work; the quill swung about the operator's hand, from the stand-in hub's placeholder inertia reflected through the link. `@v8` simulates the return spring on the handles' pinion, where the machine has it, and passed his re-check on Nov 2, 2026: **level 3 for the T33901**. The stroke stays within 0.62 mm of the plan, and the quill returns in 0.28 s without bouncing. The HA5C's acceleration was researched: no source gives its value (research note of Oct 30). Decision 0026 (Nov 2) models it anyway, with a labelled stand-in from the manuals' "usually 2X", plus the controller's signals to the mill: the CNC relay, the waits for cycle start, and one step per Cycle Start, which can be pressed in Isaac Sim's Property panel. Its Isaac Sim check waits until it is deemed necessary. **Phase 7 is done** (PR #23, approved Nov 4, 2026): a fresh Claude Code session built `grizzly/t33901@v9` with its controls from a five-photo dashboard job, through the MCP tools. It read the manual itself (140 of 141 quotes on their pages), both validators are clean, and Daniel's Isaac Sim check of it (Nov 4) reached level 3. His three findings in its stand-ins (a straight crank, a missing table height lock handle, a broken sheet under the table) were fixed in `@v10` and `@v11`. Daniel approved v11, so a second request reuses it, and the HA5C still builds and reuses v3. **The plan's report, with every known inaccuracy and stand-in in one table, is [docs/drill-press-report.md](docs/drill-press-report.md).** |
| The lab's machines: a ReBeL arm with a Realhand L20 hand, a Haas TM-1 and a Haas VF-3 | **Phase 1 done (PR #28, merged Nov 9, 2026); Phase 2, the ReBeL arm, done (PR #29, merged Nov 10, 2026); Phase 3, the arm's control logic, done (PR #30, merged Nov 10, 2026); Phase 4, the Haas TM-1, done (PR #31, merged Nov 11, 2026), levels 1 and 2 met; Phase 5, mill programs, done (PR #32, merged Nov 16, 2026): level 3 met for the TM-1; Phase 6, the Haas VF-3 with its trunnion, done (PR #33, merged Nov 17, 2026): levels 1-3 met; Phase 7, the hand, done (PR #34, merged Nov 17, 2026); Phase 8, the agent's build of the TM-1 and the report, done (PR #35, merged Nov 18, 2026): the plan is complete** (plan approved Nov 9, 2026: [docs/lab-machines-plan.md](docs/lab-machines-plan.md); **the plan's report: [docs/lab-machines-report.md](docs/lab-machines-report.md)**). On Nov 18, 2026 a fresh Claude Code session built `haas/tm1@v4` from an eight-photo dashboard job through the MCP tools in 38.5 minutes, with every checkable quote found on its page (51 of 51). Its joints and Haas's O40001 reached **levels 2 and 3** in Daniel's Isaac Sim check, level 3 after a fix to where a program folder puts the tool, on the spindle's axis (decision 0035, update). Its mesh is worse than v3's: it cut the machine out of the photos with SAM alone, without drawn masks, and kept a generated pedestal under the base. Daniel rejected it in the dashboard for its mesh ("broken in multiple spots, out of place, and holes"), so requests reuse the approved v3. `haas/tm1@v3` (Nov 11, 2026) is a frame generated from three corner photos (the fourth is hidden by a sign and a stool), scaled by the cited 90 in width, with the head cut from it and labelled stand-ins for the saddle, the table with its chip guard, the spindle nose and the 10-pocket carousel; its X, Y and Z run the cited 30, 12 and 16 in at 200 ipm, the spindle to 4000 rpm, the carousel 36 degrees a pocket (decision 0034, accepted; [research note](docs/research/2026-11-11-haas-tm1-sources.md): Y is 12 in on Haas's 2002 addendum, 16 in on today's pages). A new check file runs every driven sliding joint through its travel. Daniel's Isaac Sim check of v2 (Nov 11, 2026): every axis reached its upper limit at 200 ipm and the carousel indexed by a pocket, but the head sank 100 mm; the exporter now holds sliding joints as stiffly as turning ones. His check of v3 reached **level 2**: the head holds within 0.014 mm, every axis reaches both ends of its travel within 0.01 mm, and the carousel indexes one pocket at a time. For its control, two of Haas's own example programs (O40001, a straight cut, and O40006, a contour with six arcs, from the 2023 mill manual) now run on the twin as printed: our own reader of Haas's G and M codes plans the axes at the cited 200 ipm rapids and the programs' feeds, from a zero return, with a labelled stand-in tool touched off on the twin (decision 0035, accepted; [research note](docs/research/2026-11-16-haas-mill-programs.md): which way the axes go, where home is, X home a stand-in). Daniel's Isaac Sim check (Nov 16, 2026) reached **level 3**: the tool tip stayed within 0.017 mm of the programmed path and every block's move arrived within 0.01 s of the plan; the head lags up to 1.84 mm along the path while rising at the rapid (logged). `haas/vf3@v1` (Nov 17, 2026) is the VF-3's enclosure generated from photos, scaled by its cited 78.8 in height, with labelled stand-ins inside for the saddle, the table, the head, the spindle nose and the trunnion (the TR160's sizes, its plate not yet read); the enclosure is hidden in the check files so the axes show. Its X, Y and Z run the cited travels at the cited rapid, and the trunnion tilts (A, plus or minus 120 degrees) and turns (B) at 80 degrees per second. Daniel's Isaac Sim check reached **level 2** (every axis to both ends within 0.01 mm or 0.01 degrees, the head holding within 0.019 mm). The Haas reader now takes A and B: rapids, a rotary feed at Settings 34 and 79's diameter, and the brakes; simultaneous 5-axis moves are refused (decision 0036, accepted; [research note](docs/research/2026-11-16-haas-vf3-and-trunnion-sources.md)). Haas's O40001 on the trunnion's platter and a labelled test program that tilts and turns the part reached **level 3** in Daniel's check (Nov 17, 2026): the tool tip within 0.021 mm of the path, A and B within 0.004 degrees of the plan. Which way +A and +B turn and where they home are stand-ins until the lab's jog. `igus/rebel6dof02@v1` (Nov 9, 2026) has seven parts on six turning joints, cut from a mesh generated from four sides of the arm, scaled by igus's 237 mm between joints 2 and 3, and posed as photographed with igus's ranges shifted to that pose (decision 0031, accepted). Daniel's Isaac Sim checks (Nov 10, 2026): a box-and-cylinder arm turns every joint through its range, and v1 reaches both ends of every range within 0.01 degrees. v1's flaws led to v2 and v3 (decision 0032, accepted): stiffer holding drives, the generator's loose bits and cable strands cut out, and parts that collide with each other. v2 held still under Daniel's pushes and did not fold through itself; in v3 the parts stop where they meet, it holds within 0.043 degrees, and Daniel found it "in a good spot" (Nov 10, 2026), with a wire or two and gaps at the backs of the joints left for later. For its control, a program in igus Robot Control's own XML now runs on the twin as joint moves at up to the cited 45 degrees per second, all joints of a move starting and stopping together (decision 0033, accepted; [research note](docs/research/2026-11-10-irc-programs-and-cri.md)). Daniel's Isaac Sim check of a labelled test program (Nov 10, 2026) reached **level 3**: every joint within 0.29 degrees of the plan at the cited 45 degrees per second, with no collisions; some parts of the mesh moving with the wrong joint in some motions are logged. The lab is to be asked for its own program. The hand on the arm is now its own 21 joints, 5 of them following, as labelled stand-ins on LinkerBot's right L20 model, since the generated hand contradicts the photos (`igus/rebel6dof02@v5`, Nov 17, 2026; decision 0037). The stand-ins pass through each other, and mimic followers are now written so they cannot blow up the simulation, which v4 did. Daniel's Isaac Sim check of v5 reached **level 2**: every joint reached its cited ends within 0.15 degrees. LinkerBot's own SDK calls (`finger_move`, `set_speed`) now run on the hand, turned into joint angles by the SDK's own table (decision 0038; [research note](docs/research/2026-11-17-l20-hand-sdk-and-models.md)). A labelled test grasp (the SDK's open and fist presets) reached **level 3** in Daniel's check (Nov 17, 2026): every joint within 0.86 degrees of the plan; the thumb passes through the fingers (logged). A scorer measures each twin against the plan's scorecard, including igus's own ROS model. The photos are filed by machine; the machine is cut out of each photo with SAM, a crop box or a drawn mask (decision 0029); and the tools the drill press's agent lacked are added (decision 0030, accepted: correct an issue, fit circles within a box or across any direction, mesh warnings in the preview, a dry run, uploads from several folders). Haas's manuals and pages are filed. The hand on the arm reads "LINKERBOT". Daniel photographed all three in Dr. Li's lab on Nov 5, 2026, and all three will be built, in the order arm, TM-1, VF-3, then the hand. Public sources: [research note](docs/research/2026-11-06-lab-machines.md). Video input follows once the photo results are acceptable; the next plan starts from [its hand-off](docs/video-plan.md), after the advisors' meeting of Nov 19, 2026 |
| The video plan: a cut-out drawing tool, a second agent run, then video input | **Plan approved and merged (PR #39, Nov 25, 2026); Phase 1, a tool to draw and correct cut-outs, done (PR #40, merged Nov 25, 2026); Phase 2, the second agent run, done (PR #41, merged Nov 26, 2026); Phase 3, video frames as photos, done (PR #42, merged Nov 30, 2026); Phase 4, SAM 2 tracking the machine across a video's frames, done (PR #43, merged Nov 30, 2026); frame picking from a track done (PR #44, merged Nov 30, 2026); `haas/tm1@v9`, with the carousel's shield, done and approved (PR #45, merged Nov 30, 2026); `haas/tm1@v10`, the agent's first build from video, rejected for its mesh (PR #46, merged Dec 7, 2026); the last two weeks, accepted by the advisors on Dec 3, 2026: three fixes, a third agent run from new landscape footage, then the final report; the three fixes built (Dec 7-8, 2026: the agent's frames, proposed frames and cut-outs shown on the job's page for review, the agent always showing the person its cut-outs, and a warning for a large patch like v10's); before the third run (Dec 8, 2026), the Isaac Sim runner and recorder no longer unhook each other, the agent's preview survives a stale patch, a box-only track is checked before picking, `inspect_geometry` gives the turn from the outline seen from above, and `set_scale_length` takes the span a cited height covers; the semester's final report drafted (Dec 8, 2026): [docs/final-report.md](docs/final-report.md); the third agent run done (Dec 8, 2026): `haas/tm1@v11`, built by the agent from Daniel's new landscape walkthrough in 49 minutes and 114 calls to its tools, levels 1-3 in Daniel's Isaac Sim check and **approved** ("Smoother mesh, good detail"), so requests now reuse it):** [docs/video-plan.md](docs/video-plan.md). A new agent tool, `pick_video_frames`, proposes a video's frames from a track: the clip cut into windows of time, each giving the sharp frame where the least of the machine runs off the frame. On the TM-1's portrait clip no frame holds the whole machine; the picks gave its right side, front-left corner (one of Daniel's own frames), left guard and back, and the person still names and reviews the views. `haas/tm1@v9` (Nov 30, 2026) is v8 with only the carousel's shield restored: the generated drum, which v8's carousel cut had taken, is kept on the frame and the stand-in carousel hangs under it, as the photos show; both validators are clean, and Daniel's Isaac Sim check reached **levels 1, 2 and 3** (the tool tip within 0.014 mm of O40001's path while cutting). Daniel approved v9 in the dashboard ("Best one yet for video and image inputs"), so requests now reuse it. A trial in scratch generated the TM-1 from one of Daniel's touched-up cut-outs, carried by SAM 2 to the other two frames: the meshes matched v3's photos as well as v8's or slightly better (mean silhouette IoU 0.763 to 0.775 against 0.754), from one cut-out instead of three. On Dec 2, 2026 a fresh agent session built `haas/tm1@v10` from the higher circle alone, with one cut-out tracked to the other frames, in 45.5 minutes: the right hold, no held-back file opened, and Daniel's Isaac Sim check reached levels 1 to 3 for its joints and program (the tool tip within 0.014 mm of O40001's path). He rejected it for its mesh: a patch hangs in the work area, the close frames gave a tall, narrow mesh, and its stand-ins are plainer than v9's. He also had to review the frame picks without seeing them; showing frames and cut-outs in the dashboard is the first of the fixes it found. Meta's SAM 2 now follows the machine through a walkthrough video from one prompt ([decision 0043](docs/decisions/0043-tracking-the-machine-across-a-videos-frames.md), accepted): only its weights were added (SAM 2.1 large, 898 MB, Apache-2.0), run by the transformers already in the generator's environment, and a 28-second 4K circle round the TM-1 tracks in about 90 s. Measured against Daniel's touched-up cut-outs of `haas/tm1@v8`'s three frames, his cut-out of any one frame, carried by SAM 2, matched his own on the other two at IoU 0.88 to 0.95, where SAM alone with the same boxes scored 0.53 to 0.83; a sign panel standing in front of the machine is kept where no prompted frame showed it. The agent's new tool `track_video_frames` gives the other frames the tracked mask as their cut-out. A video is now a source of photos ([decision 0042](docs/decisions/0042-a-video-as-a-source-of-photos.md), accepted): the dashboard's upload and the agent's `add_input` take an MP4 or MOV, a new tool shows its frames as a contact sheet with each frame's time and sharpness, and another files the chosen frame as a photo that cites the video and its time; the agent asks the person to review its picks. ffmpeg, found on the PATH, reads the frames; nothing was installed. `haas/tm1@v8` (Nov 30, 2026) is the TM-1 built from four frames of Daniel's two video circles of Nov 19, with his touched-up cut-outs and labelled stand-ins for the side guards and the pendant, which the frames did not show whole. Daniel's Isaac Sim check reached **levels 1, 2 and 3** (the tool tip within 0.014 mm of O40001's path); on v3's own photos its mesh matches within 0.007 of v3's on two and 0.049 under on the third. The generated shield around the tool carousel was cut away with the carousel, where v6 and v7 kept it, so Daniel rejected v8 in the dashboard and approved `haas/tm1@v7`, the first twin from video (the sides open, no pendant); the shield waits for the next TM-1 build. On Nov 25, 2026 a fresh Claude Code session rebuilt the Haas TM-1 from the same eight-photo dashboard job as `haas/tm1@v4`, now with the cut-out tool and the spec warnings: `haas/tm1@v5`, in 54 minutes. It corrected the three cut-outs itself and offered the drawing to Daniel, who declined; it stands on its own base with no shards, and Daniel's Isaac Sim check reached **levels 1, 2 and 3**. One wrong setting, the robot arm's softer holding drive, leaves the head 0.64 mm low and the tool tip 0.645 mm off Haas's O40001 path (v3: 0.017 mm). Daniel approved v5 in the dashboard; `haas/tm1@v6` is v5 with the mill's holding drive and nothing else, and holds the head within 0.014 mm at rest; in Daniel's Isaac Sim check (Nov 30, 2026) the tool tip stayed within 0.014 mm of O40001's path. Measured on one set of cut-outs, its mesh matches the photos about as well as v3's. A job's page in the dashboard now draws each photo's cut-out (SAM's box and points, and polygons and lines to add or remove, previewed in seconds), and the agent's `set_photo` takes the same edits ([decision 0041](docs/decisions/0041-drawing-and-correcting-a-cut-out.md), accepted). Rewritten as edits, `haas/tm1@v3`'s three script-made masks come back at IoU 0.992 to 0.999, and Daniel drew the same three photos in the dashboard in about 3 to 4 minutes (IoU 0.873 to 0.933 against v3's). The agent's preview and dry run now warn of the faults `haas/tm1@v4` was rejected for: a generated slab under the twin, shards in a stand-in's way, and no size checks. At the meeting of Nov 19, 2026 the advisors said yes to a tool to draw and correct cut-outs followed by a second agent run, approved video input, and accepted the scorecard as is ([decision 0039](docs/decisions/0039-the-scorecard.md)). Daniel's lab visit the same day found no one from the lab, so nothing was operated; his photos and 4K videos of the three machines are filed by machine. They show the VF-3's trunnion is a Haas TR160 (its plate) on a Classic Haas Control (its keys); the arm's files turned out to be of the lab's other ReBeL (01), not the twin's 02. |
| Shared platform (dashboard, backend, knowledge base) | Backend: pipeline contract, Input Router, orchestrator core (reuse, re-versioning, export before storing, reviews), JSON-file knowledge base, USD exporter (text or binary) + validator, image-to-3D generator adapter, an MCP server with 32 tools for the agent (photos and walkthrough videos, cut-outs and SAM 2 tracks, a spec of one spindle or of several parts, previews, dry runs), control logic (indexing programs, a manual machine's controls, igus Robot Control programs, LinkerBot SDK calls, Haas G and M codes), and a local FastAPI API, all tested. Dashboard: React + TypeScript pages for jobs (photo and video upload, cut-out drawing, the agent's frames, picks, tracks and cut-outs for review), twins with their sources, reviews and sources |
| Input pipelines | Pipeline B (photos and walkthrough videos, whose chosen frames become photos; decision 0042) turns one or several machine photos into a scaled body and spindle on a revolute joint (decision 0012), or into several parts on several joints with labelled stand-ins (decisions 0023, 0027), with facts cited from documents. Pipelines A, C, D are stubs returning cited HA5C fixture data, which since Phase 2 run only in the tests: until an owner's pipeline is in, its inputs are refused, and the owners can try theirs with `python -m moonwalkers.pipelines run` (decision 0021, [docs/pipeline-guide.md](docs/pipeline-guide.md)). Pipeline A's OCR, datasheet-parsing and graph-ingestion modules are now located in [backend/src/moonwalkers/pipelines/a/](backend/src/moonwalkers/pipelines/a/), but are not yet wired into the pipeline contract. All four have an owner (see [The four pipelines](#the-four-pipelines)) |

Everything below describes the **planned design**. Anything marked *candidate* or *to be researched* has not been decided by the team.

---

## What it does

1. A user uploads one of up to **eight input types** through a dashboard.
2. An **agent** checks the shared knowledge base: has this machine's twin already been built?
3. If yes, it reuses the existing twin. If not, it runs the right input pipeline, writes what it learns to the knowledge base, builds and inspects the scene, and validates it.
4. The result is exported as a `.usd` scene that opens in NVIDIA Omniverse.

### What "functional" means here

The goal is a twin that **behaves like the real machine, not just looks like it**. The definition, set by the team on Oct 5, 2026 and confirmed by our advisors, is both:

- **Moving parts** (articulation), and
- **Control logic** (how the machine is driven).

For example, a CNC machine's twin should have correct internals and behave like one in Omniverse, rather than being a hollow shell. The team has set this as the goal even though the semester may not leave time to deliver all of it; the requirements are written as if time is available.

Builds are expected to take a *reasonable amount of time*: not real-time, not exorbitant. For now there is no target time; the target is the result, and time metrics will come from testing.

Every fact attached to a twin (a spec value, a dimension, a manual) shows the user where it came from.

### The eight input types

| # | Input | Pipeline |
|---|---|---|
| 1 | Video of a facility walkthrough | B |
| 2 | Photos of machines / components | B |
| 3 | Photos of equipment nameplates | A |
| 4 | PDF product brochures / datasheets | A |
| 5 | Facility layout drawings | C |
| 6 | Schematic illustrations of machines | C |
| 7 | PDF product catalogs | D |
| 8 | Online product-catalog / technical-spec resources | D |

Each team member builds the pipeline for two inputs after the shared platform exists. Owners are listed under [The four pipelines](#the-four-pipelines).

---

## Architecture (planned)

### System context

Who and what the platform talks to. The aim is for an AI assistant or agent to drive the platform to create, edit, and submit twins. No specific AI model is named, because the model and agent runtime are still to be researched.

```mermaid
flowchart TB
  USER["Team member / user"]
  AIA["AI assistant / agent<br/>(model to be researched)"]
  IN["Input material<br/>video, photos, nameplates,<br/>brochures, drawings, catalogs"]
  PLATFORM["MoonWalkers platform<br/>dashboard, backend, agent,<br/>shared knowledge base"]
  WEB["Online catalogs and<br/>spec resources"]
  MODELS["AI / vision models<br/>(candidates, not decided)"]
  OMNI["NVIDIA Omniverse<br/>(opens the .usd twins)"]

  USER -->|"uploads, reviews twins"| PLATFORM
  AIA -->|"creates, edits, submits twins"| PLATFORM
  IN -->|"uploaded"| PLATFORM
  PLATFORM <-->|"lookups"| WEB
  PLATFORM <-->|"inference"| MODELS
  PLATFORM -->|"functional .usd scene"| OMNI
```

### Component view

The Input Router sends each upload to one of four pipelines. Every pipeline reports to the agent orchestrator, which reads and writes the shared knowledge base, calls the Functional Fidelity Builder, and exports the scene.

```mermaid
flowchart TD
  U["Team Member"] --> D["Dashboard"]
  D -->|"upload: 1 of 8 input types"| API["Backend API"]
  API -->|"create job + modality tag"| ROUTER["Input Router<br/>dispatch by modality"]
  ROUTER -->|"nameplate photo + brochure PDF"| PA["Pipeline A<br/>Nameplate / Doc OCR"]
  ROUTER -->|"video + machine photos"| PB["Pipeline B<br/>Visual Capture and Reconstruction"]
  ROUTER -->|"layout drawing + schematic"| PC["Pipeline C<br/>Drawing / Schematic Interpretation"]
  ROUTER -->|"catalog PDF + online resources"| PD["Pipeline D<br/>Catalog and Online Retrieval"]
  PA --> AG["Agent Orchestrator"]
  PB --> AG
  PC --> AG
  PD --> AG
  AG <-->|"GraphRAG read / write"| KG[("Shared Knowledge Base<br/>(Neo4j knowledge graph)")]
  AG -->|"tool call"| FUNC["Functional Fidelity Builder<br/>moving parts + control logic"]
  FUNC <--> KG
  AG -->|"assembled, functional scene"| EXP["Scene Export<br/>NVIDIA Omniverse .usd"]
  API --> STORE[("Job Store")]
  AG --> STORE
  EXP --> D
```

### Twin reuse: the request flow

The knowledge base is checked first so that a machine already modeled is never rebuilt.

```mermaid
flowchart TD
  S(["Upload received"]) --> ID["Identify the machine<br/>(model / serial number, catalog match)"]
  ID --> Q{"Twin already in<br/>the knowledge base?"}
  Q -->|"yes"| REUSE["Reuse existing twin<br/>and its metadata"]
  Q -->|"no"| BUILD["Run input pipeline,<br/>build scene, validate"]
  BUILD --> STORE["Write results and twin<br/>to the knowledge base"]
  REUSE --> OUT["Export .usd for Omniverse"]
  STORE --> OUT
  OUT --> E(["Show twin in dashboard"])
```

### Agent loop

```mermaid
sequenceDiagram
  actor Member as Team Member
  participant Dashboard
  participant API as Backend API
  participant Agent as Agent Orchestrator
  participant KG as Knowledge Graph
  participant Pipes as Pipeline Tools A-D
  participant Omni as Omniverse Export

  Member->>Dashboard: Upload input (1 of 8 types)
  Dashboard->>API: POST /jobs (input + modality)
  API->>Agent: Start job
  Agent->>KG: Has this machine's twin already been built?
  alt Found in KG
    KG-->>Agent: Existing twin + metadata reused
  else Not found
    loop Observe - Plan - Act - Render - Inspect
      Agent->>Pipes: Call pipeline tool for this modality
      Pipes-->>Agent: Structured result
      Agent->>KG: Write result via GraphRAG
      Agent->>Agent: Render + inspect scene state
    end
    Agent->>Agent: Check gates, incl. functional validation
  end
  Agent->>Omni: Submit final scene (.usd)
  Omni-->>API: Scene ready
  API-->>Dashboard: Job complete
  Dashboard-->>Member: Show functional digital twin
```

### The four pipelines

Each pipeline handles a pair of inputs and has one owner. The models named in each box are **candidates from the team's research**, not final choices.

```mermaid
flowchart TB
  subgraph PA["Pipeline A - Nameplate + Brochure (Ava Harken)"]
    A1["Nameplate photo"] --> A2["OCR: read model / serial #"]
    A3["Brochure / datasheet PDF"] --> A4["Document parsing: specs, part numbers"]
    A2 --> A5["Matched product identity"]
    A4 --> A5
  end
  subgraph PB["Pipeline B - Video + Photos (Daniel Sweet)"]
    B1["Facility walkthrough video"] --> B2["Segment + track objects"]
    B3["Machine / component photos"] --> B2
    B2 --> B4["Multi-view 3D reconstruction"]
    B4 --> B5["Posed 3D geometry"]
  end
  subgraph PC["Pipeline C - Layout + Schematic (Shankar Kiran Ragavender)"]
    C1["Facility layout drawing"] --> C2["Layout parsing: spatial placement"]
    C3["Machine schematic illustration"] --> C4["Schematic parsing: components, joints"]
    C2 --> C5["Structured geometry + kinematics"]
    C4 --> C5
  end
  subgraph PD["Pipeline D - Catalogs + Online (Sarkis Nazaryan)"]
    D1["Product catalog PDF"] --> D2["Catalog extraction"]
    D3["Online catalog / spec sites"] --> D4["Parts-data API + web search"]
    D2 --> D5["Catalog match + spec data"]
    D4 --> D5
  end
  A5 --> AG["Agent Orchestrator"]
  B5 --> AG
  C5 --> AG
  D5 --> AG
  AG --> KG[("Shared Knowledge Base")]
```

| Pipeline | Owner | Inputs | Candidate techniques (from research) |
|---|---|---|---|
| A | Ava Harken | Nameplate photos, brochures/datasheets | Ocean-OCR for scene text; document parsing |
| B | Daniel Sweet | Walkthrough video, machine/component photos | SAM 3 / SAM 2 for segmentation and tracking; VGGT for multi-view reconstruction |
| C | Shankar Kiran Ragavender | Layout drawings, schematic illustrations | Drawing/schematic interpretation to structured geometry and kinematics (approach not chosen) |
| D | Sarkis Nazaryan | PDF catalogs, online catalogs/specs | Catalog extraction; Octopart-style parts APIs for electronic components; web search for other equipment |

### Knowledge base schema (draft)

A draft of the entities and relationships the knowledge base would hold. It is a starting point for the SRS and will change. The `CONTROLLED_BY` and `HAS_JOINT` edges are what would let the Functional Fidelity Builder connect a machine's control logic to its physical structure.

```mermaid
flowchart LR
  M["Machine"] -->|"MANUFACTURED_BY"| MFG["Manufacturer"]
  M -->|"HAS_COMPONENT"| C["Component"]
  M -->|"IDENTIFIED_BY"| MN["Model / Serial Number"]
  M -->|"SOURCED_FROM"| DS["Data Source<br/>brochure, catalog, website"]
  M -->|"HAS_TWIN"| T["Prior Digital Twin<br/>reusable, avoids rebuild"]
  C -->|"CONTROLLED_BY"| CS["Control Signal / PLC Logic"]
  C -->|"HAS_JOINT"| K["Kinematic Joint"]
  MN -->|"MATCHES"| CAT["Catalog Entry"]
```

### Submission gates

The agent cannot submit a scene until it passes these checks. `FunctionalCheck` separates "looks right" from "behaves right in Omniverse".

```mermaid
stateDiagram-v2
  [*] --> Perceiving
  Perceiving --> InventoryLocked : every object declared
  InventoryLocked --> Editing : add / modify / remove component
  Editing --> Rendered : render after edit
  Rendered --> Editing : more edits needed
  Rendered --> FunctionalCheck : ready to validate behavior
  FunctionalCheck --> Editing : internals / behavior incorrect
  FunctionalCheck --> SubmitCheck : functions correctly in Omniverse
  SubmitCheck --> Editing : unmatched item found
  SubmitCheck --> Submitted : all items matched, functional, or acknowledged
  Submitted --> [*]
```

---

## Technology stack

**Decided Oct 16, 2026 (Option A).** Our advisors left the stack to us.

| Layer | Choice |
|---|---|
| Backend | Python, FastAPI |
| Task queue | Celery |
| Dashboard | React + TypeScript (barebones first) |
| Packaging | Docker |
| Knowledge base | Neo4j through its Python driver; the proof of concept uses a simple store behind the same interface |
| Output | OpenUSD (`.usd`) for NVIDIA Omniverse and Isaac Sim, targeting the most recent releases |
| AI model and agent runtime | Claude Code (Anthropic) first, through our MCP tools; other agents, such as Codex, later (advisors, Oct 22, 2026). The final product's model is still to be researched |

Two alternatives were considered in our Oct 6 research: an all-Python stack with a Gradio interface, and a Node/TypeScript backend with Python workers. The similar projects we reviewed (including two from Dr. Li's lab, AHa-3D, and NVlabs SAGE) are all Python-based. NVIDIA's Omniverse Web Viewer sample is React + TypeScript + Vite, so a live 3D view in the dashboard (a wish, not a requirement) is possible in principle. Isaac Sim's own livestream has no authentication or encryption, which matters for any shared deployment.

### Hardware notes

- For now we run a locally hosted instance on the team's own GeForce RTX 4090 (24 GB) under Windows 11.
- The latest Isaac Sim release is 6.2.0 (October 2026). Its requirements page lists Ubuntu 22.04/24.04 or Windows 11, a minimum of GeForce RTX 4080 (16 GB), and states that GPUs without RT Cores (A100, H100) are not supported.
- TRELLIS.2, one candidate image-to-3D model, lists a requirement of an NVIDIA GPU with at least 24 GB; its README says it was verified on A100 and H100 and tested only on Linux.

---

## Proof of concept

All three success levels met, and Phases 0-6 of [docs/poc-plan.md](docs/poc-plan.md) are done (Phase 6 merged Oct 20, 2026). The HA5C twin reached level 2 in Isaac Sim 6.2.0 on Oct 18, 2026, and level 3 on Oct 19, 2026. It was presented to the advisors on Oct 22, 2026, who approved the next step: the Grizzly T33901 drill press. It had to show that an AI agent can create a digital twin, in some capacity, from one input type. The report, with the results and the decisions behind them: [docs/poc-report.md](docs/poc-report.md). To run the dashboard: [docs/setup/dashboard.md](docs/setup/dashboard.md).

- **Input:** machine photos to start (video is required in the final product), sourced online until test photos from Dr. Li's lab arrive.
- **Subject:** the Haas HA5C rotary indexer: one well-known, relatively simple machine that has joints and control logic.
- **Success levels:** (1) a scaled 3D model with cited facts opens in Isaac Sim; (2) the spindle rotates on a joint; (3) an indexing program from the machine's manual drives the joint.
- **Also required:** a second request for the same machine reuses the stored twin and says so.
- **Human review:** expected in v1; later versions will let the user set how much human input is needed.

## Test data

The faculty advisor suggested a small, standardized test set: his own lab as a controlled capture environment (on Oct 22, 2026 the advisors said the lab's photos would come once the platform was further developed; by Nov 5, 2026 Daniel had photographed a ReBeL arm with a Realhand L20 hand, a Haas VF-3 and a Haas TM-1 there), plus product data from six websites (BHS, Inc.; Made-in-China.com; Wheeler Machinery Sales; Grizzly Industrial; MASCO; and a Haas Automation model guide). These sources vary in reliability; the marketplace site in particular needs spot-checking.

---

## Roadmap

Planned order of work. Green is done, yellow is current. No dates are committed yet. Functional fidelity was reached on the HA5C and the T33901 while the shared platform was built; Pipelines A, C and D are still with their owners, so integration stays open beside the lab's machines. Video starts once the photo results are acceptable (Nov 5, 2026).

```mermaid
flowchart LR
  R["Research"]:::done --> ARCH["Architecture, surveys,<br/>sketches and Figma"]:::done
  ARCH --> SRS["Requirements (SRS)"]:::done
  SRS --> POC["Proof of concept"]:::done
  POC --> INT["Integration<br/>shared platform + pipelines A-D"]:::active
  INT --> FUNC["Functional fidelity<br/>moving parts + control logic"]:::done
  FUNC --> LAB["The lab's machines from photos:<br/>evaluate on the standardized test set"]:::done
  LAB --> VID["Video input<br/>for Pipeline B"]:::active

  classDef done fill:#d4edda,stroke:#2f6f62,color:#1a1a1a
  classDef active fill:#fff3cd,stroke:#b8860b,color:#1a1a1a
  classDef next fill:#f1f1f1,stroke:#888,color:#1a1a1a
```

---

## Open decisions

| Decision | State |
|---|---|
| AI model and agent runtime | The proof of concept uses Claude Code through our MCP server (decision 0003); compatibility with other agents, such as Codex, comes later (advisors, Oct 22, 2026); what Codex needs is in [docs/poc-report.md](docs/poc-report.md), section 7. The final product's model is still to be researched |
| Owners for non-pipeline components | Deferred until the proof of concept works |
| Live 3D view in the dashboard | Wished for, not a requirement |
| Time targets for a build | None for now; metrics will come from testing |
| Using a "digital cousin" as a fallback (in the ACDC paper, an asset that does not model a specific real-world counterpart but keeps similar geometry and semantics) | Accepted by our advisors for later; not in the proof of concept |
| Spatial Web (HSML/HSTP) interoperability | Stretch goal |
| Milestone dates | To be defined |

Decided on Oct 16, 2026: the technology stack (Option A), Neo4j for the knowledge base, the product name, the pipeline-to-orchestrator data flow, the definition of "functional", and the proof-of-concept scope.

---

## Related work

- Fei-Fei Li's lab: *Automated Creation of Digital Cousins for Robust Policy Learning* (ACDC), [arXiv:2410.07408](https://arxiv.org/abs/2410.07408)
- Dr. Li's lab (GitHub organization): [Digital-Twin-Interoperability](https://github.com/Digital-Twin-Interoperability), including [isaac-sim-reconstruction-benchmark](https://github.com/Digital-Twin-Interoperability/isaac-sim-reconstruction-benchmark) and [Automated-Digital-Twin-Generation-Pipeline](https://github.com/Digital-Twin-Interoperability/Automated-Digital-Twin-Generation-Pipeline)
- [AHa-3D](https://github.com/KevinXu02/aha-3d) and [NVlabs SAGE](https://github.com/NVlabs/sage): similar scene-generation pipelines
- Knowledge graphs for functional twins: [arXiv:2606.03255](https://arxiv.org/pdf/2606.03255), which links a machine's control logic to its kinematic model through a knowledge graph
- Articulation from images, text, or point clouds: [Articulate-Anything (arXiv:2410.13882)](https://arxiv.org/abs/2410.13882) and [URDF-Anything (arXiv:2511.00940)](https://arxiv.org/abs/2511.00940)
- Candidate perception models: [SAM 3](https://ai.meta.com/research/sam3/), [VGGT](https://arxiv.org/abs/2503.11651), [Ocean-OCR](https://arxiv.org/pdf/2501.15558), [TRELLIS.2](https://github.com/microsoft/TRELLIS.2)
- Prior MoonWalkers work: *Enabling Interoperable Digital Twins for Collaborative Lunar Exploration*, IEEE Aerospace 2025, [DOI 10.1109/AERO63441.2025.11068549](https://doi.org/10.1109/AERO63441.2025.11068549)
- Platform documentation: [Isaac Sim requirements](https://docs.isaacsim.omniverse.nvidia.com/latest/installation/requirements.html), [NVIDIA Omniverse Web Viewer sample](https://github.com/NVIDIA-Omniverse/web-viewer-sample), [GraphRAG vs. vector RAG (Neo4j)](https://neo4j.com/blog/agentic-ai/vector-rag-vs-graphrag/)

---

## Team

California State University, Northridge (CSUN), Computer Science capstone.

| Name | Role |
|---|---|
| Daniel Sweet | Technical lead; Pipeline B (video + machine/component photos) |
| Ava Harken | Product owner; Pipeline A (nameplates + brochures/datasheets) |
| Sarkis Nazaryan | Pipeline D (PDF catalogs + online catalog/spec resources) |
| Shankar Kiran Ragavender ("Kiran") | Pipeline C (layout drawings + schematics) |

**Course instructor:** Professor Xunfei Jiang

**Advisors and stakeholders:**

- Dr. Bingbing Li, faculty advisor and project stakeholder (Associate Director of ARCS; Associate Professor, Manufacturing Systems Engineering and Management, CSUN)
- Dr. Thomas Lu, senior researcher at NASA JPL; advisor to the team and a project stakeholder

---

## Repository contents

| Path | What it holds |
|---|---|
| `CLAUDE.md` | Project instructions for Claude Code (rules, layout, commands, workflow) |
| `.claude/settings.json` | Shared Claude Code permissions (tests, commits, and PRs allowed; installs ask first) |
| `.mcp.json` | Registers the `moonwalkers` MCP server, so Claude Code can drive the platform (decision 0013) |
| `.github/` | The PR template; `labeler.yml` and the `auto-label.yml` workflow, which label every PR; `release.yml`, which sorts generated release notes by those labels ([docs/releasing.md](docs/releasing.md), decision 0040) |
| `docs/methodology.md` | How we work: research, decide, build, verify, document |
| `docs/agent-procedure.md` | How the agent builds a twin with the MCP tools |
| `docs/poc-plan.md` | Proof-of-concept phases and checkboxes |
| `docs/poc-report.md` | The proof of concept's report: results per success level, the per-run record, the decisions behind them, limits |
| `docs/drill-press-plan.md` | The integration phase's plan: the Grizzly T33901 drill press, phase by phase |
| `docs/pipeline-guide.md` | For the owners of Pipelines A, C and D: the contract, `create_pipeline()`, and trying a pipeline on the T33901 manual |
| `docs/decisions/` | Decision records (stack, PoC scope, agent, contract, knowledge base, generator, Phase 0 tooling, KB store, twin reuse and versioning, USD export, generator setup, Pipeline B method, MCP server, API and dashboard, twin reviews, indexing programs, sliding joints and chains, springs, stops and locks, coupled motion, contract v0.2.0, how Pipelines A, C and D run) |
| `docs/worklog/` | Dated work entries |
| `docs/research/` | Research notes and the project context file |
| `docs/setup/` | Setup guides: **[team-setup.md](docs/setup/team-setup.md), where a new teammate starts** (clone, tools, tests, branches); Daniel's Windows machine, Hugging Face, the image-to-3D generator, the Isaac Sim check, and running the dashboard |
| `backend/` | Python package `moonwalkers` (`uv` project, Python 3.12): the shared pipeline contract and its JSON Schema, knowledge base and reviews (`kb/`), orchestrator and Input Router (`orchestrator/`), pipeline stubs (`pipelines/`), USD exporter and validator (`usd/`), image-to-3D generator adapters (`generators/`), Pipeline B (`pipelines/b/`), indexing programs (`control/`), run folders and job status (`workspace/`), the MCP server (`mcp/`), the API (`api/`), and tests |
| `dashboard/` | Vite + React + TypeScript dashboard: jobs, twins with their sources and reviews, sources (see `dashboard/README.md`) |
| `data/` | Local test data and outputs (gitignored except its README) |

More source code arrives phase by phase; see `docs/poc-plan.md`. Commands to install, test, and run
everything are in the "Commands" section of `CLAUDE.md`.

## License

No license has been chosen yet for this repository. Until one is added the default copyright applies, meaning no one else may reproduce, distribute, or create derivative works from the code.
