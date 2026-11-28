# UiPath Reverse-Engineering Skill for Claude

A Claude skill that runs a formal, 44-phase **UiPath Automation Reverse-Engineering Work Plan** on a
handed-over artifact package (ZIP, `.nupkg`, XAML, config, mapping, input/output samples, PDD/SDD) when
no SME, developer or support person is available.

It produces the same deliverable every time:

- a standard `00_SOURCE_RECEIVED` to `09_FINAL_DELIVERABLE` workspace with the originals preserved and hashed;
- a **Process Reverse-Engineering Document** (Word, 33 fixed sections plus appendices A to J);
- eight **registers** (Excel): artifact inventory, business rules, data mapping, configuration, versions,
  dependencies, risks, open questions;
- process, architecture and system diagrams;
- every statement rated **Confirmed / Strongly inferred / Possible / Unverified**.

Typical use: documenting an orphaned or undocumented UiPath bot before enhancement or migrating it to another RPA platform.

<img width="1536" height="1024" alt="image" src="https://github.com/user-attachments/assets/577c02be-9709-449f-97df-4e44f6bbf318" />

## Repository layout

```
uipath-reverse-engineering/        the skill (this folder is what you install)
  SKILL.md                         instructions (the scripts are in scripts/)
  scripts/                         the same three scripts as plain files, for reading and review
    re_intake.py                   Phases 1-6: workspace, preserve, hash, extract, normalise names, duplicates
    re_xaml.py                     Phases 10-17, 30-32: static analysis; outline of every workflow in true flow order
    re_deliver.py                  Phases 8, 40, 44: pre-filled registers, fixed-format Word document and Excel registers
dist/
  uipath-reverse-engineering.zip   ready-to-upload skill package
docs/
  UiPath_Reverse_Engineering_Skill_Guide.pdf     what it is, prerequisites, install, use
  UiPath_Reverse_Engineering_Skill_Overview.pptx presentation: stages, phases, benefits, next steps
tests/
  make_fixtures.py                 builds three synthetic handover packages with known answers
  TEST_RESULTS.md                  results of the first test round
CHANGELOG.md
UPLOAD_TO_GITHUB.md                how to put this package into a GitHub repository
```

The scripts are files in `scripts/` and are not repeated in `SKILL.md` (since 1.3.0), which keeps the skill
text at about a third of its former size. Install the skill from the ZIP so that the `scripts/` folder is
installed with it; `SKILL.md` alone does not work.

## Prerequisites

- A Claude plan with **Skills** and **code execution and file creation** enabled.
- **Python 3.8+** wherever the scripts run (Claude's own workspace has it). `re_intake.py` and `re_xaml.py`
  use the standard library only; `re_deliver.py` needs `python-docx` and `openpyxl`.
- The received artifacts in one folder. A `.nupkg` published **with sources** (XAML) is needed for a full
  analysis; a compiled package is still processed, but the logic is reported as not readable.
- **Graphviz** (`dot`) for the four diagrams.
- Optional: UiPath Studio for Phase 42 validation.

## Install

**Claude app (personal):** Customize > Skills > "+" > Create skill > Upload a skill, and choose
`dist/uipath-reverse-engineering.zip`.

**Claude Code:** copy the `uipath-reverse-engineering` folder to `~/.claude/skills/` (all projects) or to
`.claude/skills/` in a project.

**Whole organisation:** an owner uploads the same ZIP under Organization settings > Plugins & skills.

Menu names change from time to time; see <https://support.claude.com/en/articles/12512180-use-skills-in-claude>.

## Use

Give Claude the folder (or attach the files) and ask, for example:

> Reverse-engineer this UiPath process. Everything I received is in `D:\Handover\SalesInvoice`.
> Nobody who built it is available. Run the full work plan and give me the deliverable package.

By default the finished `09_FINAL_DELIVERABLE` folder is written beside the input files, and the working
folders go into `_RE_WORKSPACE` in the same place. The received files are never changed.

Claude reports at three checkpoints (after intake, after reconstructing the process, before packaging) and
stops only for a password-protected archive, a file-name collision, an ambiguous primary artifact set, or
before running the bot.

The full guide is in `docs/UiPath_Reverse_Engineering_Skill_Guide.pdf`.

## Status

Version 1.3.0. Tested in two rounds on three synthetic packages and run three times, end to end, on one real
production package (see `tests/TEST_RESULTS.md`). Known limitations are listed in the guide and in
`CHANGELOG.md`.

## Safety rules built into the skill

Originals are never modified or deleted. No secret value is reproduced in any output. Disabled or
unreachable logic is never described as current behaviour. Unknowns are recorded, not assumed. The bot is
never executed against production without explicit authorisation.

