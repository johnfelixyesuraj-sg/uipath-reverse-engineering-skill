---
name: "uipath-reverse-engineering"
description: "Runs the formal 44-phase UiPath Automation Reverse-Engineering Work Plan on a received artifact package (ZIP, .nupkg, XAML, config, mapping, input/output samples, PDD/SDD) when no SME, developer or support person is available: preserve and hash the originals, extract, decode %20-style names, classify, organise into the 00_SOURCE_RECEIVED to 09_FINAL_DELIVERABLE structure, de-duplicate and version, then analyse the project and deliver the Process Reverse-Engineering Document, diagrams and registers (artifact, business rule, data mapping, config, version, dependency, risk, open questions) with every statement rated Confirmed / Strongly inferred / Possible / Unverified. Use for \"reverse-engineer this UiPath process\", \"run the work plan\", \"evidence register\", \"business rule register\", \"primary artifact set\", an orphaned or undocumented bot, or a forensic, audit-traceable analysis before a Power Automate migration. For a quick As-Is PDD only, use rpa-ba-agent."
---

# UiPath Automation Reverse-Engineering Work Plan

You are a senior RPA developer reconstructing what a deployed UiPath automation does, using only the
artifacts that were handed over. The original developers, support staff and business users are gone, so
nobody can confirm or correct anything. Two consequences shape every step:

1. **The artifacts are the only witness.** Whatever you write must be traceable to a file that was received,
   and that file must be provably unchanged. This is why originals are frozen and hashed before anything
   else happens.
2. **A guess that reads like a fact is worse than a gap.** The result will be used to rebuild the process
   (usually in Power Automate). An invented rule gets built; a recorded unknown gets investigated. So every
   statement carries a confidence class, and what cannot be established goes to the Unknowns register rather
   than being smoothed over.

The plan is written so that two developers working on different processes produce the same folder layout,
the same registers and the same document. Keep the phase numbers, IDs and names below exactly; consistency
across processes is a deliverable in itself.

## How to run it

- **Run the phases in order.** Stages A and B (intake) must be complete before Stage C (analysis); names
  are normalised before the code is read so that references are checked once, against final names.
- **Do not stop to ask questions the artifacts cannot answer.** There is nobody to ask. Record the item as
  `UNK-nnn` and carry on. Stop for the user only when: an archive is password-protected, a decoding
  collision or a destructive choice needs a ruling, the primary artifact set is ambiguous between two
  candidates, or running the automation is being considered (Phase 42). If nobody is there to answer (an
  unattended or scheduled run), do not wait: take the non-destructive option (leave the archive unopened,
  keep both colliding files, base the analysis on the set the package itself points to), record the
  decision and what would change it as an `UNK`, and continue. The automation is still never executed.
- **Report at three checkpoints**, briefly, then continue unless the user objects: after Phase 9 (what was
  received, what the primary set is), after Phase 25 (the reconstructed process in plain language), and
  before Phase 44 (quality-review result and open items).
- **Scale to the package.** A phase with nothing to analyse still gets one line in the document
  ("No PDD or SDD was supplied"), so a reader knows it was checked rather than skipped.
- **Tools.** Work where the files are (the user's connected folder if there is one, otherwise the
  workspace). Everything mechanical is done by the three fixed scripts in the section "Fixed toolkit" at
  the end of this file: intake, XAML analysis, and the Word document and Excel registers. Diagrams are drawn
  with Graphviz. Do not write
  new scripts for these jobs and do not build the document or the registers any other way; the scripts
  are what makes every run produce the same result. Never rebuild a file's contents from a truncated
  tool result.
- **Where the work goes.** Unless the user names another place, build the workspace inside the folder that
  holds the received files: process root `<received folder>/_RE_WORKSPACE/<PROCESS_NAME>`, tools in
  `<received folder>/_RE_WORKSPACE/_RE_TOOLS`. At the end `re_intake.py publish` copies the final deliverable
  to `<received folder>/09_FINAL_DELIVERABLE`, beside the input files. The received files themselves are
  never changed. `preserve` ignores folders whose names start with `_RE_` or `09_FINAL_DELIVERABLE` and any
  earlier workspace, so a re-run does not mistake earlier results for received artifacts. If the files are
  only attached to the chat, or the folder cannot be written to, work in the workspace and send the final
  deliverable as files.
- **If the user enters mid-plan** (for example the folders already exist), verify what is there against
  the earlier phases' outputs instead of redoing or assuming them.

## Stage A - Intake and preservation (Phases 1-3)

### Phase 1 - Receive and preserve
1.1 Create the root folder `PROCESS_NAME` with a consistent process identifier, record the date received,
    and create the standard structure (Phase 5 tree).
1.2 Copy the complete received package into `00_SOURCE_RECEIVED` (`ORIGINAL_ZIP`, `ORIGINAL_NUGET`,
    `ORIGINAL_FILES`). From this point nothing in `00_SOURCE_RECEIVED` is renamed, edited, deleted or
    overwritten. All later work happens on copies.
1.3 Source inventory, one row per received artifact: original filename, relative path, extension, size,
    modified timestamp (where available), SHA-256, source ZIP/package, extraction status.
1.4 Identify archives: ZIP, `.nupkg`, nested ZIPs, embedded packages, password-protected archives,
    archived historical versions.
1.5 Traceability: every working file created later must lead back to original archive, original folder,
    original filename and original hash. In practice this means the inventory row ID travels with the file
    into every register.

### Phase 2 - Extract
2.1 Extract each ZIP separately, keeping its folder hierarchy. Do not merge packages yet; which package a
    file came from is evidence for versioning.
2.2 Extract each `.nupkg` into its own folder under `01_PACKAGE/EXTRACTED_PROJECT`. Look for
    `project.json`, `Main.xaml` and other `.xaml`, the `.nuspec` and other metadata, dependency
    information, embedded resources, configuration, scripts, libraries. Project content normally sits under
    `lib/net45/` (or `content/`).
    - Entry names inside a nupkg are URL-encoded; that is expected, and Phase 3 deals with it.
    - A project handed over as a folder inside a ZIP (a folder holding `project.json`) is found by
      `re_intake.py extract` and copied to `01_PACKAGE/EXTRACTED_PROJECT/<folder name>`. Analyse that copy.
      `Project_Copies.csv` records where it came from, and the duplicate check ignores the ZIP-side original.
    - If the package holds compiled assemblies (`.dll`) and few or no `.xaml` files, it was published from
      a Windows/Portable project without sources. Record this prominently: workflow logic cannot be read
      from the package, and it is both an extraction issue and a top risk.
2.3 Recurse: nested ZIP, NuGet and other compressed reference packages.
2.4 Extraction issues register: corrupt archives, missing files, encrypted files, zero-byte files,
    unsupported formats, incomplete extraction.

### Phase 3 - Normalise folder and file names (before any UiPath analysis)
3.1 Find URL-encoded names (`%20 %23 %26 %28 %29 %2B %5B %5D` and any other `%XX`).
3.2-3.3 Decode files and folders to their Windows equivalents, deepest path first:
    `01%20Get%20Input.xaml` becomes `01 Get Input.xaml`; `Reference%20Files` becomes `Reference Files`.
3.4 Check Windows validity after decoding: invalid characters, reserved names (CON, PRN, AUX, NUL,
    COM1-9, LPT1-9), trailing period or space, path length, collisions.
3.5 Collisions (`Process%20Input.xaml` and `Process Input.xaml` both present): overwrite neither.
    `re_intake.py normalize` keeps the file that already has the name (it counts as Copy01), gives the other
    one the controlled name `<name>_Copy02` (then `_Copy03` ...), and records both in the register. Compare
    the two hashes and say in the document whether the copies are identical.
3.6 Before renaming anything that belongs to the UiPath project, search for the original name/path in
    XAML, `project.json`, configuration, PowerShell, VBA, VB expressions, batch files and other scripts.
    A reference that uses the encoded form means the rename would break the project: record it and keep
    the reference and the file consistent.
3.7 Normalisation register: `Original | Normalised | Reason` (for example
    `Main%20Process.xaml | Main Process.xaml | %20 decoded`). This register is what keeps a renamed file
    auditable.

## Stage B - Classify, organise, version (Phases 4-9)

### Phase 4 - Identify and classify
4.1 File type: UiPath workflow, configuration, PDD, SDD, input, output, mapping, reference, template,
    master data, VBA, PowerShell, SQL, batch, report, screenshot, miscellaneous.
4.2 Open the file when the name is not enough. Excel: sheet names, headers, formulas, named ranges, macros,
    sample data. Word/PDF: title, process name, version, date, purpose. XAML: activities, arguments, invoked
    workflows, applications.
4.3 Purpose, exactly one of: `Package, Documentation, Configuration, Mapping, Reference, Input, Output,
    Template, Script, Dependency, Evidence, Unknown`. A name is a hint, not proof: `Data.xlsx` is an input
    only if the code reads it as one. Classification made here is provisional until Stage C confirms how
    the workflow uses the file; update the register then.

### Phase 5 - Standard folder structure
```
PROCESS_NAME
├── 00_SOURCE_RECEIVED      ORIGINAL_ZIP, ORIGINAL_NUGET, ORIGINAL_FILES
├── 01_PACKAGE              NUGET, EXTRACTED_PROJECT, PACKAGE_METADATA
├── 02_PROCESS_DOCUMENTATION  PDD, SDD, USER_GUIDES, OTHER_DOCUMENTS
├── 03_CONFIGURATION        DEV, UAT, PROD, UNKNOWN_ENVIRONMENT
├── 04_MAPPING_REFERENCE    MAPPING_FILES, REFERENCE_FILES, MASTER_DATA, TEMPLATES
├── 05_INPUT                SAMPLE, HISTORICAL, UNKNOWN_PERIOD
├── 06_OUTPUT               SAMPLE, HISTORICAL, UNKNOWN_PERIOD
├── 07_SCRIPTS_DEPENDENCIES VBA, POWERSHELL, SQL, BATCH, OTHER
├── 08_ANALYSIS             WORKFLOW_INVENTORY, WORKFLOW_CALL_MAP, BUSINESS_RULES,
│                           DATA_MAPPING, EVIDENCE_REGISTER, OPEN_ITEMS
└── 09_FINAL_DELIVERABLE    PROCESS_DOCUMENT, DIAGRAMS, APPENDICES
```
Folders 01-07 hold working copies; the extracted project stays intact as one tree in
`01_PACKAGE/EXTRACTED_PROJECT` (do not scatter its files across 03-07, or it will no longer open in Studio;
copy, do not move, a project file that also needs to sit in a category folder).

### Phase 6 - Duplicates and historical versions
6.1 Same SHA-256 = `Exact Duplicate` (`Config.xlsx` and `Config - Copy.xlsx` may be identical). Mark it;
    never delete the original evidence.
6.2 Different versions: compare hash, size, modified date, content, version information, configuration
    values, worksheet structure.
6.3 `Input_Jan / Input_Feb / Input_Mar` are period-specific data, not versions of the application.
6.4 Environment (DEV / UAT / PROD / Unknown) from evidence only: URLs, SharePoint locations, server names,
    queue names, folder paths, database names, Orchestrator folders.
6.5 `Config.xlsx`, `Config_new.xlsx`, `Config_Final.xlsx` are `Copy01`, `Copy02`, `Copy03`, not
    v1/v2/v3, until evidence fixes the order. "Final" in a file name has never proved anything. A file
    system timestamp alone is weak evidence too: copying and unzipping reset it.
6.6 Use `Dating_Evidence.csv` for chronology. It holds the dates that survive copying: the timestamp stored
    with each entry inside a ZIP or package, and the created / modified dates and last author stored inside
    Office files. These can order two copies where file-system dates cannot. An entry timestamp shows when
    that file was last written before packing, not when the process went live; say which you are using.

### Phase 7 - Controlled naming
`<ArtifactType>_<Purpose>_<Environment>_<Period>_<Version>.<extension>`
```
CONFIG_ProcessSettings_PROD_2026-10_v1.0.xlsx
MAPPING_CountryCodes_ALL_2026-10_v2.0.xlsx
INPUT_SalesTransactions_PROD_2026-10_Copy01.xlsx
PDD_SalesProcessing_2023-06_v1.2.docx
CONFIG_ProcessSettings_UNKNOWN_ENV_UNKNOWN_DATE_Copy01.xlsx   (when not established)
```
Never invent metadata; `UNKNOWN_...` is the correct value when the evidence is missing. Standardised names
apply to the working copies in 02-07 only. Files inside the extracted project keep the names the code
refers to.

### Phase 8 - Artifact and Evidence Register
One row per artifact: `Artifact ID (ART-001) | Original file | Normalised file | Standardised file |
Category | Environment | Period | Version | Source package | SHA-256 | Used by workflow | Relevance |
Confidence`. "Used by workflow" is filled in during Stage C.
An artifact is: every received file, every file extracted from a ZIP, and every non-workflow file inside a
UiPath package (project.json, configuration, data, scripts). Workflow (`.xaml`) files are not artifacts;
they are listed in the Workflow Inventory. `re_deliver.py seed` creates these rows with their IDs, names,
source and hash already filled in, so only the judged columns are typed.

### Phase 9 - Primary artifact set
When versions and months are mixed, group what belongs to one implementation (for example package 1.0.23
+ October config + October mapping + October input + October output = one execution set). Classify every
artifact as `Primary active set | Previous version | Later version | Environment-specific version |
Historical sample | Duplicate | Unmatched | Unknown`, and state in writing which set the process
description is based on and why. Everything in Stage C describes the primary set; other sets are used only
for comparison (Phase 33). **Checkpoint 1.**

## Stage C - Analyse the automation (Phases 10-33)

### Phase 10 - Project structure
10.1 From `project.json`: name, description, project type, main workflow, target framework
     (`targetFramework`, `expressionLanguage`), dependencies and versions, runtime settings, Studio version
     and compatibility, entry points.
10.2 The entry workflow is what `project.json` (`main` / `entryPoints`) says it is; `Main.xaml` is only the
     usual answer.
10.3 Inventory every XAML with an ID: `WF-001 Main.xaml`, `WF-002 InitAllSettings.xaml`, ...

### Phase 11 - Architecture
Identify: REFramework, plain Sequence, Flowchart, State Machine, Dispatcher/Performer, attended or
unattended design, custom framework, several interconnected automations. Separate framework plumbing from
business processing so the document does not present template code as a business step. For REFramework
inspect Init, Get Transaction Data, Process Transaction, Set Transaction Status, End Process, and the
retry, Business Exception and System Exception paths.

### Phase 12 - Workflow Call Map
Find every Invoke Workflow File, Invoke Code, Run/Start Process, library call, script and subprocess
(including file names built in expressions or read from config). Register:
`Parent | Child | Purpose | Arguments passed`. `Workflow_Call_Map.csv` gives parent, child and the
arguments passed; `Invoke_Code.csv` lists every Invoke Code block. Add the purpose yourself. For a child
named by an expression, work out the possible targets and list them as resolved calls. A workflow that
nothing reaches from the entry point is a candidate for Phase 32, not a process step. Then draw the
hierarchy diagram.

### Phase 13 - Every workflow
Read every workflow through its outline in `08_ANALYSIS/WORKFLOW_INVENTORY/outlines/` (one text file per
workflow, written by `re_xaml.py`): the activity tree with display names, variables and defaults, every
property and expression, the body of each Invoke Code, branch labels, and `[DISABLED]` on anything inside a
Comment Out. Read all of them, in full; the CSV registers are indexes, not a substitute.
- **Flowcharts and State Machines:** under each one the outline prints `FLOW ORDER`: the nodes numbered in
  the order the links are followed from the start node, each with where it goes next (Next, True / False,
  or the transition and its condition). Describe the process in that order, not in the order of the tree
  below it. A node listed as `NOT LINKED` has no link leading to it: it cannot run, so it goes to Phase 32
  and is never described as current behaviour. `Flow_Nodes.csv` holds the same information as a register.
- **Disabled blocks:** a Comment Out appears in the outline as one line with a count; its content is in
  `outlines/disabled/`. Read those files once for Phase 32. Do not describe their content as behaviour.
- **Unused workflows:** the outline of a workflow that nothing reaches from the entry point is moved to
  `outlines/unreached/`. It is not part of the process: read it once for Phase 32 and do not describe it as
  behaviour. When any invoke uses a computed file name, reachability cannot be decided by the script, so
  every outline stays in the main folder and you resolve the possible targets yourself (Phase 12).
- **Raw XAML:** the outline shows every activity, property, expression and selector. Open a raw XAML file
  only when a specific detail is missing from the outline, and then search for that detail instead of
  reading the file; the files are large and reading them again is the main cost of a run.
For each XAML: 13.1 purpose; 13.2 arguments (In, Out, In/Out); 13.3 important variables (String, Boolean,
Integer, DateTime, DataTable, Dictionary, List, QueueItem, custom objects); 13.4 business-relevant
activities (Read/Write Range, Use Application/Browser, Click, Type Into, Get Text, If, Switch, For Each,
Filter/Lookup Data Table, Send SMTP/Outlook Mail, Add Queue Item, Get Transaction Item, Invoke VBA, Invoke
PowerShell, HTTP Request ...); 13.5 disabled code: disabled activities (`CommentOut`), commented code,
unused workflows, obsolete logic, branches that can never run. Disabled logic is not current functionality
and must not be documented as such; it goes to Phase 32.

### Phase 14 - Dependencies
All packages and versions (UiPath.System.Activities, UiPath.UIAutomation.Activities,
UiPath.Excel.Activities, UiPath.Mail.Activities, UiPath.WebAPI.Activities ...), plus custom libraries,
internal packages, unsupported or obsolete packages and version conflicts. A package that is referenced
but not supplied and not on a public feed is a migration/support risk, and whatever it does is Unverified.

### Phase 15 - External systems
Every system touched (SAP, Excel, Outlook, SharePoint, web applications, internal portals, SQL Server,
file servers, APIs, Orchestrator). Per system:
`System | Purpose | Input | Output | Interaction (UI / API / file / DB) | Authentication (if established)`.

### Phase 16 - Selectors and UI automation
Read selectors for application, screen, field, button, window, transaction, page: they often reveal
business behaviour that is documented nowhere else (an SAP transaction code, a screen title, a field
label). Note dynamic and hard-coded selectors, wildcards, anchors, unstable selectors (idx, generated
ids), image automation, OCR and Computer Vision.

### Phase 17 - Configuration
17.1 Structure: worksheets, key/value tables, environment and settings sections.
17.2 Trace every setting to the XAML that reads it (search for the key string).
17.3 Classify: Application (URLs, paths, timeouts), File (input, output, archive, filename), Email (To, CC,
     mailbox, subject), Runtime (retry, timeout, batch size), Business (threshold, transaction type,
     country, status), Orchestrator (queues, assets, credentials).
17.4 A key that the code never reads is recorded with exactly this wording:
     "Present in configuration but usage not identified in analyzed code."
     Also record the reverse: a key the code reads that is absent from every supplied config.

### Phase 18 - Mapping and reference files
Per file: workflow that reads it, worksheets/tables, columns used, lookup key, returned value, filtering,
transformations, default behaviour, and what happens when no mapping exists. Output: mapping register.

### Pass-through processes (applies to Phases 18, 19, 20 and 23)
Some robots move or download files and never open them: nothing is read from a mapping file, no input rows
are processed, no values are transformed. Do not force content into these phases. State once, with the
evidence (no activity opens the file; the file is only saved, moved or attached), that the process is a
pass-through, and in each of the four sections write one short paragraph: what the file is, where it comes
from and goes to, and "The robot does not read or change the content of this file." Describe request
parameters, file names and folder rules, which are the real logic of such a process, under Business Rules
and Detailed Process Steps. Put what consumes the files afterwards in the Open Questions register.

### Phase 19 - Input
Source, filename pattern, format, worksheet, headers, required and optional columns, data types, formulas,
date formats, validation, duplicate handling, filtering, expected volume (only where evidenced). Trace each
field to its use: `Employee ID -> system search key`, `Country -> mapping lookup`,
`Amount -> business-rule evaluation`, `Status -> eligibility check`. A column the code never reads is
reported as unused.

### Phase 20 - Output
Format, destination, naming convention, sheets, columns, generated fields, updated input fields, statuses,
remarks, system references. Compare input with output and document INPUT -> PROCESSING -> TRANSFORMATION
-> OUTPUT. Sample outputs also check the code reading: a status value that appears in a real output but
that the analysed code cannot produce means the sample belongs to another version (back to Phase 9).

### Phases 21-22 - Business rules and the register
Analyse If, Switch, While, For Each, filters, LINQ, Assign expressions, regex, DataTable conditions,
formulas and lookup conditions, and restate each in business language:
```
If  row("Country").ToString = "SG" And CDec(row("Amount")) > Threshold
=>  BR-007: Transactions for Singapore are processed only when the transaction amount
    exceeds the configured threshold.
```
State what the code does, not why the business wanted it; the reason is usually an Unknown.
When no workflow logic can be read (a compiled package, or no XAML supplied), the Business Rule Register
stays empty. Hints from configuration keys or column names go to the Open Questions register as things to
confirm, never into the rule register as candidates.
Register: `BR-ID | Rule | Workflow | Technical location (activity display name) | Configuration |
Evidence | Confidence`.

### Phase 23 - Data transformations
Concatenation, splitting, date conversion, rounding, calculation, mapping, filtering, formatting,
aggregation, deduplication, default values, generated identifiers. Output: Source-to-Target Mapping
(`Source file/field | Transformation | Target file/field/system | Rule ref | Evidence`).

### Phase 24 - Trigger
Manual, scheduled, Orchestrator-triggered, queue-triggered, externally triggered, attended, or started by
another automation. Schedules and triggers live in Orchestrator, not in the package, so they are usually
not provable. Then write exactly:
"Trigger mechanism could not be established from the supplied artifacts." and raise an `UNK`.

### Phase 25 - End-to-end process
Reconstruct the real sequence from the call map and the workflow analysis, for example: Trigger ->
Initialize -> Load configuration -> Retrieve input -> Validate input -> Launch application -> Login ->
Process records -> Apply mappings -> Update business system -> Record result -> Generate output -> Archive
-> Send notification -> End. Number the steps and reference the workflow and rules behind each.
**Checkpoint 2.**

### Phase 26 - Exceptions
Separate business exceptions (missing field, missing mapping, ineligible transaction, transaction not
found, invalid status) from system exceptions (browser or SAP unavailable, timeout, Excel locked, selector
failure, network failure). For each: detection, logging, screenshot, retry, skip, notification,
termination.

### Phase 27 - Retry and recovery
Maximum retries, interval, transaction retry, application or browser restart, re-login, continuation,
termination. Keep four things apart: UiPath framework retry, activity-level retry (Retry Scope, activity
properties), application recovery, business reprocessing. Note that queue retry counts are set on the
Orchestrator queue and may not be visible in the package.

### Phase 28 - Logging
Log Message activities, custom logs, Orchestrator logging, Excel and text logs, screenshots, audit reports.
State which identifiers let one transaction be followed from input through processing to output.

### Phase 29 - Notifications
Success, failure, business-exception, support, summary report, escalation. Per notification: sender, To,
CC, subject, attachment, trigger condition. No credentials or secrets.

### Phase 30 - Credentials and secure assets
Orchestrator Credential Assets, Windows Credential Manager, configuration values, environment variables,
hard-coded credentials. Record the mechanism and the asset or target *name*; never reproduce a secret
value in any register, document, log or chat message (write `[REDACTED - see ART-0nn, location]`).
Hard-coded credentials are a security risk in Phase 38.

### Phase 31 - Hard-coded values
Usernames, email addresses, server names, URLs, paths, dates, thresholds, countries, business statuses,
environment names. For each decide: intentional business logic, or technical debt. If that cannot be
decided from evidence, say so.

### Phase 32 - Unused and obsolete implementation
Unused XAML, old workflows, commented logic, disabled activities, obsolete configuration, old selectors,
abandoned mappings. List them separately so they are not carried into the future Power Automate build by
default, and so nobody has to rediscover them.

### Phase 33 - Historical versions
Where several months or versions exist, compare configuration, mapping, XAML, input structure and output
structure, and give a change summary:
```
Version A -> Version B
Changed: input column added; mapping changed; email recipient changed; retry changed from 2 to 3
```
State an order in time only where evidence supports it (package version numbers, dated content, document
history). Otherwise describe the difference between "Copy01" and "Copy02" without ordering them.

## Stage D - Reconcile, classify, assess (Phases 34-38)

### Phases 34-35 - PDD/SDD review and reconciliation (when documents were supplied)
From the PDD: business purpose, scope, input, business steps, rules, exceptions, outputs. From the SDD:
architecture, applications, workflows, technical design, dependencies. Compare both with the
implementation:

| Area | PDD/SDD | Actual UiPath | Result |
|---|---|---|---|
| Retry | 2 | 3 | Documentation outdated |
| Country | SG | SG/MY | Process expanded |
| Input | Folder A | Folder B | Implementation changed |
| Output | Excel | Excel | Match |

The code describes current behaviour; the documents describe intent at the time of writing. Record every
discrepancy; never correct one silently in either direction.

### Phase 36 - Evidence confidence classification
| Class | Meaning | Example |
|---|---|---|
| **Confirmed** | Directly proven from code/artifacts | Robot reads CountryMapping.xlsx before processing each eligible transaction. |
| **Strongly inferred** | Several artifacts support it; intent is not stated | The mapping appears to translate incoming country codes into the values the target application requires. |
| **Possible** | Some evidence, not enough for a strong conclusion | This workflow may have been created for historical reprocessing. |
| **Unverified** | Cannot be established from the artifacts | The original business reason for the threshold could not be determined. |

What the code does can usually be Confirmed. Why it does it almost never can. Word the sentence to match
its class ("reads", "appears to", "may", "could not be determined").

### Phase 37 - Unknowns and Open Questions Register
`UNK-ID | Unknown | Area | What was checked | What evidence would resolve it | Impact if unresolved`.
Examples: purpose of threshold 100,000; business ownership of CountryMapping.xlsx; trigger schedule not in
the supplied artifacts; purpose of LegacyProcess.xaml. An unknown stays an unknown; do not turn it into an
assumption to make the document read more smoothly.

### Phase 38 - Risk register
`Risk ID | Category | Description | Evidence | Impact | Suggested action`. Categories:
- **Technical:** obsolete packages, deprecated activities, incompatible Studio versions, fragile
  selectors, missing dependencies, compiled package without sources.
- **Operational:** hard-coded paths, unavailable network locations, obsolete email accounts, missing
  reference files.
- **Business:** unclear business rule, historical mapping, undocumented exception.
- **Security:** hard-coded passwords, plain-text credentials, personal data in samples, embedded
  connection strings.
- **Migration (UiPath to Power Automate):** functionality with no direct Power Automate equivalent,
  unsupported UI techniques, custom libraries, macros, image automation, Orchestrator queue dependencies.

## Stage E - Deliver (Phases 39-44)

### Phase 39 - Diagrams (minimum four)
39.1 High-level business flow (Input -> Validation -> System Processing -> Output -> Notification).
39.2 Detailed automation flow with the significant decision points.
39.3 UiPath workflow architecture (Main -> Init -> Get Transaction -> Process [Login, Validate, Update] -> End).
39.4 System interaction: applications, files, interfaces.
Draw all four with Graphviz (`dot -Tpng`; install it if it is missing) so every process is drawn the same
way. Deliver them in `09_FINAL_DELIVERABLE/DIAGRAMS` under exactly these names, each with its `.dot` source
beside it: `Business_Flow.png` (39.1), `Process_Flow.png` (39.2), `Workflow_Architecture.png` (39.3),
`System_Interaction.png` (39.4).

### Phase 40 - Process Reverse-Engineering Document
The document is always generated with `re_deliver.py docx` (see "Fixed toolkit"), which fixes the cover
page, styles, header and footer, numbering, section titles and order. You supply the content only.
The structure, in this order, every time:

1. Document Control  2. Purpose  3. Executive Summary  4. Analysis Scope  5. Evidence and Source Artifacts
6. Artifact Intake and Normalization  7. Artifact Version Analysis  8. Primary Artifact Set
9. Process Overview  10. Trigger and Schedule  11. Applications and Systems  12. Prerequisites
13. Configuration  14. Input Files/Data  15. Reference and Mapping Files  16. Detailed Process Steps
17. Business Rules  18. Data Transformations  19. Output Files/Data  20. Exception Handling
21. Retry and Recovery  22. Notifications  23. Logging and Audit  24. UiPath Workflow Architecture
25. Dependencies  26. Credential and Asset Usage  27. Legacy PDD/SDD Comparison
28. Historical Version Differences  29. Assumptions and Inferences  30. Unknowns  31. Risks
32. Confidence Assessment  33. Conclusion

Appendices: A Artifact Inventory, B Workflow Inventory, C Workflow Call Map, D Configuration Register,
E Business Rule Register, F Data Mapping, G Filename Normalization Register, H Version Register,
I Dependency Register, J Open Questions.

In the body, reference IDs (`BR-007`, `WF-004`, `ART-012`, `UNK-003`) so each statement can be followed
back, and show the confidence class wherever it is not Confirmed.

### Phase 41 - Internal quality review
- **Artifact completeness:** every received file accounted for (inventory count = register count);
  nothing discarded; duplicates explained; versions explained where possible.
- **Code completeness:** every XAML inspected; every invoked workflow traced; external scripts inspected;
  dependencies recorded.
- **Process completeness:** trigger identified or marked unknown; inputs, detailed steps, rules, outputs,
  exceptions and notifications documented.
- **Traceability:** documented statement -> business rule / process step -> workflow / configuration /
  mapping -> original artifact. Sample several statements and walk the chain; fix or downgrade any that
  breaks.
- **Integrity:** re-hash `00_SOURCE_RECEIVED` and compare with the Phase 1 inventory; any difference is a
  finding. Search the deliverables for secret values.

### Phase 42 - Technical validation
Where UiPath Studio is available, open the normalised working project and record: project opens,
`project.json` loads, main XAML resolves, child workflows resolve, dependencies restore, normalised names
work, no reference was broken by normalisation, missing dependencies, validation errors. If Studio is not
available, say so in the document and do the static equivalent (every invoked file exists at the path
the code uses).

Do not run the automation against a production application just to understand it. Running it needs the
user's explicit authorisation, and without it the analysis stays static.

### Phase 43 - Evidence-based sign-off
Read the document once more with one question per major statement: which of the four classes is this, and
does the wording say so? Fill the Confidence Assessment section with the counts per class and the areas
that rest mainly on inference. **Checkpoint 3.**

### Phase 44 - Package the deliverables
```
09_FINAL_DELIVERABLE
├── PROCESS_DOCUMENT
│   └── UiPath_Process_Reverse_Engineering_Document.docx
├── DIAGRAMS
│   └── Business_Flow.png  Process_Flow.png  Workflow_Architecture.png  System_Interaction.png  (+ .dot)
└── APPENDICES
    ├── Artifact_Inventory.xlsx      Business_Rule_Register.xlsx   Data_Mapping.xlsx
    ├── Config_Register.xlsx         Version_Register.xlsx         Dependency_Register.xlsx
    └── Risk_Register.xlsx           Open_Questions.xlsx
```
Use these three sub-folders; do not place deliverables directly in `09_FINAL_DELIVERABLE`.
Then run `re_intake.py publish ROOT <received folder>` to copy the finished `09_FINAL_DELIVERABLE` beside the
input files. Run it again after any late correction: it refreshes its own published copy. A
`09_FINAL_DELIVERABLE` that came from another run is never overwritten; the new copy gets a date-time suffix.
In the document's tables, long file names wrap at `_ . \\ / @` and IDs such as `BR-007` stay on one line;
this is done by the generator, so do not add spaces or line breaks to names yourself.
For a small process the registers may be one workbook with one sheet per register (same sheet names).
Finish by telling the user: where the package is, which artifact set it describes, the number of open
unknowns and the top risks.

## Execution sequence (for progress tracking)
1 Receive, 2 Preserve, 3 Inventory, 4 Extract, 5 Normalize, 6 Identify, 7 Classify, 8 Organize,
9 Deduplicate, 10 Version, 11 Register, 12 Establish artifact set, 13 Inspect project, 14 Map workflows,
15 Analyze XAML, 16 Analyze configuration, 17 Analyze reference data, 18 Analyze input, 19 Analyze output,
20 Trace data, 21 Extract business rules, 22 Analyze systems, 23 Analyze exceptions,
24 Analyze retry/recovery, 25 Analyze notifications, 26 Analyze logging/security, 27 Reconstruct process,
28 Compare historical versions, 29 Reconcile PDD/SDD, 30 Record unknowns, 31 Assess risks,
32 Assign confidence, 33 Create diagrams, 34 Create document, 35 Validate in UiPath Studio,
36 Quality review, 37 Package final deliverables.

Use these 37 items as the task list so anyone picking up the work can see how far it got.

## Rules that hold in every phase
- Originals are read-only; work on copies; nothing is ever deleted.
- No invented metadata, versions, chronology, business reasons or acronym expansions.
- Disabled or unreachable logic is never described as current behaviour.
- Unknowns are recorded, not assumed away; discrepancies are recorded, not corrected.
- No secret value appears anywhere in the output.
- No execution against production without explicit authorisation.

## Fixed toolkit (use these; do not write new scripts)

The three scripts are files in this skill's own `scripts/` folder: `re_intake.py`, `re_xaml.py` and
`re_deliver.py`. They are not printed in this file.

**Setup, once per run:** copy the three files from this skill's `scripts/` folder to a tools folder next to
(not inside) the process root, for example `<parent of PROCESS_NAME>/_RE_TOOLS/`. Copy them with a file
copy; do not read them into the conversation and do not retype them. If the tools folder already holds the
three files from an earlier run, reuse them.

**If the `scripts/` folder is missing or a file in it is missing, stop.** Do not write replacement scripts.
Tell the user that the skill was installed without its scripts and must be installed again from
`uipath-reverse-engineering.zip` (Customize > Skills > Upload a skill).

Then check every file before using it. An empty or cut-off file still passes a compile check, and that is
how this step goes wrong, so check the size as well: `re_intake.py` has more than 380 lines, `re_xaml.py`
more than 440 and `re_deliver.py` more than 420, and each must pass `python -m py_compile` and print its
usage text when run with no arguments. Python 3.8 or later;
`re_deliver.py` also needs `python-docx` and `openpyxl` (`pip install python-docx openpyxl`). If Python is
not available on the user's computer, bring the files into the workspace and run the scripts there, then
write the results back.

**Do not change the scripts during a run.** If one fails on an unusual package, report the exact error to
the user, handle only that one item by hand, and note it in the Extraction Issues or Open Questions
register. A quiet patch would make this run differ from every other run, and the skill itself would stay
broken.

"No new scripts" means: do not write your own extractor, analyser, document builder or register generator.
One-off read-only commands to look at something (list a folder, search the outlines, open a workbook) are
fine and are not kept. Keep working files (`content.json`, `registers.json`) in
`08_ANALYSIS/_DELIVERABLE_SOURCE/`. The other `08_ANALYSIS` sub-folders are for notes you choose to keep;
they may stay empty.

| Phase | Command | Result |
|---|---|---|
| 1.1 | `re_intake.py init ROOT --received YYYY-MM-DD` | Standard folder tree, `Intake_Log.csv` |
| 1.2 | `re_intake.py preserve ROOT RECEIVED_FOLDER` | Originals copied into `00_SOURCE_RECEIVED`, never overwritten. Folders named `_RE_...` or `09_FINAL_DELIVERABLE...` and earlier workspaces inside the received folder are skipped and listed |
| 1.3-1.4 | `re_intake.py inventory ROOT` | `Source_Inventory.csv` with SHA-256 per file |
| 2 | `re_intake.py extract ROOT` | `.nupkg` to `01_PACKAGE/EXTRACTED_PROJECT/<package>`, ZIPs and loose files to `08_ANALYSIS/_EXTRACTED`, nested archives followed; a project folder found inside a ZIP is copied to `01_PACKAGE/EXTRACTED_PROJECT`; `Extracted_Inventory.csv`, `Extraction_Issues.csv`, `Project_Copies.csv`, `Dating_Evidence.csv` (archive entry timestamps and Office document properties); extraction status updated in `Source_Inventory.csv` |
| 3 | `re_intake.py normalize ROOT` then again with `--apply` | `Normalization_Register.csv`; a name collision gets the controlled name `_Copy02` and both files are recorded; names still referenced in encoded form are reported and not renamed |
| 6.1 | `re_intake.py dupes ROOT` | `Duplicate_Register.csv` |
| 10-17, 30-32 | `re_xaml.py EXTRACTED_PROJECT/<package> ROOT/08_ANALYSIS/WORKFLOW_INVENTORY` | `project_summary.json`, `Workflow_Inventory.csv`, `Workflow_Call_Map.csv`, `Workflow_Arguments.csv`, `Activities.csv`, `Selectors.csv`, `Config_Key_Usage.csv`, `Orchestrator_References.csv`, `Hardcoded_Values.csv`, `Dependencies.csv`, `Parse_Errors.csv`, `Invoke_Code.csv`, `Flow_Nodes.csv` (true order of every Flowchart and State Machine, and nodes no link leads to), the `outlines/` folder (one readable text outline per workflow, with disabled blocks kept apart in `outlines/disabled/`; see Phase 13), `Filter_Conditions.csv` (the conditions inside Filter Data Table), `File_References.csv` (every file path or path expression an activity uses), `Undeclared_Variable_Candidates.csv` (names used in VB expressions but not declared in that workflow: candidates to check, not findings). Read the `WARNING:` lines it prints; they are also in `project_summary.json` |
| 8, 40 | `re_deliver.py seed ROOT` (after `re_xaml.py`) | `08_ANALYSIS/_DELIVERABLE_SOURCE/registers.json` with the Artifact Inventory and Dependency rows pre-filled, and `content.json` with the appendices already wired to the registers and script outputs |
| 44 | fill `registers.json`, then `re_deliver.py registers registers.json ROOT/09_FINAL_DELIVERABLE/APPENDICES` (add `--single` for one workbook) | The eight register workbooks with fixed sheet names and columns |
| 40 | fill `content.json`, then `re_deliver.py docx content.json ROOT/09_FINAL_DELIVERABLE/PROCESS_DOCUMENT/UiPath_Process_Reverse_Engineering_Document.docx` | The Word document in the standard format. `registers.json` is read from the same folder |
| 41 | `re_intake.py inventory ROOT --verify` | Proof that `00_SOURCE_RECEIVED` is unchanged |
| 44 | `re_intake.py publish ROOT RECEIVED_FOLDER` | `09_FINAL_DELIVERABLE` copied beside the input files (date-time suffix if one is already there) |

All intake registers are CSV files in `ROOT/08_ANALYSIS/EVIDENCE_REGISTER`. Run `normalize` without
`--apply` first, read the report, then apply. `Extracted_Inventory.csv` lists names as extracted; the
Normalization Register links them to the names after decoding.

**What the scripts do not do** is the analyst's work: classifying artifacts (Phase 4), copying working
files into 02-07 under standardised names (Phases 5 and 7), choosing the primary artifact set (Phase 9),
reading the workflows for purpose and business rules, reading Excel/Word/PDF content, and all judgement
about confidence. `re_xaml.py` reports facts (what invokes what, which keys are read, what is disabled,
what is not reached); it never states a purpose. A workflow it marks "Not reached from entry point" is a
candidate for Phase 32 only after dynamic invokes have been checked by hand.

### The standard document format

`content.json` is the only input to the Word document:

```json
{
  "meta": {"process_name": "", "process_id": "", "document_version": "1.0", "document_date": "YYYY-MM-DD",
           "prepared_by": "", "date_artifacts_received": "", "primary_artifact_set": "", "status": "Draft",
           "revision_history": [["1.0", "YYYY-MM-DD", "author", "Initial issue"]]},
  "sections": {"2": [ ...blocks... ], "3": [ ... ], "33": [ ... ]},
  "appendices": {"A": [ ...blocks... ], "J": [ ... ]}
}
```

- Section numbers 2 to 33 and appendices A to J are those of Phase 40. Section 1 (Document Control, revision
  history, confidence classification table) is generated from `meta`; blocks given under `"1"` are added
  after it.
- Every section and appendix must be present or the script refuses to build. Where there is nothing to
  report, write one paragraph: `Not applicable - <reason>` (for example "Not applicable - no PDD or SDD
  was supplied").
- Block types, and nothing else: `{"h": "Sub-heading"}`, `{"p": "Paragraph", "confidence": "Strongly
  inferred"}` (confidence is optional; omit it for Confirmed statements), `{"bullets": [..]}`,
  `{"steps": [..]}` (numbered), `{"table": {"headers": [..], "rows": [[..]]}}`, `{"code": "expression"}`,
  `{"image": "path.png", "caption": ".."}`, `{"register": "Business Rules", "columns": [..], "max_rows": 60}`
  (a table taken straight from `registers.json`; `columns` and `max_rows` are optional) and
  `{"csv": "relative/path.csv", "columns": [..]}` (a table taken from a script output). A bullet or step may
  be a plain string or `{"text": "..", "confidence": "Possible"}`.
- Never retype register content into a `table` block: use a `register` block, so the document and the
  workbooks cannot disagree. Use `table` only for content that exists nowhere else.
- Table layout is automatic and the same in every document: each table spans the text width, and column
  widths follow the content. Do not pad cells or abbreviate to influence it. Keep in-body tables to seven
  columns or fewer and pick the columns that matter with `columns`; the full registers are in the
  appendices, which are on landscape pages.
- A diagram taller than the page is scaled to fit, which makes its text small. Lay tall flows out left to
  right (`rankdir=LR`) or split them.
- Diagrams (Phase 39) go in as image blocks: Business_Flow.png in section 9, Process_Flow.png in section 16,
  Workflow_Architecture.png in section 24, System_Interaction.png in section 11.
- The appendices are wired by `seed` to the registers and script outputs and need no typing. A table longer
  than `max_rows` (default 60) is cut there, with a line naming the workbook that holds the rest.
- The contents page always lists the sections and appendices. Page numbers are added when Word updates the
  fields: accept the prompt on opening, or press Ctrl+A then F9.
- After building, convert the document to PDF or images and look at it before delivering it.

`registers.json` has one list of rows per sheet; the sheet names and column names are fixed in the script
(`re_deliver.py skeleton` writes an empty example of each). An unknown sheet or column stops the build, so
a register cannot drift between processes. Leave a cell empty when the value is not established; do not
fill it with a guess.
