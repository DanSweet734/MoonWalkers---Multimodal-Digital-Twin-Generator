# 0044 - CadQuery templates filled from catalog facts, opened in Blender

- **Status:** proposed (implemented on the `Sarkis` branch; Daniel's review pending before it
  feeds a twin)
- **Date:** 2026-12-02
- **Decided by:** Sarkis Nazaryan (his choices of 2026-12-02, below); no team approval asserted

The number is the next free one on `main`, which holds decisions up to 0043 (checked against
`origin/main` at `9d2873d` on 2026-12-02).

## Context
Sarkis asked whether the agent could make a 3D object in Blender from catalog facts, and then
asked to "use CAD Query to template the facts before passing into Blender". Nothing did this:
- Pipeline D's facts are text as printed ("3-1/4 in."), with no SI conversion, by design
  ([decision 0034](0034-pipeline-d-pdf-catalogs.md));
- the platform's geometry comes from Pipeline B's generated mesh or hand-written primitive
  twins, and goes to USD, not Blender;
- the repository had no CadQuery or Blender code. Blender 5.3 was installed on Sarkis's laptop;
  CadQuery was not.

The T33901 data sheet's Pipeline D result (`t33901_ds.pdf`, pp. 1-2; 75 facts) prints enough for
a parametric drill press: base 18 x 10-1/2 in, column 3-1/8 in, spindle to column 7 in, spindle
to base 23-3/8 in, quill 1.85 in, table 11-1/4 in square and 1-1/16 in thick with four 9/16 in
T-slots, and overall 15 x 25-1/2 x 39 in.

Rules that bound the choice: every number is cited or a labelled stand-in (CLAUDE.md rule 1,
Daniel's stand-in rule of 2026-10-24); nothing is installed without approval (rule 3); at most
one result per twin carries parts ([decision 0021](0021-how-pipelines-a-c-and-d-run.md)); the
shared platform (contract, exporter, backend dependencies) is Daniel's.

## Options considered
**What turns facts into a model**
1. Blender's own Python (`bpy`) building boxes and cylinders. Nothing to install, but each part
   is a mesh from the start: no solids, no STEP, and fillets or slots are mesh edits.
2. **CadQuery** (Apache-2.0, OpenCascade kernel): a parametric solid model in Python whose
   dimensions are the template's parameters, exported as STEP (solids) and glTF (meshes for
   Blender). Sarkis's request.
3. build123d, another Python layer over the same kernel. Similar power; not what was asked for.

**Where CadQuery runs**
1. The backend's environment. Simpler imports, but adds 44 packages (about 302 MB to download,
   1,159 MB installed) to `uv.lock`, which Daniel owns.
2. **Its own environment, `C:\mw-cad`, called as a subprocess** with JSON in and out, as
   Pipeline D's PDF worker and the image-to-3D generators already are (decisions 0011, 0034).
3. Blender's bundled Python (3.13.13). Under `Program Files`, replaced by each Blender update,
   and CadQuery's dependencies (VTK, numba) would share a process with `bpy`.

**How the model relates to twins**
1. Pipeline D returns the model as parts in its `PipelineResult`. The contract allows `glb`
   parts, but a twin with Pipeline B's mesh would then have two geometries, which decision 0021
   refuses, and joining them needs a contract change.
2. **A standalone command** that reads a Pipeline D result file and writes a folder. No contract
   change, nothing stored, never a twin.

## Decision
A CadQuery template is a list of parameters with where each comes from, plus CadQuery code that
lays the parts out from them (`backend/src/moonwalkers/pipelines/d/cad/`):
- **In the backend** (`mapping.py`, `templates.py`, `printed_values.py`), every parameter is:
  - **cited:** read from a Pipeline D fact whose quoted label matches, converted to SI. Values
    printed twice must agree within 0.5% (decision 0021's rule for facts). A value that can't be
    read, disagrees, or is required and missing stops the run, naming each problem.
  - **derived:** a formula of cited values, labelled `[INFERENCE]`.
  - **stand-in:** a labelled made-up value.
- **In `C:\mw-cad`** (`cad_worker.py`, `cad_models.py`), CadQuery builds one assembly with one
  part per part id and writes `model.step` (metres) and `model.glb`.
- **In Blender** (`blender_import.py`, headless), the glTF is imported and saved as
  `model.blend`, with one object per part, named by part id.
- **Checks:** the build compares Blender's part bounds with CadQuery's (2 mm), and the whole
  model with the catalog's printed overall size.
- **Output:** a new folder, never replaced, holds `parameters.json`, `build.json` and a `RUN.md`
  that lists every stand-in as an inaccuracy.
- **No twin:** it stays a standalone command (`python -m moonwalkers.pipelines.d.cad`). It is
  not part of `CatalogPipeline.run()` and builds no twin.

The first template, `drill_press`, is the Phase 1 box-and-cylinder drill press
(`usd/primitive_drill_press.py`), filled from catalog facts:
- the same eight part ids;
- the same two inferences, the column's axis and the base's top;
- the same made-up sizes where the data sheet is silent.

A test checks that its derived values equal Phase 1's constants.

## Consequences
- **Easier:**
  - A catalog alone now gives a model to look at, in about 16 s, with every number traceable.
    On the T33901: 17 cited values, 3 derived, 45 stand-ins.
  - STEP gives the team a CAD solid of the cited sizes.
  - The part ids match Phase 1's, so a later joint step can reuse them.
- **Harder:**
  - Another environment to set up (1,159 MB). One required dependency, casadi, is
    LGPL-3.0-or-later; the rest are permissive (`docs/research/2026-12-02-cadquery-and-blender.md`).
  - Each template is hand-written per machine type. Labels are matched by pattern, so another
    maker's wording needs new patterns.
- **Known inaccuracies (T33901):**
  - The model is 26.3% shallower and 20.5% narrower than the printed 25-1/2 x 15 in, because
    the head and handles are Phase 1's stand-ins.
  - The T-slots' depth and layout are stand-ins.
  - There is no back: no source shows it.
- **To feed a twin later:** a new decision with Daniel. Either Pipeline D returns the model as
  its result's one geometry (decision 0021), or Pipeline B uses the template's numbers for its
  size checks. Either way, joints still come from the platform's exporter, not Blender.
- **To reverse:** delete `pipelines/d/cad/`, its tests and `C:\mw-cad`. Nothing else depends on
  it, and `run_worker()`'s new keyword arguments default to the old behaviour.
