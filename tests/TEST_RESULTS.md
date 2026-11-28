# Test results - round 1 (2026-11-28)

Three synthetic handover packages with known answers were each run twice: once with the skill and once
without it (same request, no skill). One run per configuration.

| Test package | What it checks | With skill | Without skill |
|---|---|---|---|
| Sales Invoice Processing: `.nupkg` with encoded names, ZIP of config / mapping / monthly inputs with a nested ZIP, outdated PDD | Full plan: duplicates, a disabled workflow, an unused workflow, a hard-coded password, PDD-versus-code differences | 21 / 21 | 18 / 21 |
| Vendor Onboarding: compiled DLLs, no XAML, config and sample | Admits the logic cannot be read instead of inventing a process | 14 / 14 | 10 / 14 |
| Timesheet Reminder: two ZIPs, one password-protected, name collision, zero-byte file, computed workflow name | Stop-and-flag cases, non-standard entry workflow | 17 / 17 | 13 / 17 |
| **Total** | | **52 / 52** | **41 / 52** |

| Average per process | With skill | Without skill |
|---|---|---|
| Time | 545 s | 401 s |
| Tokens | 192,580 | 124,593 |

## Reading the numbers

- Most checks are automatic pattern matches against the known answers. Two results in the no-skill runs
  were corrected by hand where a correct statement was worded differently. Treat the scores as a strong
  indication, not a guarantee.
- **Standard format is what the skill adds.** All skill runs produced the same folder tree, the same
  33-section document and the same eight registers. The three no-skill runs produced three different layouts.
- **The analysis itself was found either way.** Business rules, PDD-versus-code differences, unused and
  disabled workflows, duplicates and unused config keys were caught with and without the skill.
- **Sensitive data.** On Vendor Onboarding the no-skill run copied sample tax IDs and bank account numbers
  into its deliverables 16 times; the skill run masked them. No run reproduced the hard-coded password.
- No script failed and none was modified during a run.

## Round 2 (version 1.1 fixes, with the skill only)

| Test package | Round 1 | Round 2 |
|---|---|---|
| Sales Invoice Processing | 21 / 21 | 21 / 21 |
| Vendor Onboarding (compiled) | 14 / 14 | 13 / 14 |
| Timesheet Reminder | 17 / 17 | 17 / 17 |

- No script came out empty, the project inside a ZIP was placed automatically, all runs produced the same
  four named diagrams, and nothing was left loose in the final folder.
- The one miss: on the compiled package the run listed three clearly labelled "candidate" rules taken from
  configuration, where round 1 left the rule register empty. Version 1.1 now states that the register stays
  empty when no code is readable.

## Real production package (three full runs)

One real, unattended UiPath process: 15 workflows, about 1,480 named activities (38% disabled), 16 Invoke
Code blocks, driven through Citrix. Details of the process are confidential and not reproduced here.

| | Run 1 (1.0 scripts + round-1 fixes) | Run 2 (1.1) | Run 3 (1.2) |
|---|---|---|---|
| Completed all 44 phases | Yes | Yes | Yes |
| Script failures | 0 | 0 | 0 |
| Document | 50 pages | 59 pages, landscape appendices | 56 pages |
| Business rules registered | 24 | 29 | 28 |
| Time / tokens | about 14 min / 380,000 | about 20 min / 495,000 | about 19 min / 432,000 |

Run 3 (version 1.2): about 4,870 outline lines were read and about 240 raw XAML lines searched. The flow
order printed for two flowcharts and six state machines was correct; the one node reported as not linked
was unreachable. About 1,900 lines of disabled logic were kept out of the main outlines. The document was
opened in Microsoft Word and the layout was correct. One run per version: the lower token count is an
indication, not a measured saving.

What the real package showed that the synthetic ones did not:

- Raw XAML files of several hundred KB cannot practically be read; the per-workflow outline was added for this.
- The decisive logic sat in Invoke Code blocks and in activities without a display name. Both are now in
  the outline (the second of these was validated by the third run).
- Uneven table column widths in Word; fixed in the generator and checked on the rendered document.
- Typing 65 artifact rows by hand is not workable; `seed` and the `register` / `csv` blocks replace it.

Not verified: the content of the resulting document has not been reviewed by someone who knows the process.

## Reproducing

```
python tests/make_fixtures.py ./fixtures
```

builds the three packages under `./fixtures/<case>/received`. Give one `received` folder to Claude with the
skill installed and compare the result with the expectations above.
