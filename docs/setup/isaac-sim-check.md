# Checking an exported twin in Isaac Sim 6.2.0

Purpose: confirm by eye that an exported twin opens in Isaac Sim at the right size and that its
joint moves. Phase 2 does this with the synthetic box-and-cylinder test twin. Phase 3 repeats it
with the HA5C (section 6), and Phase 6 runs an indexing program on it (section 7). The files have
already passed both validators (our own and NVIDIA's asset validator), so this step checks what
only the simulator can show.

## 1. Install Isaac Sim 6.2.0 (once)
Steps quoted from the install page
(https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/install_workstation.html) and the
download page (https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/download.html), both
read 2026-10-17:

1. Download `isaac-sim-standalone-6.2.0-windows-x86_64.zip` from the download page's "Windows" link.
   It is 10.53 GB (the server's reported size on 2026-10-17).
2. Optional integrity check in PowerShell. The download page lists the MD5
   `86dabd127e9e8c225c239b41a8e3909b`:
   ```powershell
   Get-FileHash -Algorithm MD5 .\isaac-sim-standalone-6.2.0-windows-x86_64.zip
   ```
3. Unzip into `C:\isaacsim`, the folder the install page uses:
   ```powershell
   mkdir C:\isaacsim
   tar -xvzf "isaac-sim-standalone-6.2.0-windows-x86_64.zip" -C C:\isaacsim
   ```
4. "On Windows, double click `post_install.bat`."
5. "On Windows, run `isaac-sim.bat`." "The first run of the Isaac Sim app takes some time to warm up
   the shader cache", and the window "can take 5-10 minutes to complete."

## 2. Make the test files
From `backend/` (run `2026-10-17_run-001` already exists):

```powershell
uv run python -m moonwalkers.usd.primitive_twin ../data/machines/moonwalkers-testindexer/runs/<run>
```

This writes `spin.usda`, `quarter_turn.usda` and `RUN.md` into the run folder.

## 3. Check `spin.usda`
1. Open the file in Isaac Sim with **File > Open**. This is the usual Omniverse menu; the 6.2 install
   page does not describe opening files, so it is not confirmed there.
2. Before pressing Play you should see:
   - a grey box (the body), 0.20 m along X, 0.16 m wide and 0.16 m tall;
   - an orange 8-sided cylinder (the spindle) sticking out of the box's +X face: 0.06 m across and
     0.06 m long, with its axis 0.10 m above the bottom of the box.

   If everything looks about 100 times too big or too small, the units are wrong; please report it.
3. Press **Play**. Expected:
   - the spindle turns about the X axis at 30 degrees per second, one full turn every 12 seconds;
   - the box stays still (it is fixed to the world);
   - nothing falls.
4. Press **Stop**.
5. Optional: select `/moonwalkers_testindexer/joints/spindle_rotation`. In the Property panel, the
   angular drive's target velocity should read 30. USD shows angles in degrees (Isaac Sim
   conventions page). Set it to -90 and press Play: the spindle should turn the other way, three
   times faster.

## 4. Check `quarter_turn.usda`
Open it and press **Play**. Expected: the spindle turns 90 degrees and then holds still. With the
current drive tuning this took about two seconds on 2026-10-17 (Daniel's estimate).

## 5. Record what you saw
In the run folder's `RUN.md`, under "Isaac Sim check", note:
- the Isaac Sim version;
- what each file did;
- any errors or warnings shown in Isaac Sim's console (copy the text);
- the success level reached by the test twin: 1 = opens at the right size, 2 = the joint rotates.

Screenshots stay in the run folder (not in git); describe them in the worklog.

## 6. Phase 3: check the HA5C twin
Files in `data/machines/haas-ha5c/runs/2026-10-17_run-003/`. All three are the stored twin
`haas/ha5c@v2`; they differ only in the spindle's drive:
- `twin.usdc`: the spindle holds at 0 degrees;
- `checks/spin.usdc`: the spindle turns at 30 degrees per second;
- `checks/quarter_turn.usdc`: the spindle turns to 90 degrees and holds.

They are binary USD (decision 0012). Open them with **File > Open**, as before.

1. **Before Play (success level 1).** Open `twin.usdc`. You should see:
   - a grey HA5C body with the motor housing on one side, the handle on top and a lever sticking
     out sideways, as in the Haas UK photo;
   - a short orange cylinder with a bore (the spindle nose) at the front, pointing along +X. The
     black six-screw disc around it is part of the grey body (decision 0012, Daniel's choice).

   Expected sizes (from `RUN.md`):
   - about 0.22 m along X, 0.38 m along Y and 0.20 m tall;
   - the base at height 0 and the spindle axis 0.1016 m (4 in) above it;
   - the nose about 0.065 m across.

   For comparison, the Haas drawing gives 15.32 in (0.389 m) for the width and 8.3 in (0.211 m) for
   the height including the handle. If the model looks 100 times too big or too small, the units
   are wrong.

   Measuring by hand is approximate. The measuring tool snaps to vertices, edges or surfaces, and
   its lines are not axis-aligned. On 2026-10-18 Daniel's width and height came within 0.02 in of
   the computed sizes, but a depth line stopped short of the back. The exact sizes are in `RUN.md`.
2. **Play `twin.usdc`.** Nothing should move or fall. The console should no longer warn that the
   stage "has no usable time-code range" (decision 0010, Phase 3 update). Please copy any warning
   that mentions `/haas_ha5c`.
3. **Play `checks/spin.usdc` (success level 2).** The spindle should turn about X at 30 degrees per
   second, one turn every 12 seconds, while the body stays still. The nose is nearly round, so the
   turning can be hard to see. Watch the bore's rim and any small bumps on the nose. A wireframe
   view also shows the triangles moving, though the menu for it in 6.2 is not confirmed. The joint
   is `/haas_ha5c/joints/spindle_rotation`; its angular drive's target velocity should read 30.
4. **Play `checks/quarter_turn.usdc`.** The spindle should turn 90 degrees and hold. It settled in
   under a second on 2026-10-18 (Daniel's estimate). The drive's target position should read 90.
   Once the nose has turned, small black gaps show around it. They are expected: the cut edges no
   longer meet once the slightly out-of-round nose turns, about 1 mm apart and up to 2.8 mm after
   90 degrees (decision 0012).
5. **Look for collisions between the parts.** The body's convex collider overlaps the back of the
   spindle. Jointed parts should not collide (decision 0010, Phase 3 update). If the spindle
   shakes, drifts or is pushed out of place, please report it.
6. **Record** what you saw in `2026-10-17_run-003/RUN.md` under "Isaac Sim check": the version,
   what each file did, any console warnings about our files, and the success level (1 or 2). The
   file is at `data/machines/haas-ha5c/runs/2026-10-17_run-003/RUN.md`. `data/` is gitignored, so
   VS Code's search may skip it: open it from the Explorer, or send your notes to Claude Code to
   add.

**Result on 2026-10-18 (Daniel):** level 2, with no errors, no time-code warning and no collisions.
The seam gaps from step 4 were seen. Details: `docs/worklog/2026-10-18.md`.

**Since Phase 5:** after a check, a person can record the decision as a review of that twin version
in the dashboard: approve or reject, with what was seen as the reason (`docs/setup/dashboard.md`,
decision 0015). A rejected version is no longer reused.

## 7. Phase 6: an indexing program drives the spindle (success level 3)
The program is the manual's Example #5, in its subroutine form:
- index 90° at 80 °/s and slow-feed 15° at 25 °/s, three times;
- then return home.

It runs on HA5C v3, with a 1 s pause after each move. The folder is
`C:\Users\Daniel Sweet\Desktop\MoonWalkers---Multimodal-Digital-Twin-Agent-Platform\data\machines\haas-ha5c\programs\2026-10-18_ha5c-manual-example-5-subroutine_v3\`.
Its `PROGRAM.md` lists every move with its start and end times. The method is decision 0016.

1. **Open the file.** In Isaac Sim 6.2.0, File > Open that folder's `program.usdc`. The orange
   part is the spindle.
2. **Start the runner.** Open `run_program.py` from the same folder in a text editor (VS Code or
   Notepad), select all and copy. In Isaac Sim, go to Window > Script Editor, paste it, and click
   **Run** at the bottom. The editor's output should show:
   - `'ha5c-manual-example-5-subroutine' on /haas_ha5c/joints/spindle_rotation: 15 points over
     16.112 s`;
   - `driving the joint(s) on each physics step through simulation_manager; press Play` (or
     `omni.physx`).
3. **Press Play.** The output prints `first physics step at t = ...`. The spindle should then:
   - turn a quarter turn quickly;
   - pause about 1 s;
   - turn slowly by 15° (0.6 s);
   - pause, and do both twice more;
   - at about 11 s, turn back 315° to where it started, and stop at about 15 s.

   The output prints `finished at 16.112 s, target 0.000 deg`.
4. **Run it again.** Stop, then Play, runs it again from the start, and the runner prints its lines
   again, marked `(run 2)` and so on. Running the pasted script again replaces the earlier runner.
   (Folders written before 2026-10-19 hold a runner that prints only on the first run; the joint
   still moves on every run.)
5. **Optional: no script.** Open `program_native.usdc` from the same folder in a new Isaac Sim
   session, so that no runner from step 2 is still registered, and press Play without running the
   script. The spindle should make the same moves: Isaac Sim 6.2.0 follows time-sampled drive
   targets by itself (checked on 2026-10-19).
6. **Optional: Example #3** (a four-hole, then a five-hole pattern: four 90° and five 72° indexes
   at 270 °/s, 11.7 s). The folder is `...\programs\2026-10-18_ha5c-manual-example-3_v3\`; repeat
   steps 1 to 4 there.
7. **Record what you saw** in the folder's `PROGRAM.md`, under "Check in Isaac Sim (fill in)", or
   send it to Claude Code to add:
   - the runner's output lines;
   - whether the moves and pauses matched the timeline;
   - where it stopped;
   - the native file's result.

**Result on 2026-10-19 (Daniel):** level 3, with no errors.
- The runner used `simulation_manager`, printed its first physics step at t = 0.017 s and finished
  at 16.112 s, target 0.000°. The spindle followed the timeline, and Stop, then Play, ran it again.
- `program_native.usdc` (step 5, in a new session) made the same moves with no script and
  stopped where it started.
- Example #3 (step 6) was not checked.
- In a third session the native file was played again, with no errors. By eye, the two files play
  identically.

**To try the changed runner** (it prints its lines on every run), use the folders written on
2026-10-19: `...\programs\2026-10-19_ha5c-manual-example-5-subroutine_v3\` and
`...\programs\2026-10-19_ha5c-manual-example-3_v3\`. Follow steps 1 to 4 in each. On the second
Play the output should print `first physics step at t = ... (run 2)`.

Details: decision 0016, "Isaac Sim check", and the folder's `PROGRAM.md`.

**Acceleration and the mill's signals (decision 0026, not checked yet).** Folders written from
2026-11-02 add three things, in the same steps 1 to 4:
- the moves speed up and slow down;
- the runner prints when the CNC relay closes and opens, and shows it in the joint's "CNC relay
  (to the mill)" attribute (Property panel, "Raw USD Properties");
- in a step-mode folder (`...\programs\2026-11-02_ha5c-manual-example-3_v3\`), tick "Hold for
  Cycle Start" on the joint before Play, then tick "Cycle Start" at each wait.

Use `...\programs\2026-11-02_ha5c-manual-example-5-subroutine_v3\` for auto continue.

**If nothing moves on Play:**
- If no `first physics step` line was printed, the callback did not fire. In the pasted script,
  change `API = "auto"` near the top to `API = "omni.physx"`, run it again, and press Play.
- If the line was printed but the spindle still does not move, copy the output, plus any red
  errors in the console.

## 8. Drill-press plan, Phases 1 and 2: the box-and-cylinder drill press
A stand-in for the Grizzly T33901 made of boxes and cylinders (`docs/drill-press-plan.md`,
Phase 1). It has eight parts on seven joints, and its sizes come from the manual where it gives
them. Since Phase 2 its joints state their behaviour in contract v0.2.0 (decision 0020). The
current files are in
`C:\Users\Daniel Sweet\Desktop\MoonWalkers---Multimodal-Digital-Twin-Agent-Platform\data\machines\moonwalkers-testdrillpress\runs\2026-10-23_run-003\`.
Its `RUN.md` repeats what to look for in each file and has room for your notes. Earlier runs, both
checked on 2026-10-23: `...\runs\2026-10-23_run-002\` (the first check's fixes) and
`...\runs\2026-10-22_run-001\` (the first check).

**What changed in run-003** (Phase 2). The physics was compared with run-002's, written at the
same time: `all_motions` is the same, and every other difference is one of these three.
- **The handles follow the quill in every file,** as on the machine. Before, they were linked only
  in files 5 and 6. So in files 3 and 4 the handles now turn as the quill moves.
- **The table is locked at its drawn pose in files 1 to 6,** by its lock handles, as in the
  contract. Before, soft default drives held it, and the height could sag.
- **In `table_free` the table drops** once its locks are loosened (your direction, 2026-10-23:
  a similar drill press's table fell). Before, its height was held.

To make them again (from `backend/`):
`uv run python -m moonwalkers.usd.primitive_drill_press ../data/machines/moonwalkers-testdrillpress/runs/<run>`.

**What you will see.**
- The grey part is the frame: base, column, and one box standing in for the head and motor.
- The orange parts move:
  - the quill, with the 8-sided chuck below it;
  - the hub on the right of the head, with its three handles;
  - the column rack and collar;
  - the bracket with its crank;
  - the table arm and the table.
- The front faces +X, and the operator's right is +Y.
- On Play, parts with a stored start, such as the quill at full depth or the raised table, jump
  there on the first physics step. Before Play the file can only show them where they are drawn.

**Two tools for every file.**
- **Pushing a part:** while the simulation runs, hold **Shift** and drag a part with the left mouse
  button. The Physics settings' "Mouse Interaction" section turns it on or off.
- **Measuring:** before Play, open `record_joints.py` from the folder in a text editor, copy it
  all, and paste it into Window > Script Editor, then click **Run**.
  - It prints `will record /moonwalkers_testdrillpress ...`.
  - After Play it prints `recording ... to ...\recordings\<file>_<time>.csv`. The file holds every
    joint's position over time, in radians or metres.
  - Run it again for each file you open. Please send the CSV files, or note their names.
  - In run-001 it printed `cannot read the joints` instead and wrote nothing (fixed in run-002).

**The files, one at a time** (File > Open, then Play):
1. `spindle_spin.usdc`: the spindle turns at 340 RPM, the lowest cited speed. At 60 frames a second
   it may look slow or even backwards, because each frame is close to its 8-sided symmetry. Nothing
   else moves.
2. `spindle_spin_slow.usdc`: the spindle turns slowly (30°/s), clockwise seen from above, without
   a push.
3. `quill_spring_return.usdc`: the quill jumps to 3-1/4 in down, and the spring returns it to the
   top, where it stays. Since run-003 the handles turn back with it.
4. `depth_stop.usdc`: the quill is fed down and stops at a depth stop 1-1/2 in (38 mm) down, short
   of its full travel. At the top it already sticks 1.38 in out of the head, so it ends 2.88 in out.
   Since run-003 the handles turn about 124° as it goes down.
5. `handles_follow_mimic.usdc`: as file 3, and the handles turn back 270° as the quill rises.
   Shift+drag a handle: the quill moves too. A push on the quill itself barely moves it, because
   through the coupling the handles' lever is about 10 times stronger.
6. `handles_follow_rack_pinion.usdc`: the same coupling, written another way. The handles should
   turn back with the quill, the same way as in file 5.
7. `table_free.usdc`: since run-003, the table starts 0.15 m up and drops to the bottom of its
   travel on Play. Then Shift+drag the table:
   - it slides up and down (run-002 held the height instead);
   - it swings around the column;
   - it tilts up to 45° each way;
   - it turns about its centre.
8. `table_locked_drive.usdc`: the table starts raised 0.15 m, swung 30°, tilted 30° and turned 45°,
   and holds there. Shift+drag it hard, and note whether it gives.
9. `table_locked_limits.usdc`: the same pose, held by limits instead. It should not move at all.
10. `all_motions.usdc`: all of it at once. The spindle turns, the quill rises with the handles
    turning, and the table holds its pose.

**What to send back** (or write in `RUN.md`):
- for each file, what moved and how, and anything that shook, drifted or flew apart;
- which coupling worked: the mimic (file 5), the rack and pinion (file 6), both or neither;
- which lock held better (files 8 and 9);
- any errors or warnings in the log, or the log's file name, so Claude Code can read it;
- the CSV recordings.

**Result of the first check (run-001, Daniel, 2026-10-23).** Isaac Sim 6.2.0, Kit 110.4.0 build
386251. Nothing shook, drifted or flew apart.
- **As expected:** files 1, 3, 4, 5, 8, 9 and 10's table.
  - The depth stop ended at the 2.88 in expected.
  - The mimic moved the quill when a handle was pushed.
  - The equal-limit lock held completely; the drive lock gave a little.
- **Three problems, fixed in run-002:**
  - **Files 2 and 10's slow spindle** turned only while pushed. [INFERENCE] PhysX put the
    articulation to sleep. The files are now written with sleep turned off.
  - **File 6's rack and pinion** jammed. The quill did not rise, and the handles moved only a
    little. [INFERENCE] Its ratio's sign was reversed; it is written with the other sign now.
  - **File 7's table height** sagged on Play and could be pushed. It was held by a soft drive, and
    is now held by equal limits.
- **The recorder** wrote nothing: "Failed to get a valid attached USD stage id from PhysX
  simulation". It now uses Isaac Sim's own physics view.

**Result of the re-check (run-002, Daniel, 2026-10-23).** All three fixes work:
- the slow spindle turns on its own (files 2 and 10);
- the rack and pinion follows the quill like the mimic (file 6);
- the free table's height holds while it swings, tilts and turns (file 7).

**The fixed recorder works** (Daniel, 2026-10-23, `all_motions.usdc`). Run-001's old copy cannot read
the joints, so use the copy in `2026-10-23_run-002` or later:
1. Open any file from that folder, for example `all_motions.usdc`.
2. Paste that folder's `record_joints.py` into Window > Script Editor and click **Run**.
3. Press Play for a few seconds, then Stop.
4. The output should print `recording ... to ...\recordings\all_motions_<time>.csv`, and the folder
   should hold that file.

**Re-check for run-003** (Phase 2, about ten minutes):
- file 7 (`table_free`): the table drops on Play, then slides, swings, tilts and turns when pushed;
- files 3 and 4: the handles turn with the quill;
- file 10 (`all_motions`): the same as in run-002;
- one recording of file 7, if you can, to measure the drop.

**Result of the run-003 re-check (Daniel, 2026-10-24).** Isaac Sim 6.2.0, Kit 110.4.0 build 386251;
two sessions, 0 errors (`kit_20261024_010941.log`, `kit_20261024_011630.log`).
- **File 7:** "upon hitting play the table does indeed drop".
- **Files 3 and 4:** the handles turn with the quill.
  - `quill_spring_return` "acted like always, the quill retracts up when the handles are not being
    pulled down".
  - `depth_stop`: "it extended the quill down and the handles pulled it back up, but when released
    it went back down". That is as designed: its feed drive takes the quill to the stop in place of
    the spring, and a handle lifts it through the two-way link.
- **File 10:** "the same as before". File 2 turned as before.
- Files 5 and 6 were opened too. Files 1, 8 and 9 were not, and no recording was made. Run-003's
  `RUN.md` holds the full record.

## 9. Drill-press plan, Phase 6: the T33901's controls (success level 3)
`grizzly/t33901@v7` (run `2026-10-30_run-001`) carries the manual's controls (decision 0025):
- the keyed switch;
- the twelve speeds;
- the operator's downfeed handles, in two scenarios and live from the Property panel.

Its depth stop and nut are set at 43 mm, where the photos show them. The folder is
`C:\Users\Daniel Sweet\Desktop\MoonWalkers---Multimodal-Digital-Twin-Agent-Platform\data\machines\grizzly-t33901\runs\2026-10-30_run-001\programs\operator-controls\`.
Its `PROGRAM.md` lists the rules, the stand-ins and every step's time.

1. **Open** that folder's `controls.usdc` (File > Open).
2. **Start the recorder, then the runner.** Window > Script Editor:
   - paste the whole of `record_joints.py` from the folder and click **Run**;
   - then paste the whole of `run_controls.py` and click **Run**. It prints `grizzly/t33901@v7:
     scenarios drilling-stroke, no-key-no-start, live; ...` and `driving the joints on each
     physics step through simulation_manager; press Play`.
3. **Find the controls.** In the Stage window, select `Controls` under `grizzly_t33901`. The
   Property panel shows the group "MoonWalkers controls" with:
   - "Plugged in", "Disabling key in", "ON/OFF paddle up" and "Pull the downfeed handles";
   - "Spindle speed (RPM)" (a list of the twelve), "Pull speed (mm/s)" and "Scenario on Play";
   - a second group "set by run_controls.py": "Motor running", "Spindle RPM commanded" and "Last
     message".

   They may sit under "Raw USD Properties". Where Isaac Sim shows custom attributes is not
   confirmed yet. Leave "Scenario on Play" at `drilling-stroke`.
4. **Press Play.** The console prints each step, and the panel's boxes tick as the scenario goes:
   - **t = 0:** speed 790 RPM, power connected, key in, paddle up, "motor starts". The chuck comes
     up to 790 RPM in 1 s, a stand-in. At 13 turns a second it may blur, or seem to turn slowly
     backwards, as fast wheels do on video.
   - **t = 2:** the quill goes down 30 mm in about 1 s, and the handles turn with it.
   - **t = 3 to 12.5:** the cut, 1.34 mm/s. The quill reaches the depth stop at about 12.1 s,
     where the nut meets the bracket.
   - **t = 13.5:** "release the handles", and the spring returns the quill. It may bounce, as v3-v6
     did.
   - **t = 18.5:** paddle down, "motor stops". The spindle coasts to a stop by about 23.5 s.
   - **t = 24.5:** key out, unplugged, then "scenario finished; the Property panel's controls are
     live".
5. **Then use the panel yourself:**
   - tick "Plugged in", then "ON/OFF paddle up" without the key. The console says "the motor does
     not start", quoting p. 6;
   - untick the paddle, tick the key, tick the paddle: "motor starts";
   - pick another speed while plugged in. It is refused, quoting p. 30, and the list goes back to
     790;
   - unplug, pick 340, plug in and start: the chuck turns more slowly;
   - tick "Pull the downfeed handles": the quill goes down at the pull speed to the stop. Untick
     it, and the spring returns the quill.
6. **The other scenario.** Stop, set "Scenario on Play" to `no-key-no-start`, and press Play. The
   paddle goes up at t = 0, but the spindle stays still. At t = 4, with the key in, it starts; it
   stops at t = 7 and coasts down. Stop, then Play, always starts over.
7. **Recordings** go to the folder's `recordings/`, named after the scenario, for example
   `controls_drilling-stroke_<date>_<time>.csv`. They now hold each joint's velocity too. Claude
   Code measures one with `uv run python -m moonwalkers.control compare <csv>
   <folder>/trajectory_drilling-stroke.json`.
8. **Report** what each scenario and the panel did, and which recordings to read.

**Result on 2026-10-31 (Daniel, v7):** the switch, the speeds (790, 1420 and 2860 RPM held
exactly) and both scenarios ran as planned. The live controls work under "Raw USD Properties". The
quill swung about the hand (±12 mm, about every 2.8 s) and bounced on release: the stand-in hub's
placeholder inertia, reflected through the link (decision 0025, "Isaac Sim check").

**Re-check of v8** (run `2026-10-31_run-001`): the quill's spring is now simulated on the downfeed
handles, where the T33901 has its spring (decision 0025, update of 2026-10-31). Use
`...\runs\2026-10-31_run-001\programs\operator-controls\` and repeat steps 1 to 4 with
`drilling-stroke`, with the recorder running. The quill should:
- follow the hand: down 30 mm by t = 3 s, then slowly to the stop by t = 12.5 s, with no swing;
- rest on the stop until t = 13.5 s;
- return to the top in a fraction of a second when released, without bouncing.

Then open `...\runs\2026-10-31_run-001\checks\spring_return.usdc` with that run's
`record_joints.py`, press Play, and stop after a few seconds. The quill jumps to the stop and the
spring brings it home, now without the bounces v3-v7 had.

**If the panel shows no "MoonWalkers controls":** the scenarios still play from the console, so
report that. **If nothing moves on Play:** as in section 7, set `API = "omni.physx"` near the top
of the pasted runner.

## 10. Lab plan, Phase 3: an iRC program drives the ReBeL arm (success level 3)
The program is a labelled test program in igus Robot Control's own XML (decision 0033), not the
lab's: from the photographed pose, each joint alone out and back at 45 °/s (joint 1 back at half
speed), then all six together at half speed, and home. It runs on `igus/rebel6dof02@v3`, which
holds with its stiff drive and collides with itself, as the twin does. The folder is
`C:\Users\Daniel Sweet\Desktop\MoonWalkers---Multimodal-Digital-Twin-Agent-Platform\data\machines\igus-rebel6dof02\programs\2026-11-10_rebel-test-joint-moves_v3\`.
Its `PROGRAM.md` lists the 16 moves with their start and end times (24.36 s in all), in iRC's
angles and the twin's.

1. **Open the file.** File > Open that folder's `program.usdc`. The arm opens in its photographed
   pose.
2. **Start the runner.** Paste the whole of `run_program.py` from the folder into Window > Script
   Editor and click **Run**. It prints one line per joint (`'rebel-test-joint-moves' on
   .../joint1: 1080 points over 24.356 s`, and so on) and the physics API.
3. **Start the recorder.** In a second Script Editor tab, paste `record_joints.py` from the same
   folder and click **Run**. It prints the articulation it will record.
4. **Press Play** and let it run about 30 s. The arm should:
   - turn its base to one side (+45°), across to the other (-45°), and back slowly;
   - lean the upper arm back and return; raise the forearm and return;
   - turn the forearm, tilt the hand, turn the hand, each out and back;
   - from about 19.8 s, move all six joints together, every joint starting and stopping at the
     same moment, then go home by 24.4 s.

   The runner prints `finished at 24.356 s` once per joint. Then press Stop; the recorder writes
   `recordings\program_<date>_<time>.csv` in the folder and prints its path.
5. **Watch for collisions:** a joint that stops short of a move while the others go on is parts
   meeting (as v3's spin check did at joint 2's +78.9°), not a drive fault. Note which move.
6. **Optional: no script.** In a new Isaac Sim session, open `program_native.usdc` and press Play
   without the runner. It should make the same moves, trailing slightly.
7. **Send Claude Code** the recording's path and what you saw. It runs
   `uv run python -m moonwalkers.control compare <recording.csv> <folder>\trajectory.json`: each
   joint's largest distance from the plan, where it ended, its top speed against 45 °/s, and when
   each move's joints all arrived.

**If nothing moves on Play:** as in section 7, set `API = "omni.physx"` near the top of the pasted
runner.

**Result (Daniel, 2026-11-10, Isaac Sim 6.2.0): level 3.** With the runner (`simulation_manager`,
first physics step at t = 0.017 s), every joint stayed within 0.29° of the plan, reached 45.00 °/s,
and ended within 0.02° of the photographed pose; every move's joints arrived 0.07-0.09 s before its
planned end (counted at 0.5°, inside the deceleration). "program.usdc had no collisions".
`program_native.usdc` "did the same motions and looked good", trailing by 0.83-1.01°. Seen and
logged: "some motions cause certain parts of the mesh to move where it shouldn't have" (v3's cut
list [INFERENCE]). The record is the folder's `PROGRAM.md`.

## 11. Lab plan, Phase 4: the Haas TM-1's axes, spindle and carousel (success levels 1 and 2)
`haas/tm1@v3` (run `2026-11-11_run-003`) is the generated frame (base, column, guards, chip pan,
pendant) with the head cut from it, and stand-ins for the saddle, the table with its chip guard,
the spindle nose and the 10-pocket carousel. Check v3. v2 (run `2026-11-11_run-002`) is the same
build, checked by Daniel on 2026-11-11: its head sank 100 mm, because the exporter gave sliding
joints the default hold (fixed in v3). v1 (run `2026-11-11_run-001`) has no `checks/slide.usdc`.
The folder is
`C:\Users\Daniel Sweet\Desktop\MoonWalkers---Multimodal-Digital-Twin-Agent-Platform\data\machines\haas-tm1\runs\2026-11-11_run-003\`.
Its `RUN.md` lists every stand-in and inaccuracy; `views/on_*_photo.png` show the parts on the fed
photos.

Every driven joint, turning or sliding, holds with a stiff drive (stiffness 100000, damping
632.5; the spec's `hold_drive`), so the head should not sag under its weight (about 0.1 mm).
The moving parts: the **head** (`z_axis`, up and down the column), the **saddle** (`y_axis`,
front to back on the base), the **table** with its chip guard (`x_axis`, left to right on the
saddle), the **spindle** nose under the head (`spindle_rotation`) and the **tool carousel** left
of the head (`carousel_index`). Parts do not collide with each other
(`self_collision` "off"): at X's operator-left end the table passes about 2 in into the left guard,
which the generator placed too close (logged).

1. **`twin.usdc`, level 1.** Open it and press Play. The machine stands on the ground, nothing
   moves, nothing sags. Look it over against the photos: the left guard, the carousel left of the
   head, the head with its conduit, the pendant on its arm and the right guard, left to right from
   the front; the table near its operator-left end, its chip guard in front, the saddle with two
   red handwheels under it.
2. **`checks/slide.usdc`, level 2: each axis runs its cited travel.** Before Play, paste
   `record_joints.py` from the run folder into Window > Script Editor and click **Run**. Press
   Play and let it run about 12 s. All three start at their lower limits and slide at the cited
   200 ipm (84.7 mm/s):
   - `y_axis`, the saddle and table, front to back: -6 to +6 in (12 in, about 3.6 s);
   - `x_axis`, the table, left to right: -4.6 to +25.4 in (30 in, about 9 s);
   - `z_axis`, the head, down to the 4 in and up to the 20 in nose-to-table: -6 to +10 in (16 in,
     about 4.8 s).

   Each stops at its upper limit and stays there. Press Stop; the recorder writes
   `recordings\slide_<date>_<time>.csv`.
3. **`checks/spin.usdc`: the spindle and the carousel turn.** Run the recorder again on the newly
   opened file, then Play: both turn at 30 °/s; the spindle's two drive keys and the carousel's
   tab by pocket 1 show it.
4. **Index the carousel by hand (level 2: one pocket is 36°).** Open `twin.usdc`, press Play, and
   select `/haas_tm1/joints/carousel_index` in the Stage panel. In the Property panel, under the
   angular drive, set **Target Position** to `36`: the carousel turns one pocket and holds; `72`
   two pockets, `-36` back one. The tool holders land where their neighbours were.
5. **The axes' lower ends (level 2).** `slide.usdc` starts each axis at its lower limit, before
   the recorder's first row, so record them by target, **in `twin.usdc`, not `slide.usdc`**:
   `slide.usdc`'s axes have speed drives with no stiffness, which ignore a Target Position (seen
   on 2026-11-11). Open `twin.usdc`, run the recorder, press Play, then set each linear
   **Target Position** (in metres) to its lower limit and wait until it stops:
   `z_axis` `-0.1524`, `y_axis` `-0.1524`, `x_axis` `-0.1168`. Each slides at 84.7 mm/s and
   holds there; at X's end the table passes into the left guard (logged). Shift+drag the head:
   it holds.
6. **Send Claude Code** the recordings' paths and what you saw. It runs
   `uv run python -m moonwalkers.pipelines.b.score <run> --recording <csv> ...`, which measures
   each joint's range against its limits (the scorecard's 1 mm target).

## 12. Lab plan, Phase 5: Haas's programs run on the TM-1 (success level 3)
Two programs from Haas's 2023 mill manual (decision 0035), as printed, on `haas/tm1@v3`:
**O40001**, a straight cut (lines only, 38.2 s), and **O40006**, a contour with six arcs (46.8 s).
Their folders are under
`C:\Users\Daniel Sweet\Desktop\MoonWalkers---Multimodal-Digital-Twin-Agent-Platform\data\machines\haas-tm1\programs\`:
`2026-11-16_haas-o40001-basic-program_v3\` and `2026-11-16_haas-o40006-cutter-comp_v3\`. Each
`PROGRAM.md` lists every block with its start and end time and the tool tip's machine position,
and every stand-in: a 3 in tool, a 2 in block of stock, the work offset, X home.

**You type no targets in this check.** The runner moves every target along the plan on every
physics step. A Target Position typed in the Property panel would be overwritten on the next
step (and it works only after Play, and only in `twin.usdc`, as section 11 found).

What `program.usdc` adds to the twin: a **yellow stand-in tool** under the spindle nose, a
**grey see-through block** of stock on the table, and the **programmed path drawn on the table**,
red where the program cuts, blue for rapids. They are pictures: no collision, no mass. The path
moves with the table, so a tip that follows the program stays on the red line.

Check **O40001 first**, then O40006, each in a fresh stage:
1. **Open the file.** File > Open the folder's `program.usdc` (not the run's `twin.usdc`). The
   machine opens in its photographed pose, the head up, the table near its operator-left end.
2. **Start the runner.** Open the folder's `run_program.py` in a text editor, copy all of it,
   paste it into Window > Script Editor and click **Run**. It prints five lines, one per joint,
   such as `'haas-o40001-basic-program' on /haas_tm1/joints/x_axis: 157 points over 38.161 s
   (linear)`, the spindle's ending `(angular, speed only)`, then the physics API and "press Play".
3. **Start the recorder.** In a second Script Editor tab, paste the folder's `record_joints.py` and
   click **Run**. It prints the articulation it will record.
4. **Press Play** and watch; touch nothing. **O40001** should:
   - 0-5.0 s, the zero return (POWER UP): the head rises 10 in to the top of Z, then the table
     slides to X home (its operator-left end, where it passes about 2 in into the left guard, as
     logged in Phase 4) and towards you to Y home;
   - 5.0-9.0 s, rapid to the path's start: the table slides right and back, X and Y each at
     84.7 mm/s, so one finishes before the other;
   - 9.0 s, the spindle starts (1000 rpm); 9.0-13.5 s, the head comes down at the rapid until the
     tip is 0.1 in over the block;
   - 13.5-14.1 s, the tip feeds 0.2 in down into the block; 14.1-31.0 s, the slow cut: the tip
     moves diagonally across the block along the red line at 20 in/min (8.5 mm/s);
   - 31.0-35.7 s, the head rises to the top, and the spindle stops when it gets there (M05 acts
     at its block's end); 35.7-38.2 s, the table comes towards you (Y home). The runner prints `finished at 38.161 s` once per joint.

   **O40006** does the same start, then from 14.95 s feeds 1 in down and runs the contour round
   the block at 50 in/min (21 mm/s), six rounded corners, until 39.1 s, then goes up and to Y
   home by 46.8 s.
5. **Let it run 2 s more, then press Stop.** The recorder writes
   `recordings\program_<date>_<time>.csv` in the folder and prints its path.
6. **Look for:** does the tip stay on the red line while cutting (zoom in at a corner of O40006)?
   Does anything sag, jump or shake when an axis stops? Does the spindle turn only from 9.0 s
   to 35.7 s (O40001)? Is the tool's tip at the block's top when the cut starts?
7. **Send Claude Code** each recording's path and what you saw. It runs
   `uv run python -m moonwalkers.control compare <recording.csv> <folder>\trajectory.json`: the
   tip's largest distance from the plan and from the programmed path (in mm, whole program and
   while cutting), when each block's move came within 0.1 mm of its end against the plan, each
   axis's top speed from positions against the cited 84.7 mm/s, where the tip ended, and the
   spindle's speed while cutting.

**If nothing moves on Play:** as in section 7, set `API = "omni.physx"` near the top of the pasted
runner and run it again.

**Result (Daniel, 2026-11-16, Isaac Sim 6.2.0): level 3 for both programs.** "All looked really
good, the spindle tip followed the path and every motion was clean"; O40006 "also looked great".
The runner used `simulation_manager`, first physics step at t = 0.017 s, and the session log shows
no errors. Measured from the recordings: the tip within 0.017 mm of the programmed path (0.014 mm
while cutting, through O40006's six arcs); every block's move within 0.1 mm of its end
0.00-0.01 s before its planned end; X, Y and Z at the cited 84.7 mm/s; the spindle at 1000 rpm
while cutting. Z lags the plan by up to 1.84 mm while the head rises at the rapid, along the path
(decision 0035, "Seen in Daniel's Isaac Sim check"). Three `omni.fabric.plugin` warnings appeared
once, when the session's first program file opened ("Unsupported type encountered during VtValue
extraction", "Attempting to set an invalid data source to array attribute", "attribute
timeVaryingAttributes not found"), and not on later opens; nothing went wrong with them [their
source is not confirmed]. The record is each folder's `PROGRAM.md`.

## 13. Lab plan, Phase 6: the Haas VF-3, its axes and its trunnion (success levels 1 and 2)
`haas/vf3@v1` (run `2026-11-16_run-001`) is the generated enclosure, made from two photos (the
front, 133735, and the operator's right, 133812), with stand-ins for every moving part inside
it. These are the saddle, the table with five slots, the head with its motor, and the spindle
nose. The TR160 trunnion is also a stand-in: a base plate with two housings, the cradle that tilts
on **A** and the platter that turns on **B**. The folder is
`C:\Users\Daniel Sweet\Desktop\MoonWalkers---Multimodal-Digital-Twin-Agent-Platform\data\machines\haas-vf3\runs\2026-11-16_run-001\`.
Its `RUN.md` lists every stand-in and inaccuracy; `views\on_front_photo.png` and
`views\on_left_photo.png` show the twin over the fed photos.

**What is new in this check: the enclosure is hidden in the check files.** The generator made the
enclosure one closed shell; its doors' windows are not open. So `twin.usdc` shows only the
outside, and every check file shows the twin with the enclosure (`frame`) hidden, so the moving
parts show. This is new in Phase 6 (the spec's `hidden_in_checks`). The new file is
`checks\inside.usdc`, the twin itself with the enclosure hidden, where you type targets. Hidden
parts keep their physics.

Every joint holds with the stiff drive (stiffness 100000, damping 632.5). Parts do not collide
(`self_collision` "off"), so nothing stops a part passing through another. **Typed targets work
only in `twin.usdc` and `inside.usdc`, and only after Play** (section 11): the check files' moving
joints have speed drives, which ignore a Target Position. A typed target moves its part at the
drive's own pace, not the cited rapid (Phase 4 saw up to 224 mm/s). Angles are in degrees,
lengths in metres. The joints are under `/haas_vf3/joints/` in the Stage panel.

1. **`twin.usdc`, level 1: the outside.** Open it and press Play. Nothing moves, nothing sags.
   Look it over against the photos: the front doors and the pendant, as in 133735; the operator's
   right side, as in 133812. The back and the operator's left are the generator's guess. Its
   proportions are off against Haas's layout drawing: about 9% too wide and 19% too deep for its
   height (logged). Press Stop.
2. **`checks\inside.usdc`, level 1: the parts inside.** Open it and press Play. Nothing moves.
   You see the parts that were behind the enclosure:
   - the base and the column (grey, fixed);
   - the saddle and the table, 48 x 18 in, 37 in off the floor;
   - the head on the column's face, its motor on top, the spindle nose under it with two keys;
   - on the table's middle, the trunnion along the table: two housings, the cradle between them
     (level, as photographed in 133938), and the round platter with a tab at its rim.

   Compare with 133927 and 133959. The nose is about 23 in over the table, read off 133927 within
   about 2 in. Shift+drag the head and the cradle: both hold.
3. **`checks\slide.usdc`, level 2: each axis runs its cited travel.** Open it. Before Play, paste
   the run folder's `record_joints.py` into Window > Script Editor and click **Run**. Press Play
   and let it run about 5 s. All three start at their lower limits and slide at the cited rapid,
   1000 ipm (423.3 mm/s):
   - `y_axis`, the saddle and table, front to back: -10 to +10 in (20 in, about 1.2 s);
   - `x_axis`, the table, left to right: -20 to +20 in (40 in, about 2.4 s);
   - `z_axis`, the head: -18.9 to +6.1 in (25 in, about 1.5 s). That is 4.1 to 29.1 in from
     the nose to the table, the layout drawing's figures.

   Each stops at its upper limit and stays there. The trunnion rides on the table and does not
   turn. **The nose passes into the platter at Z's lower end** (it starts there): the 4.1 in is
   to the table, and the trunnion stands 14 in on it. No collision is modelled, and a real
   machine would crash. Press Stop; the recorder writes `recordings\slide_<date>_<time>.csv`.
4. **`checks\spin.usdc`: the spindle, A and B turn.** Run the recorder again on the newly opened
   file, then Play for about 8 s. All three turn at 30 °/s:
   - the spindle (its two keys show it);
   - the cradle on **A**, tilting about the table's long axis. It stops at +120° after 4 s and
     stays there;
   - the platter on **B**, which keeps turning, and which the tab shows. B rides on the cradle,
     so it turns about the tilted axis.

   Press Stop.
5. **The ranges by target (level 2), in `checks\inside.usdc`.** Open it, run the recorder, press
   Play. Select each joint and set its **Target Position** in the Property panel (Physics >
   Drive). Wait until the part stops before you type the next:
   - **`a_axis`:** `90`, then `120`, then `-120`, then `0`. At `90` the platter's face looks
     towards you, the front. This is the joint's +A, not yet tied to Haas's +A (decision 0036
     will settle that). At ±120 the cradle stops at its cited limit.
   - **`b_axis`:** `90`, then `-90`, then `0`. The platter turns a quarter one way, half a turn
     back, then a quarter to where it began. B has no limit, and a typed target takes the short
     way round: `360` from `90` goes back to `0` (seen 2026-11-17, below).
   - **The linear axes' lower ends, which `slide.usdc` passes before the recorder's first row:**
     `y_axis` `-0.254`, `x_axis` `-0.508`, then `0` for each. Then `z_axis` `-0.48`, and back to
     `0`: the nose passes into the platter from `-0.396` down (as in step 3).
   - **The tilted platter, carried:** set `a_axis` to `90` and `x_axis` to `0.3`. The trunnion
     rides with the table, and the platter stays tilted.

   Shift+drag the cradle while A is at `90`: it holds. Press Stop.
6. **Send Claude Code** the recordings' paths and what you saw. It runs
   `uv run python -m moonwalkers.pipelines.b.score <run> --recording <csv> ...`, which measures
   each joint's range against its limits.

**Result (Daniel, 2026-11-17, Isaac Sim 6.2.0): levels 1 and 2.** Nothing moved in `twin.usdc` or
`inside.usdc`, which "looks as you described". In `slide.usdc` "each axis started at one end and
slid to the other very smoothly". `spin.usdc` "looked great". In `inside.usdc` every typed target
was reached, and the trunnion "did indeed move ... while it remained tilted". Measured from the
recordings (`score/SCORE.md`):
- every limit of Y, X, Z and A reached within 0.01 mm or 0.01°;
- the head holds within 0.019 mm;
- the linear axes slid at the cited 423.3 mm/s in `slide.usdc`, and typed targets moved at
  429-434 mm/s;
- A and B moved at the TR160's 80 °/s.

**One step went otherwise than written:** `b_axis` "moved for 90, then moved back for 360, then
didn't move at all for value 0". In the recording, B went back from 90 to 0 for the target 360
and stayed at 0: a typed target on a joint with no limit is taken a turn at a time, the short way
(Isaac Sim's own explanation is not confirmed). The recorded position of such a joint wraps
between -360° and +360°, as the spindle and B show in `spin.usdc`. Step 5 now types `-90` in
place of `360`. The record is the run's `RUN.md`.

## 14. Lab plan, Phase 6: programs on the VF-3, with its trunnion (success level 3)
Two programs on `haas/vf3@v1` (decision 0036). Their folders are under
`C:\Users\Daniel Sweet\Desktop\MoonWalkers---Multimodal-Digital-Twin-Agent-Platform\data\machines\haas-vf3\programs\`:
- **`2026-11-17_haas-o40001-basic-program-vf3_v1\`:** Haas's O40001 as printed, as on the TM-1 in
  section 12, with the stock on the trunnion's platter. A and B stay home. 25.7 s.
- **`2026-11-17_moonwalkers-vf3-test-tilt-and-turn_v1\`:** a test program written by Claude Code
  (not Haas's, not the lab's), which tilts and turns the part between four cuts. 51.2 s.

Each `PROGRAM.md` lists every block with its times, the tool tip's machine X, Y, Z and A, B, and
every stand-in.

**You type no targets in this check.** The runner moves every target, A and B included, along
the plan on every physics step, as in section 12. The enclosure is hidden in program folders
(as in the checks of section 13), so the axes show.

What `program.usdc` adds, as on the TM-1: a **yellow stand-in tool** under the spindle nose, a
**grey see-through block** of stock, and the **programmed path**, red where it cuts and blue for
rapids. Here the block and the path sit **on the platter** and tilt and turn with it. A tip that
follows the program stays on the red lines.

Check **O40001 first**, then the test, each in a fresh stage, with the steps of section 12:
1. **Open the folder's `program.usdc`.**
2. **Start the runner:** paste the folder's `run_program.py` into Window > Script Editor and
   click **Run**. It prints one line per joint, six here: `x_axis`, `y_axis`, `z_axis`,
   `a_axis`, `b_axis` and the spindle `(angular, speed only)`.
3. **Start the recorder:** paste the folder's `record_joints.py` into a second tab and click
   **Run**.
4. **Press Play** and watch; touch nothing.

   **O40001** should:
   - 0-2.4 s: the zero return. The head rises 6 in, then the table slides to X home (its
     operator-left end) and towards you to Y home;
   - 2.4-5.4 s: the table brings the block under the spindle. The spindle starts (1000 rpm),
     and the head comes down to 0.1 in over the block;
   - 5.4-23.0 s: the cut, 0.2 in down, then diagonally across the block's top at 20 in/min
     (8.5 mm/s) along the red line;
   - to 25.7 s: the head rises to the top, the spindle stops, and the table comes towards you.

   **The test** should:
   - to 15.0 s: as O40001's start, then **cut 1**: 3 in straight along the block's top, at
     20 in/min;
   - 15.2-16.8 s: the tool lifts 0.15 in, and **the platter turns a quarter** on B, clockwise
     seen from above [INFERENCE: +B's direction is a stand-in];
   - 16.8-26.8 s: **cut 2**, the same line across cut 1: the red lines on the block cross;
   - 27.2-37.1 s: **cut 3, an arc.** The tool stays still, 1 in from the platter's centre, and the
     platter turns back a quarter under it at 9.55 °/s (F10. at Setting 79's 2 in). The tip
     traces a red quarter circle;
   - 37.1-38.3 s: the tool lifts to 1 in over the block, and **the cradle tilts 30°** on A. The
     platter's face turns towards the back (the column) [INFERENCE: the stand-in direction of
     +A, decision 0036];
   - 38.3-48.6 s: **cut 4**, along the tilted top's centre line. The tip should stay on the red
     line drawn on the tilted block;
   - to 51.2 s: the head rises, the spindle stops, and A and B turn home together (the cradle
     level, the platter as at the start).
5. **Let it run 2 s more, then press Stop.** The recorder writes
   `recordings\program_<date>_<time>.csv` in the folder.
6. **Look for:**
   - Does the tip stay on the red lines while cutting, on the tilted block too?
   - Does the platter turn and the cradle tilt smoothly and stop where they should, without
     shaking?
   - Does anything sag while tilted? Do the block and the path stay on the platter?
7. **Send Claude Code** each recording's path and what you saw. It runs `uv run python -m
   moonwalkers.control compare <recording.csv> <folder>\trajectory.json`, which measures:
   - the tip's distance from the plan and from the path (mm);
   - A's and B's gaps from the plan (degrees);
   - when each block arrived (the tip within 0.1 mm, A and B within 0.05°);
   - each axis's top speed;
   - the spindle's speed.

**If nothing moves on Play:** set `API = "omni.physx"` near the top of the pasted runner and run
it again, as in section 7.

**Result (Daniel, 2026-11-17, Isaac Sim 6.2.0): level 3 for both programs.** "Both looked great
and the two direction guesses at least seem accurate to what would be expected." The runner used
`simulation_manager` with six joints, first physics step at t = 0.017 s, and the session log
(`kit_20261117_011912.log`) shows no errors. Measured from the recordings:
- the tip within 0.021 mm of the programmed path (O40001) and 0.019 mm (the test, through the arc
  and the tilted cut);
- A and B within 0.004° of the plan;
- every block's move (the tip within 0.1 mm, A and B within 0.05°) within 0.02 s of its planned
  end;
- X, Y and Z at the cited 423.3 mm/s and B at the TR160's 80 °/s. A's 30° tilt peaks at 69 °/s at
  the stand-in acceleration and never reaches 80;
- the spindle at 1000 rpm while cutting.

Z lags the plan by up to 1.5 mm while the head rises at the rapid, along the path, as on the TM-1.
Besides the warnings listed below, the log shows the three `omni.fabric.plugin` warnings of
section 12 once, when the first program file opened, and "Unable to deregister callback" twice,
when the second program's runner and recorder replaced the first's (they print "stopped the
earlier runner").

## 15. Lab plan, Phase 7: the L20 hand's 21 joints on the arm (success levels 1 and 2)
`igus/rebel6dof02@v5` (run `2026-11-17_run-002`) is the arm with the hand as labelled stand-ins on
LinkerBot's right L20 model's frames (decision 0037): the palm and 21 links, 16 driven joints and
5 followers (each finger's `joint3` follows its `joint2`, `thumb_joint4` its `thumb_joint3`), in
one articulation of 27 moving joints. The hand's parts pass through each other; they collide with
the arm. The folder is
`C:\Users\Daniel Sweet\Desktop\MoonWalkers---Multimodal-Digital-Twin-Agent-Platform\data\machines\igus-rebel6dof02\runs\2026-11-17_run-002\`.

1. **Record first:** open `twin.usdc`, paste the run's `record_joints.py` into the Script Editor
   and click **Run**, then press **Play**. Nothing should move.
2. **Drag the thumb** (Shift + drag): it moves a little and springs back.
3. **Type targets** (select a joint under `joints`, Property panel, Drive > Angular > Target
   Position): each joint's ends, in the twin's degrees (the cited limits less the photographed
   pose), are in section 16's `PROGRAM.md`, "The slots and their joints" (for example
   `index_joint2` 0 to 61.88, `thumb_joint3` 0 to 73.91). Watch the followers curl with their
   leaders.
4. **`checks\spin.usdc`, then `checks\all_motions.usdc`**, each with the recorder: the arm swings
   and the hand closes; where the arm points the hand at its base the fingers stop against it.
5. **Send Claude Code** the recordings' paths and what you saw.

**Result (Daniel, 2026-11-17, Isaac Sim 6.2.0): level 2.** v4 (run `2026-11-17_run-001`) blew up
(positions to 1e36, then NaN) at a leader's range end, a thumb drag and in spin: a follower's
limits met its coupling's reach and it had its own speed cap. Fixed in the exporter (decision
0037) and rebuilt as v5. v5: the thumb "sprung back into place"; every typed joint reached its
cited ends within 0.15°, the followers within 0.04°; spin and all_motions "all looked natural",
no NaN. The hand's size, proportions and pose match the photos (his check of v4). The record is
the run's `RUN.md`.

## 16. Lab plan, Phase 7: LinkerBot SDK calls close and open the hand (success level 3)
The program is a labelled test program of LinkerBot's SDK calls (decision 0038), not the lab's:
`set_speed` 100 for every finger, `finger_move` to the SDK GUI's preset "open", 3 s, its "fist",
5 s, "open", 5 s (13 s in all). Each value (0-255) is turned into a joint angle by the SDK's own
table (`mapping.py`). It runs on `igus/rebel6dof02@v5`. The folder is
`C:\Users\Daniel Sweet\Desktop\MoonWalkers---Multimodal-Digital-Twin-Agent-Platform\data\machines\igus-rebel6dof02\programs\2026-11-17_linkerhand-l20-test-grasp_v5\`.
Its `PROGRAM.md` lists each slot's joint, the calls and the plan; `sdk_calls.py` is the same
calls as a script using the SDK would make them (to read, not to run here).

1. **Open the file.** File > Open that folder's `program.usdc`. The twin opens in its
   photographed pose.
2. **Start the runner.** Paste the whole of `run_program.py` into Window > Script Editor and click
   **Run**. It prints 16 lines, one per driven joint; the 5 followers have none, since their
   mimic coupling moves them.
3. **Start the recorder** in a second Script Editor tab (`record_joints.py`).
4. **Press Play.** By 0.7 s the fingers spread slightly and the thumb turns out a little; from
   3 s the hand closes into a fist with the thumb across, done by about 7 s; it holds the fist
   until 8 s and is open again by about 12 s. The arm stays still. The thumb passes through the
   fingers (decision 0037).
5. **Optional: no script.** In a new Isaac Sim session, open `program_native.usdc`, start only the
   recorder, and press Play. It should make the same moves, trailing slightly.
6. **Send Claude Code** the recordings and what you saw. It runs
   `uv run python -m moonwalkers.control compare <recording.csv> <folder>\trajectory.json`: each
   joint's distance from the plan, followers included, and when calls 2, 4 and 6 arrived.

**Result (Daniel, 2026-11-17): level 3.** Two runs of `program.usdc` and one of
`program_native.usdc`, "all was as you described" and "all looked great too": open, fist and open
arrived within 0.5° at 0.70, 7.02 and 12.02 s (planned 0.71, 7.02, 12.02); every joint within
0.86° of the plan. Seen and logged: "the thumb passes through the fingers too" (the hand's parts
are one `collide_apart` group; the maker's meshes at the fist preset overlap too, decision 0037).
The record is the folder's `PROGRAM.md`.

## Warnings you can ignore
The first check (2026-10-17, Isaac Sim 6.2.0) showed no errors. It showed these warnings, which are
not about the twin files:
- "Skipping unsupported non-NVIDIA GPU" (the integrated Intel GPU);
- "No material configuration file";
- "Unexpected reference count ... while being closed in UsdContext" (also appears for Isaac Sim's own
  startup stage);
- `pxr.Semantics is deprecated`;
- an `omni.anim.graph.core` node-registration message ("Python import process in
  omni.anim.graph.core failed - 'NoneType' object is not subscriptable. Aborting Python node
  registration"), printed while extensions start, before any file is opened (seen again on
  2026-10-19);
- an omniclient "rejecting empty URL";
- "Snippet folder doesn't exist", when the Script Editor opens (seen on 2026-10-19).

One warning *was* about our files: the stage "has no usable time-code range". Since Phase 3 the
exporter sets a time range (0 to 1,000,000 at 60 per second), so files exported now should not show
it. The Phase 2 test files were made before that change.

Isaac Sim lit the stage with a directional light that is not in the file, so the files do not need
their own lights.

## If something looks wrong
- **Nothing moves on Play:** copy any console errors. Check that the joint shows an angular drive in
  the Property panel.
- **The spindle drops or flies away:** the joint is not holding it. Copy the console messages.
- **The spindle turns about the wrong axis, or wobbles:** the joint frame or axis is wrong.
- **A program's runner does not start, or the recorder writes nothing,** after another file was
  opened in the same session, and the console says "Unable to deregister callback": in a program
  folder written before 2026-12-08, one script removed the other's callback (`docs/video-plan.md`,
  Phase 3's "Why the runner sometimes does not start"). Restart Isaac Sim, or run both scripts
  twice. Folders written since then skip a callback left from another file.
- **The view is black:** Isaac Sim normally adds a light (see above). If it does not, add a dome
  light from the Create menu (not confirmed for 6.2).
