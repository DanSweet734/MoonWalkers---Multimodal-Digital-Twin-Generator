# CadQuery and Blender for catalog-fact templates (2026-12-02)

Research behind [decision 0044](../decisions/0044-cadquery-templates-from-catalog-facts.md). All
sources were accessed on 2026-12-02. Sizes are in MB of 2^20 bytes, as PowerShell reports them.

## CadQuery
- **Version and licence:** cadquery 2.8.0, uploaded to PyPI on 2026-06-21, licence "Apache
  Public License 2.0", `requires_python >=3.11`
  (https://pypi.org/pypi/cadquery/json).
- **Kernel:** it requires `cadquery-ocp<8.0,>=7.9.3.1`, the Python bindings of OpenCascade.
  cadquery-ocp's newest release is 8.0.1.1.0 (2026-10-05), which cadquery 2.8.0 does not
  accept, so pip installs 7.9.3.1.1 (Apache-2.0) (https://pypi.org/pypi/cadquery-ocp/json).
- **Dependencies:** `uv pip compile` for Python 3.12 on Windows resolves 44 packages. PyPI's
  Windows wheels for them total about 302 MB. The largest: vtk 9.6.2 (77.5 MB), casadi 3.8.2
  (57.3 MB), cadquery-ocp 7.9.3.1.1 (44.4 MB), llvmlite 0.50.0 (39.9 MB), scipy 1.18.1
  (35.0 MB). pip's own progress bar shows decimal megabytes (vtk "81.3 MB").
- **Installed:** `C:\mw-cad` (CPython 3.12.16 via uv, pip 26.3) measures 1,159 MB.
- **Licences, from each package's metadata (`importlib.metadata`):**
  - cadquery: Apache 2.0; cadquery-ocp: Apache-2.0;
  - vtk, numba: BSD; scipy: BSD (classifier); numpy: BSD-3-Clause and others;
  - llvmlite: BSD-2-Clause and Apache-2.0 with LLVM exception;
  - nlopt: MIT; ezdxf: MIT (classifier); trame: Apache 2.0; matplotlib: PSF-style licence;
  - **casadi: LGPL-3.0-or-later.** It is a required dependency of cadquery 2.8.0. Using it
    unmodified as a library is what LGPL allows; we do not ship it [INFERENCE, not legal advice].
  - OpenCascade itself is under its own licence, which cadquery-ocp's metadata does not
    state. **Not confirmed here.**

### What the installed source says (cadquery 2.8.0, `C:\mw-cad\Lib\site-packages\cadquery`)
- `Assembly.export(path, exportType=None, mode, tolerance=0.1, angularTolerance=0.1,
  unit="MM", outputUnit=None)` (`assembly.py`, lines 564-626):
  - **formats:** STEP, XML, XBF, VRML, VTKJS, GLTF/GLB and STL, inferred from the extension;
  - **`tolerance`:** "the deflection tolerance, in model units. Only used for glTF, VRML". In a
    model built in metres, the default 0.1 would be 10 cm, so the worker passes 0.0005 (0.5 mm);
  - **`unit`:** "The internal unit of the model's geometry values. Only used for STEP". The
    worker passes `"M"`, one of `UnitLiterals` (`types.py`: MM, CM, M, KM, INCH, FT, MI, UM,
    NM).
- `exportGLTF` (`occ_impl/exporters/assembly.py`, lines 440-476):
  - binary unless the file ends in `.gltf`;
  - before writing, it turns the assembly -90° about x: "map from CadQuery's right-handed +Z up
    coordinate system to glTF's right-handed +Y up coordinate system". Its comment cites the
    glTF 2.0 specification
    (https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#coordinate-system-and-units, not
    fetched here).
- `Shape.BoundingBox()` uses OpenCascade's optimal bounding box by default
  (`occ_impl/geom.py`, `BoundBox._fromTopoDS`, `optimal=True`).
  - **Measured:** boxes come out exact; a cylinder's bounds are loose by up to 1.5e-5 m.

## Blender
- **Version:** Blender 5.3.0 at `C:\Program Files\Blender Foundation\Blender 5.3`. Its bundled
  Python is 3.13.13 (measured with `5.3\python\bin\python.exe --version`).
- **Flags, from `blender --help` (5.3.0):**
  - `--background` runs without the window;
  - `-X` / `--factory-startup` skips "reading the 'startup.blend' in the user's home directory";
  - `--python-exit-code <code>` sets "the exit-code ... if a Python exception is raised", so a
    failing script is not a silent success.
- **Import:** `bpy.ops.import_scene.gltf(filepath=...)`.

### Round trip, measured
A two-part spike (`frame`, `table`) and then the full drill press, CadQuery → `.glb` → Blender:
- **Names:** each assembly child became a mesh object of the same name, under an empty named
  after the assembly.
- **Axes and units:** Blender's world bounds equal CadQuery's (largest difference 2.2e-5 m on
  the drill press). So the glTF's +Y up is turned back to +Z up, metres stay metres, and +x
  stays the front.
- **STEP:** `model.step` declares `SI_UNIT($,.METRE.)`.

## Units
1 in = 0.0254 m exactly: NIST SP 811, Appendix B.8, "Factors for Units Listed Alphabetically",
row "inch (in) | meter (m) | **2.54 E-02**", where "Factors in boldface are exact"
(https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8).
The same page gives degree → radian as 1.745 329 E-02 (not boldface: pi/180 rounded). The
pound's row could not be read from the page's text, so the parser reads no masses.
