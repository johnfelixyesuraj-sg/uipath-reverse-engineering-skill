# Changelog

## 1.3.0 - 2026-11-29
- `SKILL.md` no longer contains the three scripts as text. They are used from the `scripts/` folder only.
  `SKILL.md` shrinks from about 30,000 to about 11,500 tokens, which is loaded on every run.
- The skill must be installed from `dist/uipath-reverse-engineering.zip` (or by copying the whole folder).
  If the `scripts/` folder is missing, the skill stops and says so; it does not write replacement scripts.
- No change to the scripts, the analysis, the document or the registers.
- Not yet measured by a full run; the expected saving is about 19,000 tokens per run plus a smaller
  context on every step.

## 1.2.0 - 2026-11-28
Closes seven of the eight limitations listed for 1.1.1. Validated by a third full run on the real package.

### Analysis
- Flowcharts and State Machines: the outline prints `FLOW ORDER`, the nodes in the order the links are
  followed from the start node, and marks nodes no link leads to as `NOT LINKED`. New register `Flow_Nodes.csv`.
- Disabled blocks (Comment Out) are one line in the main outline; their content goes to `outlines/disabled/`.
- Outlines of workflows nothing reaches from the entry point go to `outlines/unreached/` (only when no
  invoke uses a computed file name).
- Outline corrections: Send Hotkey keys shown, invoke arguments shown with their names, variables not
  repeated as properties, catch blocks shown, longer expressions kept whole.
- New rule for pass-through processes (robots that move files without opening them).
- Guidance to search raw XAML for a missing detail and not re-read it.

### Intake
- `Dating_Evidence.csv`: archive entry timestamps and Office document properties.
- Name collisions get the controlled name `_Copy02` (`_Copy03` ...) automatically; both files are recorded.
- `publish` refreshes its own published copy; a deliverable from another run is still never overwritten.

### Document format
- Long names wrap at `_ . \ / @`; IDs such as BR-007 stay on one line.
- The contents page is pre-filled with all sections and appendices. Page numbers appear after Word
  updates the fields (Ctrl+A, F9).
- Layout checked in Microsoft Word.

### Still open
- Content of the real-package document not reviewed by someone who knows the process.
- Name wrapping, contents page, publish refresh and the outline corrections were made after the third
  full run; tested on the scripts and real project files only.
- No UiPath Studio validation. Activity counts can run high. Fixed values inside longer expressions are
  not listed in `Hardcoded_Values.csv`. A client Word template is not used.

## 1.1.1 - 2026-11-28
- Results go beside the input files by default: the workspace is built in
  `<received folder>/_RE_WORKSPACE/<PROCESS_NAME>` and `re_intake.py publish` copies the finished
  `09_FINAL_DELIVERABLE` into the received folder (never overwriting an earlier one).
- `re_intake.py preserve` skips the skill's own folders (`_RE_...`, `09_FINAL_DELIVERABLE...`, earlier
  workspaces), so a re-run on the same folder does not treat earlier results as received artifacts.
- Added `UPLOAD_TO_GITHUB.md`.

## 1.1.0 - 2026-11-28
Changes after two test rounds and two full runs on a real production package.

### Document format
- Tables span the text width with fixed, content-sized columns; long names no longer break mid-word.
- Appendices are on landscape pages; tall diagrams are scaled to fit the page.
- New block types: `register` and `csv` (tables taken straight from the registers and script outputs),
  and confidence ratings on bullets and steps.
- `re_deliver.py seed` pre-fills the Artifact Inventory and Dependency registers and wires the appendices.

### Analysis
- `re_xaml.py` writes a readable outline of every workflow: all activities (named or not), variables and
  defaults, every property and expression, selectors, branch labels, disabled markers, and the code inside
  Invoke Code blocks (secrets redacted).
- Call map includes the arguments passed; new registers: `Invoke_Code.csv`, `Filter_Conditions.csv`,
  `File_References.csv`, `Undeclared_Variable_Candidates.csv`.
- Warnings for packages without XAML, a missing entry workflow, parse errors and C# projects.
- No false "hard-coded secret" hits on empty password fields; state machines inside workflows are detected.

### Intake
- A project delivered as a folder inside a ZIP is copied to `01_PACKAGE/EXTRACTED_PROJECT` automatically.
- Extraction status in the source inventory is updated after extraction.

### Instructions
- Scripts are taken from `scripts/` when present, otherwise extracted by program, then checked for size.
- Rules for unattended runs, for packages with no readable code, and for what counts as an artifact.
- Four named diagrams drawn with Graphviz; final deliverable always in three sub-folders.

### Known limitations
- Flowcharts are printed as a nested tree: the true step order and nodes that no arrow leads to must be
  checked in the raw XAML.
- The last outline change (unnamed activities) was tested on scripts and real project files, not yet
  through another full run.
- Dating evidence (archive entry timestamps, Office document properties) is not collected by the scripts.
- Name collisions are reported but not renamed automatically.
- The input, mapping and transformation phases fit transaction-processing robots best.

## 1.0.0 - 2026-11-28
- First version: 44-phase work plan in five stages, three checkpoints, four confidence classes.
- Fixed toolkit: `re_intake.py`, `re_xaml.py`, `re_deliver.py`.
- Fixed Word document format (33 sections, appendices A-J) and eight fixed registers.
- Tested on three synthetic packages: 52 / 52 checks passed.
