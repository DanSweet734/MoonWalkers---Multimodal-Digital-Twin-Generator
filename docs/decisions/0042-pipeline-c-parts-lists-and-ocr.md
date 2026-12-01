# 0042 - Pipeline C reads a manual's parts lists, with OCR as an option

- **Status:** proposed (drafted by Claude Code for Kiran, 2026-11-17, as 0037; renumbered 0042 on 2026-11-30, when merging `main`, whose 0037 is the hand's fingers). The answers to decision
  0021's questions, at the end, are drafts for Kiran to confirm.
- **Date:** 2026-11-17
- **Decided by:** team (Kiran, Pipeline C's owner; Daniel for the shared `pyproject.toml` and
  `uv.lock`)
- **Answers:** decision 0021's questions for the pipeline owners, for Pipeline C

## Context
Pipeline C takes layout drawings and schematics (input types 5 and 6, `orchestrator/router.py`).
Until now `create_pipeline()` returned the PoC's stub, which runs only in the tests (decision
0021). Kiran's branch `feat/pipeline-c` replaces it. Its first versions were tried on the Grizzly
T33901/T33902 manual (`data/machines/grizzly-t33901/inputs/documents/`, 56 PDF pages):
- **What the manual offers Pipeline C.** Its parts lists (PDF pp. 49-50 for the T33901, pp. 52-53
  for the T33902) print a reference, a part number and a description per row under a "REF PART #
  DESCRIPTION" header, with a title such as "T33901 Main Parts List". There are no sizes or
  positions. The exploded views beside them are drawings with numbered callouts (worklog
  2026-10-26).
- **One geometry per twin.** Decision 0021: one result per twin carries parts and joints, Pipeline
  B's. Pipeline C's results must not.
- **A manual can cover several models:** this one covers two, with a parts list each.
- **Some pages have no text layer.** On this manual only the back cover (PDF p. 56) has under
  40 characters; it is printed as a picture. A scanned manual would be all such pages.
- **Information must not be lost silently** (Kiran's goal for 0.2.0, 2026-11-16).

## Options considered
1. **What a result carries.**
   - (a) **One fact per row**, key `part_<ref>` (`part_70_1` for "70-1"), value "part number
     description", citing the PDF page, the list's title and the row as printed. No contract
     change: `Fact.value` may be a string (`contracts/pipeline_result.py`).
   - (b) Contract `Part`s, one per row. A parts list has no geometry, and decision 0021 keeps
     geometry in one result.
   - (c) A new contract field for a bill of materials. Clearer than facts, but it is a contract
     change for every pipeline (rule 6). Kept for later, if the platform needs to use the list.
2. **A manual with several models.**
   - (a) The first model, with a warning naming the others (0.1.0).
   - (b) The requested model (`model=`); none found gives no facts and a warning, so another
     machine's parts are never given as the requested one's (0.2.0).
3. **Pages without a text layer.**
   - (a) Text layer only: pages without one are reported, never read.
   - (b) OCR on every page: slow (about 30 s a page on this machine's CPU), and OCR misreads
     characters that the text layer has exactly.
   - (c) **`mode="auto"`**: the text layer, and OCR only for pages with under 40 characters;
     `"text"` and `"ocr"` remain for a reviewer who wants either.
4. **Which OCR engine.** EasyOCR (Apache License 2.0; Ava's choice for Pipeline A) was the only one
   researched (worklog 2026-11-16). It needs PyTorch. Others, such as Tesseract, were not
   researched.
5. **Where EasyOCR is installed.**
   - (a) In `dependencies`: everyone gets PyTorch (torch 2.15.0's Windows wheel is 120.9 MiB,
     with opencv 45.6 MiB and scipy 35.0 MiB; `uv sync` output, 2026-11-17).
   - (b) **An optional extra, `ocr`** (`uv sync --extra ocr`). Without it, Pipeline C runs and
     reports "the OCR engine is not installed" for the pages that need OCR.

## Decision
- 1(a): one cited string fact per row; no parts or joints.
- 2(b), with 2(a) when no model is requested.
- 3(c), with EasyOCR (4) behind a pluggable `OcrReader`, installed as the optional extra `ocr`
  (5b). Facts read by OCR have confidence 0.6 (0.9 from the text layer) and "PDF p. N (OCR)" in
  their locator.
- **The exploded view (0.3.0, 2026-11-17):** each part also cites its callout on the model's
  exploded view, read from the drawing's text boxes (no OCR, no image model): "PDF p. 48,
  exploded view, callout 63 at (257, 505) pt, 10 pt wide". A second citation on the same fact, so
  the contract does not change. On the T33901 manual, all 151 parts are found on p. 48, and the
  T33902's 152 on p. 51.
- **The callout's line (0.4.0, 2026-11-17):** the same citation ends with where the callout's
  leader touches the part, ", pointing to (238, 507) pt", read from the page's vector lines (the
  open line starting within 6 pt of the callout). Chosen over a vision model and a segmentation
  model because it is local, installs nothing, and each point can be checked on the page. On
  the T33901 manual: 151 of 151 on p. 48, 152 of 152 on p. 51, checked by eye on p. 48 (worklog
  2026-11-17). It is a point on the drawing, not a size or a place on the real machine.
- **Sub-assemblies (0.5.0, 2026-11-30):** each dashed box around two or more callouts is a fact
  of its own, `assembly_70` = "70-1, 70-2, ...", citing the box and its dashed line to the
  parent's callout. On the T33901 manual: 4 of 4 on p. 48 and on p. 51, all with their parent
  (worklog 2026-11-30). The solid lines through parts that stack on one axis were tried and not
  built: which parts each one runs through could not be read reliably.
- **The wiring diagram (0.6.0, 2026-11-30):** a page titled "Wiring Diagram" (or "Electrical
  Diagram", "Schematic") is read as a schematic: each labelled component is a fact,
  `electrical_on_off_switch` = "ON/OFF Switch: DKLD AN17, 20A 125V", citing its label. On the
  T33901 manual: 10 of 10 components on PDF p. 46 (worklog 2026-11-30). The wires between them
  are not read yet, so Pipeline C gives no circuit.
- **A scanned exploded view (0.7.0, 2026-11-30):** when the text layer has no exploded view,
  the scans whose OCR'd text holds half the references are read again by EasyOCR for their
  words' positions, with settings measured on p. 48 (141 of 151 right, none wrong). Callouts
  so found say "(OCR)" in their citation. On a test copy of the manual whose drawing is a
  picture: 138 of 151 found, the rest reported (worklog 2026-11-30). A scan's leaders and dashed
  boxes are not read.
- **Machine layout drawings (0.8.0, 2026-11-30):** a layout drawing (input type 5) is, in this
  project, a manufacturer's dimensioned drawing of the machine (the HA5C's, Haas's TM-1 and
  VF-3 "Machine Layout Drawing"). Each dimension printed with a name becomes a fact in metres
  (SI, as the contract asks), from its millimetres, `dimension_x_axis_travel` = 1.016 m, with
  "40in / 1016mm" as printed; a pair whose millimetres disagree with its inches is a warning
  and no fact. Dimensions with no name are not read, their meaning being in the drawing's lines.
  VF-3: 34 named of 136; TM-1: 11 of 82; HA5C: 1 of 19 (worklog 2026-11-30).
- **The machine a layout drawing is of (0.9.0, 2026-11-30):** with no parts list, the identity
  comes from the layout drawing: the model from its title, or the model code printed on most of
  its pages; the maker from a copyright line, if any (confidence 0.9 with one, 0.7 without).
  HA5C: Haas Automation, Inc., HA5C; VF-3/SS and TM-1/TM-1P: model only.
- Self-checks, each an issue for the reviewer:
  - pages with almost no text (one warning per file, listing them);
  - printed part numbers against rows read, per parts-list page (a warning if they differ);
  - a titled list with no rows (a warning);
  - parts tables without a title, or in another layout (info);
  - files that are not PDFs, missing or broken (a warning; the other files still run).

## Consequences
- **Measured on the T33901 manual (worklogs 2026-10-29, 2026-11-16, 2026-11-17).**
  - Text layer: 151 rows on PDF pp. 49-50; the count check finds 112 = 112 and 39 = 39 (the
    manual itself skips ref 96).
  - OCR alone on the same pages: 149 of 151 rows read, all 149 part numbers right, 131 rows
    exact (87%). It invented no reference. The two missed rows (ref 1, ref 70-14) were caught
    by the count check. Description errors are character swaps ("SMM" for "5MM", "M1o" for
    "M10").
- **The 0.6 confidence is a choice, not a measure** `[INFERENCE]`. It marks OCR'd facts for review.
  EasyOCR's own confidence was tried per row and does not tell right rows from wrong ones (median
  0.74 against 0.70 on pp. 49-50), so it is not used. A row with a letter mixed into a number
  (`M1o-1.5`) gets 0.4 and a warning: on pp. 49-50 that rule caught 6 of OCR's 18 wrong rows and
  none of its 131 right ones (worklog 2026-11-17).
- **Easier:** a reviewer sees every part with its page; the dashboard and the knowledge base take
  the facts as they are (no contract change); scanned manuals can be read where EasyOCR is
  installed.
- **Harder:**
  - The facts are per machine (`part_63` means something else on another machine), and nothing
    links them to Pipeline B's parts yet.
  - OCR costs about 30 s a page on the CPU. The `ocr` extra installs PyTorch's CPU build;
    `gpu=True` would need a CUDA build.
  - **The platform cannot pass `model` yet.** `Pipeline.run(job_id, sources)` takes no
    request, so the orchestrator's Pipeline C always uses the first model. Passing the
    requested machine would be a change to the shared interface, discussed with Daniel first.
- **To reverse:** 1(c) needs a contract version and a decision record; dropping OCR means
  removing the extra and `ocr.py`, and the pipeline reports pages it cannot read, as in 0.1.0.

## Answers to decision 0021's questions (drafts, for Kiran to confirm)
- **Does the pipeline need anything the backend lacks?** EasyOCR, with PyTorch, for scanned
  pages only, as the optional extra `ocr` (sizes above). No GPU is needed. The first OCR read
  downloads EasyOCR's models to `~/.EasyOCR/model`.
- **Will results carry parts or joints?** Not in 0.2.0: facts only. A later version reading
  exploded views might find which parts connect; that would be discussed with Daniel first, under
  the one-geometry rule.
- **Is 0.5% agreement for numbers right?** Pipeline C's facts are strings, so it does not apply
  yet.
- **Is a command line enough?** Yes, with Pipeline C's demo page
  (`uv run python -m moonwalkers.pipelines.c.demo`, http://127.0.0.1:8001/), which shows each
  part with a preview of its page, and its callout and point on the exploded view.
