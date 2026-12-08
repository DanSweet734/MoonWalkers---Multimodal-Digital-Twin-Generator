# 0045 - A warning for a large patch

- **Status:** proposed (Claude Code, 2026-12-08), for Daniel's review
- **Date:** 2026-12-08
- **Decided by:** team (Daniel), within the plan the advisors accepted on 2026-12-03 (fix 2)
- **Amends:** decision 0041 (the spec warnings) and decision 0027 (patches)

## Context
- **v10's patch** (`haas/tm1@v10`, run `2026-12-02_run-001`, built by the agent): Daniel
  rejected it for its mesh ("Mesh is noticeably weaker than previous versions"). The checking
  chat found a patch across the column's front hanging in the work area. It closes the opening
  left where the head, the strands under it and the generated carriages were cut, with a fan
  from under the head down to the table, which passes through it. The video plan, "The agent's
  build from the higher circle (2026-12-02)", gap 3: no warning gives a patch's size or how far
  it is from flat.
- **How a patch works** (decision 0027, `parts_spec.patch_hole`): the open edge loop nearest
  `near` is closed by one fan of triangles from the loop's mean point. On a small, flat hole
  this is a lid. On a large hole with an uneven edge, the fan is a sheet across open space.
- **Measured on 2026-12-08** (`data/scratch/2026-12-08_patch-measure/`, `measure.py` and
  `warn_all.py`): every patch of every stored several-part twin, closed exactly as a build
  closes it, in metres. The share is the fan's area over the square of the twin's largest
  extent.

  | Twins | Patches | Largest fan | Share | Edge off flat | Review |
  |---|---|---|---|---|---|
  | `haas/tm1@v3` (`2026-11-11_run-003`) | 4 | 0.217 m2 | 3.7% | 0.059 m | approved |
  | `haas/tm1@v5`-`v9` | 1-12 | 0.123 m2 (v7) | 1.6% or less | up to 0.083 m | v5, v7, v9 approved; v8 rejected (the shield) |
  | `grizzly/t33901@v9`-`v11` | 13-15 | 0.023 m2 | 2.3% or less | up to 0.050 m | v11 approved |
  | `igus/rebel6dof02@v2`-`v5` | 1-2 | 0.002 m2 | 0.6% | 0.018 m | v5 approved |
  | `haas/tm1@v4` (`2026-11-18_run-001`) | 8 | 1.43 m2 | 25% | 0.176 m | rejected for its mesh |
  | `haas/tm1@v10` (`2026-12-02_run-001`) | 10 | 2.77, 1.05, 0.66 m2 | 36%, 14%, 9% | 0.417, 0.273, 0.176 m | rejected for its mesh |

## Options considered
1. **Warn on how far the hole's edge is from flat.** This is what makes a fan hang. But it
   overlaps: the T33901's table arm reaches 0.050 m on a 0.99 m machine (5%), and v4's and
   v10's reach 0.176 m on a 2.77 m one (6.4%).
2. **Warn on the fan's area as a share of the twin's size squared** (chosen). The gap is wide:
   3.7% at most on twins Daniel did not reject for their mesh, 9% at least on those he did. The
   line is at 5%. The message also gives the hole's span and how far its edge is from flat, so
   the agent sees whether the fan is a lid or a sheet.
3. **Refuse the patch** above a size. A large flat lid is a fair patch, for example a big flat
   panel cut away. A warning lets the agent decide and record why, as the other spec warnings
   do (decision 0041).
4. **Patch differently** (a filled surface following the edge rather than one fan). This is a
   larger change to the build, and the stored twins' meshes would change on a rebuild. Not
   before the semester ends.

## Decision
Option 2. `spec_warnings.patch_warnings` measures each patch's fan (`patch_fans`, made as
`cut_part_mesh` makes it) and warns, with ref `<part>.patches[<n>]`, when its area is over 5% of
the twin's largest extent squared (`PATCH_AREA_SHARE`). `preview_twin` lists it among its
issues and `dry_run_twin` in its `spec_warnings`. Like the other spec warnings, it never changes
`clean`. The agent's procedure (step 8) names the fixes: cut less, fill the hole with a
stand-in, or say why the patch stays.

## Consequences
- On the stored runs, it fires on v4 (one warning) and v10 (three), and on no other twin.
- The 5% line is drawn from 6 machines' builds [INFERENCE]: a machine much wider than tall, or
  a part with a large flat opening, may need it moved. The message gives the numbers to judge
  by.
- A patch that finds no hole stops the measuring of that part's later patches. `preview_twin`
  reports that error itself (the agent's gap 4 of 2026-12-02, not fixed here).
- Reversing it means removing `patch_warnings` from `spec_warnings`. No spec or stored twin
  changes.
