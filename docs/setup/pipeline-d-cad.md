# Pipeline D: CadQuery templates from catalog facts, opened in Blender

A Pipeline D result's catalog facts fill a parametric CadQuery model, which Blender opens with
one object per part ([decision 0044](../decisions/0044-cadquery-templates-from-catalog-facts.md),
proposed). It is a standalone command:
- it reads a result file and writes a new folder;
- it stores nothing in the knowledge base;
- the model is **not a twin**: it has no joints. Joints come from the platform's USD exporter.

The code is in `backend/src/moonwalkers/pipelines/d/cad/`. Sources, versions and licences:
[docs/research/2026-12-02-cadquery-and-blender.md](../research/2026-12-02-cadquery-and-blender.md).

## Set up once
**CadQuery, in its own environment** (installed with Sarkis's approval on 2026-12-02; 44
packages, about 302 MB to download, 1,159 MB installed). From any folder:

```powershell
uv venv --python 3.12 --seed C:\mw-cad
C:\mw-cad\Scripts\python.exe -m pip install cadquery==2.8.0
$env:MOONWALKERS_CAD_PYTHON = "C:\mw-cad\Scripts\python.exe"
```

**Blender:** nothing to install if Blender is there. Point the command at it:

```powershell
$env:MOONWALKERS_BLENDER = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
```

Both names are in `example.env`. `--cad-python` and `--blender` override them for one run.

## Run it
From `backend/`, on a Pipeline D result (see [pipeline-d-octopart.md](pipeline-d-octopart.md),
"PDF catalogs", for making one):

```powershell
uv run python -m moonwalkers.pipelines.d.cad list
uv run python -m moonwalkers.pipelines.d.cad map ../data/machines/grizzly-t33901/pipeline_tries/2026-12-02_d-pypdf.json --template drill_press
uv run python -m moonwalkers.pipelines.d.cad build ../data/machines/grizzly-t33901/pipeline_tries/2026-12-02_d-pypdf.json --template drill_press --out ../data/machines/grizzly-t33901/cad_tries/2026-12-02_drill-press
```

- **`list`:** the templates, and the printed labels each one reads.
- **`map`:** which value fills each parameter, and where it came from. It writes nothing, so it
  is the quick check on a new catalog.
- **`build`:** writes the folder.
  - It refuses a folder that exists: builds are never replaced.
  - `--no-blender` stops after CadQuery.
  - Exit codes: 0 built; 1 built with problems, or failed (read `RUN.md`); 2 nothing built (a
    mapping problem, or a bad input or output path).

## What the folder holds
| File | What it is |
|---|---|
| `RUN.md` | Inputs, versions, every value and its page, and the inaccuracies: each stand-in, the size check, the checks |
| `parameters.json` | Every number the model uses: `cited` (its quote and page), `derived` (formula, `[INFERENCE]`), `stand_in` (why) |
| `model.step` | CadQuery's solids, in metres, for CAD tools |
| `model.glb` | The parts as meshes (glTF is metres, +Y up) |
| `model.blend` | Open in Blender: one object per part, named by part id, under an empty named after the template; +Z up, the front towards +X |
| `build.json` | Versions, each part's bounds from CadQuery and from Blender, the size check |

**How values are read:**
- The label before " ... " in a fact's quote must match one of the template's patterns.
- Printed forms read: `18 in.`, `3-1/4 in.`, `9/16 in.`, `1.85 in.`, `15 x 25-1/2 x 39 in.`
  (one item of the list), `9-5/8 - 24 in.` (the low or high end), `0 - 45 deg.`, mm, cm, m, and
  bare counts.
- Anything else stops the run with the fact named.
- So do a required value that is missing, and a value printed twice with different numbers
  (more than 0.5% apart).

**Checks:**
- The build compares Blender's part bounds with CadQuery's (2 mm), which catches lost axes or
  units.
- It compares the whole model with the printed overall size; a difference is an inaccuracy,
  not a failure.

## Templates
- **`drill_press`:** a bench drill press laid out as the Phase 1 test model
  (`usd/primitive_drill_press.py`). Its parts are `frame`, `quill`, `spindle`, `handle_hub`,
  `column_rack`, `table_bracket`, `table_arm` and `table`. On the T33901 data sheet:
  - 17 values are cited and 3 derived (the column's axis, the base's top, the spindle's end).
  - 45 are stand-ins: Phase 1's made-up sizes, the handle and knob from the manual's p. 50, and
    the slots' depth.
  - The model is 26.3% shallower and 20.5% narrower than the printed 25-1/2 x 15 in, because
    the head and handles are stand-ins. The height matches.

**Adding a template:**
1. Declare its parameters in `templates.py`.
2. Write its CadQuery builder in `cad_models.py`, using only those parameters.
3. Register both under the same name.
4. Add a fixture and tests like `test_cad_mapping.py` and `test_cad_worker.py`.

## Files
| File | Runs in | Purpose |
|---|---|---|
| `cad/printed_values.py` | backend | `read_printed()`: printed text to SI numbers; refuses what it cannot read |
| `cad/templates.py` | backend | `Template`, `Cited`, `Derived`, `StandIn`; `DRILL_PRESS` |
| `cad/mapping.py` | backend | `fill()`: a `PipelineResult`'s facts to a template's parameters |
| `cad/build.py` | backend | `build()`, the two runners, `RUN.md` |
| `cad/__main__.py` | backend | `list`, `map`, `build` |
| `cad/cad_worker.py` | `C:\mw-cad` | JSON in, JSON out; writes `model.step` and `model.glb` |
| `cad/cad_models.py` | `C:\mw-cad` | The CadQuery builders (`drill_press`) |
| `cad/blender_import.py` | Blender | Imports the glTF, checks the part names, saves `model.blend` |

## Verification
From `backend/`:

```powershell
uv run pytest tests/test_cad_printed_values.py tests/test_cad_mapping.py tests/test_cad_cli.py tests/test_cad_worker.py
C:\mw-cad\Scripts\python.exe -m unittest discover -s tests -p test_cad_worker.py -v
```

The first runs everywhere: it fakes CadQuery and Blender, and the real CadQuery tests skip
there. The second runs the real CadQuery template in its own environment. Results of
2026-12-02: `docs/worklog/2026-12-02.md`.
