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

The three scripts below are part of this skill. They are stored here as text because that is how the skill
is saved.

**Setup, once per run:** put the three scripts in a tools folder next to (not inside) the process root, for
example `<parent of PROCESS_NAME>/_RE_TOOLS/`. If this skill's own folder has a `scripts/` directory holding
the three files, copy them from there. Otherwise take each code block below out of this file with a small
program (do not retype them) and write it to that folder unchanged. If the tools folder already holds the
three files from an earlier run, reuse them.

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

### re_intake.py

```python
#!/usr/bin/env python3
"""re_intake.py - UiPath reverse-engineering intake (Phases 1-6). Standard library only.
Fixed tool of the uipath-reverse-engineering skill: run it as is, do not rewrite it per process.

  python re_intake.py init      ROOT [--received YYYY-MM-DD]
  python re_intake.py preserve  ROOT SOURCE_FOLDER
  python re_intake.py inventory ROOT [--verify]
  python re_intake.py extract   ROOT
  python re_intake.py normalize ROOT [--apply]
  python re_intake.py dupes     ROOT
  python re_intake.py publish   ROOT TARGET_FOLDER
All registers are CSV files in ROOT/08_ANALYSIS/EVIDENCE_REGISTER.
"""
import argparse, csv, datetime, hashlib, os, re, shutil, sys, zipfile
from urllib.parse import unquote

TREE = {
    "00_SOURCE_RECEIVED": ["ORIGINAL_ZIP", "ORIGINAL_NUGET", "ORIGINAL_FILES"],
    "01_PACKAGE": ["NUGET", "EXTRACTED_PROJECT", "PACKAGE_METADATA"],
    "02_PROCESS_DOCUMENTATION": ["PDD", "SDD", "USER_GUIDES", "OTHER_DOCUMENTS"],
    "03_CONFIGURATION": ["DEV", "UAT", "PROD", "UNKNOWN_ENVIRONMENT"],
    "04_MAPPING_REFERENCE": ["MAPPING_FILES", "REFERENCE_FILES", "MASTER_DATA", "TEMPLATES"],
    "05_INPUT": ["SAMPLE", "HISTORICAL", "UNKNOWN_PERIOD"],
    "06_OUTPUT": ["SAMPLE", "HISTORICAL", "UNKNOWN_PERIOD"],
    "07_SCRIPTS_DEPENDENCIES": ["VBA", "POWERSHELL", "SQL", "BATCH", "OTHER"],
    "08_ANALYSIS": ["WORKFLOW_INVENTORY", "WORKFLOW_CALL_MAP", "BUSINESS_RULES", "DATA_MAPPING",
                    "EVIDENCE_REGISTER", "OPEN_ITEMS", "_EXTRACTED"],
    "09_FINAL_DELIVERABLE": ["PROCESS_DOCUMENT", "DIAGRAMS", "APPENDICES"],
}
ARCHIVE_EXT = {".zip", ".nupkg"}
TEXT_EXT = {".xaml", ".json", ".ps1", ".psm1", ".bat", ".cmd", ".vbs", ".bas", ".cls", ".txt",
            ".config", ".xml", ".sql", ".py", ".csv", ".nuspec"}
RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {f"LPT{i}" for i in range(1, 10)}
INVALID = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
ENCODED = re.compile(r"%[0-9A-Fa-f]{2}")
OFFICE_EXT = {".docx", ".docm", ".xlsx", ".xlsm", ".pptx", ".pptm"}
OFFICE_FIELDS = ("created", "modified", "creator", "lastModifiedBy", "lastPrinted", "revision", "Application", "AppVersion")


def office_properties(path):
    """Dates and authorship stored inside an Office file, which copying and unzipping do not reset."""
    out = []
    try:
        with zipfile.ZipFile(path) as z:
            for part in ("docProps/core.xml", "docProps/app.xml"):
                if part in z.namelist():
                    text = z.read(part).decode("utf-8", "ignore")
                    for f in OFFICE_FIELDS:
                        m = re.search(r"<(?:\w+:)?%s[^>]*>([^<]+)<" % f, text)
                        if m:
                            out.append((f, m.group(1).strip()))
    except Exception:
        pass
    return out


def reg(root, name):
    d = os.path.join(root, "08_ANALYSIS", "EVIDENCE_REGISTER")
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, name)


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  wrote {path} ({len(rows)} rows)")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def walk_files(base):
    for d, _, files in os.walk(base):
        for n in sorted(files):
            yield os.path.join(d, n)


def mtime(path):
    return datetime.datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d %H:%M:%S")


def cmd_init(a):
    for top, subs in TREE.items():
        for s in subs:
            os.makedirs(os.path.join(a.root, top, s), exist_ok=True)
    received = a.received or datetime.date.today().isoformat()
    p = reg(a.root, "Intake_Log.csv")
    if not os.path.exists(p):
        write_csv(p, ["Process", "Date received", "Workspace created"],
                  [[os.path.basename(os.path.abspath(a.root)), received, datetime.date.today().isoformat()]])
    print("Workspace ready:", a.root)


def received_files(source, root):
    """Files that were handed over: everything in source except this skill's own folders."""
    root = os.path.abspath(root)
    for d, dirs, files in os.walk(source):
        keep = []
        for x in sorted(dirs):
            full = os.path.abspath(os.path.join(d, x))
            if (x.startswith(("_RE_", "09_FINAL_DELIVERABLE")) or full == root
                    or os.path.isdir(os.path.join(full, "00_SOURCE_RECEIVED"))):
                print("  SKIPPED (this skill's own folder, not a received artifact):", os.path.relpath(full, source))
            else:
                keep.append(x)
        dirs[:] = keep
        for n in sorted(files):
            yield os.path.join(d, n)


def cmd_preserve(a):
    dst_root = os.path.join(a.root, "00_SOURCE_RECEIVED")
    n = skipped = 0
    for src in received_files(a.source, a.root):
        rel = os.path.relpath(src, a.source)
        ext = os.path.splitext(src)[1].lower()
        bucket = "ORIGINAL_ZIP" if ext == ".zip" else "ORIGINAL_NUGET" if ext == ".nupkg" else "ORIGINAL_FILES"
        dst = os.path.join(dst_root, bucket, rel)
        if os.path.exists(dst):
            skipped += 1
            print("  EXISTS (not overwritten):", rel)
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        n += 1
    print(f"Preserved {n} file(s), {skipped} already present. Do not change 00_SOURCE_RECEIVED from now on.")


def cmd_inventory(a):
    base = os.path.join(a.root, "00_SOURCE_RECEIVED")
    rows = []
    for i, p in enumerate(walk_files(base), 1):
        rel = os.path.relpath(p, base).replace(os.sep, "/")
        ext = os.path.splitext(p)[1].lower()
        rows.append([f"SRC-{i:03d}", os.path.basename(p), rel, ext, os.path.getsize(p), mtime(p), sha256(p),
                     rel.split("/")[0], "Archive - pending extraction" if ext in ARCHIVE_EXT else "Not an archive"])
    path = reg(a.root, "Source_Inventory.csv")
    if a.verify:
        if not os.path.exists(path):
            sys.exit("No Source_Inventory.csv to verify against.")
        with open(path, encoding="utf-8-sig") as f:
            old = {r["Relative path"]: r["SHA-256"] for r in csv.DictReader(f)}
        new = {r[2]: r[6] for r in rows}
        bad = [k for k in old if new.get(k) != old[k]] + [k for k in new if k not in old]
        print("INTEGRITY OK: 00_SOURCE_RECEIVED matches the inventory." if not bad
              else "INTEGRITY FAILED for:\n  " + "\n  ".join(sorted(set(bad))))
        sys.exit(1 if bad else 0)
    write_csv(path, ["Source ID", "Original filename", "Relative path", "Extension", "Size (bytes)",
                     "Modified", "SHA-256", "Source folder", "Extraction status"], rows)


def safe_extract(zpath, dest, issues, label, dates):
    """Extract one archive. Returns list of extracted file paths."""
    out = []
    try:
        z = zipfile.ZipFile(zpath)
    except Exception as e:
        issues.append([label, "", "Corrupt or unsupported archive", str(e)])
        return out
    with z:
        for info in z.infolist():
            if info.is_dir():
                continue
            if info.flag_bits & 0x1:
                issues.append([label, info.filename, "Encrypted / password-protected", "Not extracted"])
                continue
            target = os.path.normpath(os.path.join(dest, *info.filename.replace("\\", "/").split("/")))
            if not target.startswith(os.path.normpath(dest) + os.sep):
                issues.append([label, info.filename, "Unsafe path in archive", "Not extracted"])
                continue
            try:
                os.makedirs(os.path.dirname(target), exist_ok=True)
                with z.open(info) as s, open(target, "wb") as t:
                    shutil.copyfileobj(s, t)
                out.append(target)
                dates.append([label + " > " + info.filename, "Archive entry timestamp", "modified",
                              "%04d-%02d-%02d %02d:%02d:%02d" % info.date_time])
                if info.file_size == 0:
                    issues.append([label, info.filename, "Zero-byte file", "Extracted"])
            except Exception as e:
                issues.append([label, info.filename, "Incomplete extraction", str(e)])
    return out


def cmd_extract(a):
    src = os.path.join(a.root, "00_SOURCE_RECEIVED")
    work = os.path.join(a.root, "08_ANALYSIS", "_EXTRACTED")
    proj = os.path.join(a.root, "01_PACKAGE", "EXTRACTED_PROJECT")
    issues, rows, queue, dates = [], [], [], []

    def dest_for(archive, parent_dir=None):
        name = os.path.splitext(os.path.basename(archive))[0]
        if archive.lower().endswith(".nupkg"):
            return os.path.join(proj, name)
        return os.path.join(parent_dir or work, name + ("__nested" if parent_dir else ""))

    for p in walk_files(src):
        rel = os.path.relpath(p, src).replace(os.sep, "/")
        if os.path.splitext(p)[1].lower() in ARCHIVE_EXT:
            queue.append((p, rel, None))
        else:
            d = os.path.join(work, "_LOOSE_FILES", os.path.relpath(p, src).split(os.sep, 1)[-1])
            if not os.path.exists(d):
                os.makedirs(os.path.dirname(d), exist_ok=True)
                shutil.copy2(p, d)
            rows.append([os.path.relpath(d, a.root).replace(os.sep, "/"), rel, "(loose file)", os.path.getsize(d), sha256(d)])
            if os.path.getsize(d) == 0:
                issues.append([rel, "", "Zero-byte file", "Copied"])
    while queue:
        arc, label, parent = queue.pop(0)
        dest = dest_for(arc, parent)
        if os.path.exists(dest) and os.listdir(dest):
            print("  EXISTS (left alone):", os.path.relpath(dest, a.root))
            continue
        files = safe_extract(arc, dest, issues, label, dates)
        print(f"  {label}: {len(files)} file(s) -> {os.path.relpath(dest, a.root)}")
        for f in files:
            inner = os.path.relpath(f, dest).replace(os.sep, "/")
            rows.append([os.path.relpath(f, a.root).replace(os.sep, "/"), label, inner, os.path.getsize(f), sha256(f)])
            if os.path.splitext(f)[1].lower() in ARCHIVE_EXT:
                queue.append((f, label + " > " + inner, os.path.dirname(f)))
    for d in (os.listdir(proj) if os.path.isdir(proj) else []):
        full = os.path.join(proj, d)
        names = [f.lower() for f in walk_files(full)]
        if names and not any(n.endswith(".xaml") for n in names) and any(n.endswith(".dll") for n in names):
            issues.append([d, "", "Compiled package without XAML sources", "Workflow logic cannot be read from this package"])
    for r in rows:  # dates stored inside Office files survive copying, unlike file-system dates
        if os.path.splitext(r[0])[1].lower() in OFFICE_EXT:
            for field, value in office_properties(os.path.join(a.root, r[0])):
                dates.append([r[1] if r[2] == "(loose file)" else r[1] + " > " + r[2], "Office document property", field, value])
    write_csv(reg(a.root, "Dating_Evidence.csv"), ["File", "Evidence type", "Field", "Value"], dates)
    copies = []
    found = sorted((d for d, _, fs in os.walk(work) if "project.json" in fs), key=len)
    for d in [x for x in found if not any(x.startswith(t + os.sep) for t in found if t != x)]:
        dest = os.path.join(proj, os.path.basename(d))
        if not os.path.exists(dest):
            shutil.copytree(d, dest)
            print(f"  UiPath project found inside a ZIP: copied to {os.path.relpath(dest, a.root)}")
        copies.append([os.path.relpath(d, a.root).replace(os.sep, "/"), os.path.relpath(dest, a.root).replace(os.sep, "/")])
    write_csv(reg(a.root, "Project_Copies.csv"), ["Extracted from ZIP (left in place)", "Project copy to analyse"], copies)
    inv = reg(a.root, "Source_Inventory.csv")
    if os.path.exists(inv):
        with open(inv, encoding="utf-8-sig", newline="") as f:
            data = list(csv.reader(f))
        flagged = {i[0].split(" > ")[0] for i in issues}
        got = {x[1].split(" > ")[0] for x in rows if x[2] != "(loose file)"}
        for r in data[1:]:
            if r[3] in ARCHIVE_EXT:
                r[8] = ("Not extracted - see Extraction_Issues.csv" if r[2] not in got else
                        "Extracted - see Extraction_Issues.csv" if r[2] in flagged or os.path.splitext(r[1])[0] in flagged
                        else "Extracted")
        write_csv(inv, data[0], data[1:])
    write_csv(reg(a.root, "Extracted_Inventory.csv"),
              ["Working file", "Source archive / original", "Path inside archive", "Size (bytes)", "SHA-256"], rows)
    write_csv(reg(a.root, "Extraction_Issues.csv"), ["Archive", "Entry", "Issue", "Detail"], issues)


def decode_name(name):
    new = name
    for _ in range(3):  # handles double encoding such as %2520
        nxt = unquote(new)
        if nxt == new:
            break
        new = nxt
    reasons = []
    if new != name:
        reasons.append(", ".join(sorted(set(m.upper() for m in ENCODED.findall(name)))) + " decoded")
    if INVALID.search(new):
        new = INVALID.sub("_", new)
        reasons.append("character not allowed in Windows replaced by _")
    stripped = new.rstrip(" .")
    if stripped != new:
        new = stripped
        reasons.append("trailing period/space removed")
    if os.path.splitext(new)[0].upper() in RESERVED:
        new = "_" + new
        reasons.append("reserved Windows name prefixed")
    return new, "; ".join(reasons)


def cmd_normalize(a):
    areas = [os.path.join(a.root, "01_PACKAGE", "EXTRACTED_PROJECT"), os.path.join(a.root, "08_ANALYSIS", "_EXTRACTED")]
    texts = []
    for area in areas:
        for p in walk_files(area):
            if os.path.splitext(p)[1].lower() in TEXT_EXT and os.path.getsize(p) < 20_000_000:
                try:
                    texts.append((os.path.relpath(p, a.root).replace(os.sep, "/"),
                                  open(p, encoding="utf-8", errors="ignore").read()))
                except OSError:
                    pass
    rows = []
    for area in areas:
        for d, dirs, files in os.walk(area, topdown=False):  # deepest first
            for name in sorted(files) + sorted(dirs):
                new, reason = decode_name(name)
                old_path = os.path.join(d, name)
                long_path = len(os.path.abspath(os.path.join(d, new))) > 240
                if new == name:
                    if long_path:
                        rows.append([os.path.relpath(old_path, a.root), "", "Path longer than 240 characters", "WARNING", ""])
                    continue
                refs = "; ".join(t for t, body in texts if name in body)
                new_path = os.path.join(d, new)
                if refs:
                    status = "REFERENCED BY ENCODED NAME - not renamed"
                elif os.path.exists(new_path) or new.lower() in {x.lower() for x in os.listdir(d) if x != name}:
                    stem, ext = os.path.splitext(new)
                    k = 2
                    while os.path.exists(os.path.join(d, f"{stem}_Copy{k:02d}{ext}")):
                        k += 1
                    rows.append([os.path.relpath(new_path, a.root).replace(os.sep, "/"), new,
                                 "name collision: this file keeps its name and counts as Copy01", "KEPT", ""])
                    new = f"{stem}_Copy{k:02d}{ext}"
                    new_path = os.path.join(d, new)
                    reason += f"; name collision, controlled name _Copy{k:02d} applied"
                    if a.apply:
                        os.rename(old_path, new_path)
                    status = "RENAMED - COLLISION" if a.apply else "PLANNED - COLLISION"
                elif a.apply:
                    os.rename(old_path, new_path)
                    status = "RENAMED"
                else:
                    status = "PLANNED"
                rows.append([os.path.relpath(old_path, a.root).replace(os.sep, "/"), new, reason, status, refs])
    write_csv(reg(a.root, "Normalization_Register.csv"),
              ["Original", "Normalized", "Reason", "Status", "Encoded name referenced in"], rows)
    counts = {}
    for r in rows:
        counts[r[3]] = counts.get(r[3], 0) + 1
    print("  " + (", ".join(f"{k}: {v}" for k, v in counts.items()) or "No encoded or invalid names found."))
    if not a.apply and (counts.get("PLANNED") or counts.get("PLANNED - COLLISION")):
        print("  Report only. Re-run with --apply to rename.")


def cmd_dupes(a):
    areas = [os.path.join(a.root, "01_PACKAGE", "EXTRACTED_PROJECT"), os.path.join(a.root, "08_ANALYSIS", "_EXTRACTED")]
    skip, pc = (), reg(a.root, "Project_Copies.csv")
    if os.path.exists(pc):  # the ZIP-side original of a copied project is not a duplicate finding
        with open(pc, encoding="utf-8-sig", newline="") as f:
            skip = tuple(unquote(r[0]) + "/" for r in list(csv.reader(f))[1:] if r)
    by = {}
    for area in areas:
        for p in walk_files(area):
            rel = os.path.relpath(p, a.root).replace(os.sep, "/")
            if not unquote(rel).startswith(skip):
                by.setdefault(sha256(p), []).append(rel)
    rows, g = [], 0
    for h, paths in sorted(by.items(), key=lambda kv: kv[1][0]):
        if len(paths) > 1:
            g += 1
            for p in paths:
                rows.append([f"DUP-{g:03d}", p, os.path.getsize(os.path.join(a.root, p)), h, "Exact Duplicate"])
    write_csv(reg(a.root, "Duplicate_Register.csv"), ["Group", "Working file", "Size (bytes)", "SHA-256", "Classification"], rows)


def cmd_publish(a):
    src = os.path.join(a.root, "09_FINAL_DELIVERABLE")
    if not any(True for _ in walk_files(src)):
        sys.exit("09_FINAL_DELIVERABLE is empty; nothing to publish.")
    dst = os.path.join(a.target, "09_FINAL_DELIVERABLE")
    mark, me = os.path.join(dst, "_published_from.txt"), os.path.abspath(a.root)
    if os.path.exists(mark) and open(mark, encoding="utf-8").read().strip() == me:
        shutil.copytree(src, dst, dirs_exist_ok=True)  # same workspace publishing again: refresh its own copy
        print("Refreshed:", dst)
        return
    if os.path.exists(dst):  # never overwrite a deliverable that came from somewhere else
        dst += "_" + datetime.datetime.now().strftime("%Y%m%d_%H%M")
    shutil.copytree(src, dst)
    open(os.path.join(dst, "_published_from.txt"), "w", encoding="utf-8").write(me + "\n")
    print("Published:", dst)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in [("init", cmd_init), ("preserve", cmd_preserve), ("inventory", cmd_inventory),
                     ("extract", cmd_extract), ("normalize", cmd_normalize), ("dupes", cmd_dupes),
                     ("publish", cmd_publish)]:
        s = sub.add_parser(name)
        s.add_argument("root")
        s.set_defaults(fn=fn)
        if name == "init":
            s.add_argument("--received")
        if name == "preserve":
            s.add_argument("source")
        if name == "publish":
            s.add_argument("target")
        if name == "inventory":
            s.add_argument("--verify", action="store_true")
        if name == "normalize":
            s.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
```

### re_xaml.py

```python
#!/usr/bin/env python3
"""re_xaml.py - static analysis of an extracted UiPath project (Phases 10-17, 30-32). Standard library only.
Fixed tool of the uipath-reverse-engineering skill: run it as is, do not rewrite it per process.

  python re_xaml.py PROJECT_DIR OUT_DIR

PROJECT_DIR = an extracted package or project folder (project.json is searched for below it).
Writes CSV registers, project_summary.json and one readable outline per workflow (OUT_DIR/outlines) to
OUT_DIR. It reports facts only; purpose and business meaning are added by the analyst.
"""
import csv, json, os, re, sys
import xml.etree.ElementTree as ET

SELECTOR_HINT = re.compile(r"<(wnd|html|webctrl|uia|ctrl|sap|java|rdp|silverlight)\b", re.I)
CONFIG_KEY = re.compile(r'(?i)\b\w*config\w*\s*\(\s*"([^"]+)"\s*\)')
URL = re.compile(r'https?://[^\s"\'<>\]\)]+', re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PATH = re.compile(r'(?:[A-Za-z]:\\|\\\\)[^"\'<>|\r\n\]]{3,}')
SECRET_ATTR = re.compile(r"(?i)^(password|securepassword|secret|apikey|token)$")
ASSET_ATTRS = ("AssetName", "QueueName", "Target", "FolderPath")
FILE_ATTRS = ("WorkbookPath", "FilePath", "FileName", "Path", "Destination", "CommandText", "Folder", "FolderName")
NOISE = {"ClickType", "KeyModifiers", "MouseButton", "SendWindowMessages", "SimulateClick", "SimulateType",
         "InformativeScreenshot", "UnSafe", "CursorPosition", "WaitForReady", "Activate", "EmptyField", "ClickBeforeTyping",
         "DelayBefore", "DelayAfter", "DelayBetweenKeys", "AlterIfDisabled", "IdRef"}
BRANCHES = {"Then", "Else", "Try", "Catches", "Finally", "Body", "Default", "Entry", "Exit", "Trigger", "Action",
            "Transitions", "True", "False", "ActivityBody", "Handler"}
NOT_ACTIVITY = {"Activity", "Variable", "Property", "Members", "InArgument", "OutArgument", "InOutArgument",
                "DelegateInArgument", "DelegateOutArgument", "ActivityAction", "ActivityFunc", "Reference", "Literal",
                "VisualBasicValue", "VisualBasicReference", "VisualBasicSettings", "CSharpValue", "CSharpReference",
                "AssemblyReference", "Collection", "FilterOperationArgument", "FlowStep", "Null", "Selector",
                "TextExpression", "ViewStateData", "ViewStateManager", "WorkflowViewState", "PickTrigger", "Image",
                "InvokeWorkflowFileArgument", "ExcelApplicationCard", "HttpHeader", "KeyValuePair", "Target",
                "ImageTarget", "CursorPosition", "TargetAnchorable", "Catch"}
ACT_NS = ("xaml/activities", "uipath", "UiPath")
CODE_SECRET = re.compile(r'(?i)(password|passwd|pwd|secret|token|apikey|api_key)(\s*[:=]\s*)"[^"]*"')
STRING = re.compile(r'"(?:[^"]|"")*"')
IDENT = re.compile(r"(?<![\w.])(?<!New )(?<!As )(?<!Of )([A-Za-z_]\w*)", re.I)
NOT_VARS = set("""and or not xor andalso orelse mod is isnot like new of as in to if true false nothing me function sub
    from where select order by group into let each with typeof gettype trycast directcast ctype cstr cint clng cdbl cdec
    cdate cbool csng cchar cobj cbyte cshort iif isnothing isnumeric isdate len left right mid trim ucase lcase replace
    split join val str chr asc instr format now today datetime date timespan timeofday dayofweek string integer long
    double decimal single boolean object char byte short math convert system environment path file directory regex
    regexoptions datatable datarow datacolumn dataview list dictionary array enumerable keyvaluepair tuple stringcomparison
    int16 int32 int64 guid type exception businessruleexception vbcrlf vbcr vblf vbtab vbnewline stringsplitoptions
    cultureinfo encoding console uipath microsoft newtonsoft jobject jarray jtoken securestring networkcredential
    activator nullable datetimekind globalization linq collections generic text io net data ascending descending
    distinct aggregate skip take equals on join null var await typeof default this base""".split())


def local(tag):
    return tag.rsplit("}", 1)[-1]


def write_csv(out, name, header, rows):
    p = os.path.join(out, name)
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  wrote {p} ({len(rows)} rows)")


def props(el):
    """Readable properties of one activity: attributes plus simple child property elements. Secrets are redacted."""
    out, tag = [], local(el.tag)
    for k, v in el.attrib.items():
        ns, name = (k[1:].split("}")[0] if k.startswith("{") else ""), local(k)
        if name == "Annotation.AnnotationText":
            out.append(("Annotation", v))
        if "/presentation" in ns or "markup-compatibility" in ns or name in ("DisplayName", "Class", "Code"):
            continue
        if "winfx/2006/xaml" in ns:  # x:Key, x:Name, x:TypeArguments are plumbing; a plain Key (Send Hotkey) is not
            continue
        if not v.strip() or v.strip() in ("{x:Null}", "{x:Null }") or name in NOISE:
            continue
        out.append((name, "[REDACTED]" if SECRET_ATTR.match(name) and is_literal(v) else v))
    for ch in el:
        ct = local(ch.tag)
        if not ct.startswith(tag + ".") or any(is_activity(d) or local(d.tag) == "Target" for d in ch.iter()):
            continue
        prop, parts, used_up = ct.split(".", 1)[1], [], set()
        if prop == "Variables":
            continue
        for d in ch.iter():
            if id(d) in used_up:
                continue
            key = next((v for k, v in d.attrib.items() if local(k) == "Key"), None)
            text = (d.text or "").strip()
            if not text and (key or local(d.tag).endswith("Argument")):  # value in a child element (ExpressionText)
                inner = next((x for x in d.iter() if x.get("ExpressionText")), None)
                if inner is not None:
                    text = inner.get("ExpressionText").strip()
                    used_up.update(id(x) for x in d.iter())
            if key:
                arrow = "=>" if local(d.tag).startswith("Out") else "<=>" if local(d.tag).startswith("InOut") else "<="
                parts.append(f"{key} {arrow} {text}")
            elif text:
                parts.append(text)
        if parts:
            out.append((prop, "[REDACTED]" if SECRET_ATTR.match(prop) else "; ".join(parts)))
    return out


def is_activity(el):
    """True for an activity element, named or not (unnamed activities still carry conditions and assignments)."""
    tag = local(el.tag)
    ns = el.tag[1:].split("}")[0] if el.tag.startswith("{") else ""
    if "." in tag or tag in NOT_ACTIVITY or "/presentation" in ns or not any(x in ns for x in ACT_NS):
        return False
    return True


XNAME = "{http://schemas.microsoft.com/winfx/2006/xaml}Name"
XKEY = "{http://schemas.microsoft.com/winfx/2006/xaml}Key"
NODE_TAGS = ("FlowStep", "FlowDecision", "FlowSwitch", "State")


def flow_graphs(r, wid, rel, disabled, rows):
    """True step order of every Flowchart and State Machine, from its links, and the nodes no link leads to."""
    parent = {c: p for p in r.iter() for c in p}
    named = {e.get(XNAME): e for e in r.iter() if e.get(XNAME)}
    out = {}

    def box(el):  # nearest enclosing Flowchart / StateMachine
        el = parent.get(el)
        while el is not None and local(el.tag) not in ("Flowchart", "StateMachine"):
            el = parent.get(el)
        return el

    def target(holder):  # the node a link element points at: an inline node or an x:Reference
        for ch in holder:
            t = local(ch.tag)
            if t in NODE_TAGS:
                return ch
            if t == "Reference":
                return named.get((ch.text or "").strip())
        return None

    def ref(value):  # "{x:Reference __ReferenceID1}"
        m = re.search(r"Reference\s+([^}\s]+)", value or "")
        return named.get(m.group(1)) if m else None

    def label(n):
        t = local(n.tag)
        name = next((v for k, v in n.attrib.items() if local(k) == "DisplayName"), "")
        if t == "FlowStep":
            act = next((c for c in n if is_activity(c)), None)
            if act is not None:
                return next((v for k, v in act.attrib.items() if local(k) == "DisplayName"), "") or local(act.tag)
        if t == "FlowDecision":
            return (name or "Decision") + (f" [{n.get('Condition')}]" if n.get("Condition") else "")
        return name or t

    def links(n):
        t, res = local(n.tag), []
        for ch in n:
            ct = local(ch.tag)
            if ct in (t + ".Next", t + ".True", t + ".False", t + ".Default"):
                res.append((ct.split(".")[1], target(ch)))
            elif t == "FlowSwitch" and ch.get(XKEY) is not None:
                res.append(("case " + ch.get(XKEY), ch if ct in NODE_TAGS else named.get((ch.text or "").strip())))
            elif ct == "State.Transitions":
                for tr in ch:
                    if local(tr.tag) != "Transition":
                        continue
                    name = next((v for k, v in tr.attrib.items() if local(k) == "DisplayName"), "transition")
                    cond = next(((c.text or "").strip() for c in tr if local(c.tag) == "Transition.Condition"), "")
                    to = ref(tr.get("To"))
                    if to is None:
                        to = next((target(c) for c in tr if local(c.tag) == "Transition.To"), None)
                    res.append((name + (f" [{cond}]" if cond else ""), to))
        return res

    for c in r.iter():
        kind = local(c.tag)
        if kind not in ("Flowchart", "StateMachine"):
            continue
        nodes = [e for e in c.iter() if local(e.tag) in NODE_TAGS and box(e) is c]
        if kind == "Flowchart":
            start = next((target(ch) for ch in c if local(ch.tag) == "Flowchart.StartNode"), None)
        else:
            start = ref(c.get("InitialState"))
            if start is None:
                start = next((target(ch) for ch in c if local(ch.tag) == "StateMachine.InitialState"), None)
        order, todo = [], [start]
        while todo:
            n = todo.pop(0)
            if n is None or any(n is x for x in order) or not any(n is x for x in nodes):
                continue
            order.append(n)
            todo.extend(t for _, t in links(n))
        num = {id(n): i for i, n in enumerate(order, 1)}
        cname = next((v for k, v in c.attrib.items() if local(k) == "DisplayName"), kind)
        text = ["FLOW ORDER (follow these links; the tree below is in file order, not run order):"]
        for n in order + [x for x in nodes if id(x) not in num]:
            goes = "; ".join(f"{how} -> {num.get(id(t), '?')}. {label(t)}" if t is not None else f"{how} -> (end)"
                             for how, t in links(n)) or "(end)"
            rows.append([wid, rel, f"{kind}: {cname}", num.get(id(n), ""), local(n.tag), label(n)[:300], goes[:1500],
                         "Yes" if id(n) in num else "No - no link leads here", "Yes" if disabled(n) else "No"])
            text.append((f"{num[id(n)]:>3}. " if id(n) in num else "  NOT LINKED (no link leads here): ")
                        + f"{label(n)[:200]}  =>  {goes[:1200]}")
        if start is None:
            text.append("  Start node not identified.")
        out[id(c)] = text
    return out


def find_project(base):
    hits = [os.path.join(d, "project.json") for d, _, fs in os.walk(base) if "project.json" in fs]
    return min(hits, key=len) if hits else None


def is_literal(v):
    v = (v or "").strip()
    return bool(v) and not (v.startswith("[") and v.endswith("]"))


def analyze(project_dir, out):
    os.makedirs(out, exist_ok=True)
    pj_path = find_project(project_dir)
    pj, root = {}, project_dir
    if pj_path:
        root = os.path.dirname(pj_path)
        try:
            pj = json.load(open(pj_path, encoding="utf-8-sig"))
        except Exception as e:
            print("  project.json could not be parsed:", e)
    main = (pj.get("main") or "").replace("\\", "/")
    entries = [main] + [(e.get("filePath") or "").replace("\\", "/") for e in pj.get("entryPoints", []) or []]
    entries = [e for e in dict.fromkeys(entries) if e]

    xamls = sorted(os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/")
                   for d, _, fs in os.walk(root) for f in fs if f.lower().endswith(".xaml"))
    lower = {x.lower(): x for x in xamls}
    wf_rows, call_rows, arg_rows, act_rows, sel_rows = [], [], [], [], []
    cfg_rows, asset_rows, hard_rows, parse_errors = [], [], [], []
    edges = {}
    code_rows, n_image, sm_files, flow_rows = [], 0, [], []
    os.makedirs(os.path.join(out, "outlines", "disabled"), exist_ok=True)
    flt_rows, file_rows, undecl_rows, warnings = [], [], [], []

    for i, rel in enumerate(xamls, 1):
        wid = f"WF-{i:03d}"
        try:
            tree = ET.parse(os.path.join(root, rel))
        except Exception as e:
            parse_errors.append([wid, rel, str(e)])
            wf_rows.append([wid, rel, "PARSE ERROR", 0, 0, 0, ""])
            continue
        r = tree.getroot()
        parent = {c: p for p in r.iter() for c in p}
        declared, used = set(), {}

        def owner(el):
            while el is not None:
                n = next((v for k, v in el.attrib.items() if local(k) == "DisplayName"), None)
                if n:
                    return n
                el = parent.get(el)
            return ""

        def disabled(el):
            while el is not None:
                if local(el.tag) == "CommentOut":
                    return True
                el = parent.get(el)
            return False

        root_kind = next((local(e.tag) for e in r.iter() if local(e.tag) in ("StateMachine", "Flowchart", "Sequence")), "Other")
        if any(local(e.tag) == "StateMachine" for e in r.iter()):
            sm_files.append(rel)
        graph_lines = flow_graphs(r, wid, rel, disabled, flow_rows)
        n_act = n_dis = n_args = 0
        for el in r.iter():
            tag = local(el.tag)
            if tag == "Property" and parent.get(el) is not None and local(parent[el].tag) == "Members":
                t = el.get("Type", "")
                direction = "In/Out" if t.startswith("InOutArgument") else "Out" if t.startswith("OutArgument") \
                    else "In" if t.startswith("InArgument") else "Property"
                arg_rows.append([wid, rel, el.get("Name", ""), direction, t])
                declared.add(el.get("Name", "").lower())
                n_args += 1
                continue
            if tag in ("Variable", "DelegateInArgument", "DelegateOutArgument") and el.get("Name"):
                declared.add(el.get("Name").lower())
            name = next((v for k, v in el.attrib.items() if local(k) == "DisplayName"), None)
            dis = disabled(el)
            if tag == "FilterOperationArgument":
                flt_rows.append([wid, rel, owner(el), el.get("BooleanOperator", ""), el.get("Column", ""),
                                 el.get("Operator", ""), el.get("Operand", ""), "Yes" if dis else "No"])
            if is_activity(el):
                n_act += 1
                n_dis += dis
                pr = props(el)
                act_rows.append([wid, rel, tag, name or "", "Yes" if dis else "No",
                                 "; ".join(f"{k}={v[:160]}" for k, v in pr)[:900]])
                if "Image" in tag or tag.startswith("CV") or "OCR" in tag:
                    n_image += not dis
                if tag == "InvokeCode":
                    code = el.get("Code") or ""
                    code_rows.append([wid, rel, name or "", el.get("Language", ""), len(code.splitlines()),
                                      dict(pr).get("Arguments", ""), "Yes" if dis else "No"])
            if tag == "InvokeWorkflowFile":
                raw = el.get("WorkflowFileName") or ""
                lit = is_literal(raw)
                target = raw.replace("\\", "/") if lit else raw
                resolved = lower.get(target.lower(), "") if lit else ""
                call_rows.append([wid, rel, target, "Literal" if lit else "Dynamic expression",
                                  "Yes" if resolved else ("No" if lit else "Unknown"), "Yes" if dis else "No", name or "",
                                  dict(props(el)).get("Arguments", "")])
                if resolved and not dis:
                    edges.setdefault(rel, set()).add(resolved)
            values = [(local(k), v) for k, v in el.attrib.items()] + ([("(text)", el.text)] if el.text and el.text.strip() else [])
            for k, v in values:
                if SECRET_ATTR.match(k) and is_literal(v) and not v.strip().startswith("{"):
                    hard_rows.append([wid, rel, "Possible hard-coded secret", f"attribute {k} on '{name or tag}'",
                                      "[REDACTED]", "Yes" if dis else "No"])
                    continue
                if k == "Selector" or SELECTOR_HINT.search(v):
                    sel_rows.append([wid, rel, tag, name or "", v[:500], "Yes" if ("*" in v or "?" in v) else "No",
                                     "Yes" if ("{{" in v or "+" in v and '"' in v) else "No", "Yes" if "idx=" in v else "No",
                                     "Yes" if dis else "No"])
                for key in CONFIG_KEY.findall(v):
                    cfg_rows.append([key, wid, rel, owner(el) or tag, "Yes" if dis else "No"])
                if k in FILE_ATTRS and v.strip():
                    file_rows.append([wid, rel, owner(el) or tag, k, v[:300], "Literal" if is_literal(v) else "Expression",
                                      "Yes" if dis else "No"])
                if v.strip().startswith("[") and v.strip().endswith("]") and not dis:
                    for ident in IDENT.findall(STRING.sub('""', v.strip()[1:-1])):
                        if ident.lower() not in NOT_VARS:
                            used.setdefault(ident, owner(el) or tag)
                if k in ASSET_ATTRS and v.strip():
                    asset_rows.append([wid, rel, tag, k, v, "Yes" if dis else "No"])
                for kind, rx in (("URL", URL), ("Email address", EMAIL), ("File/network path", PATH)):
                    for m in rx.findall(v):
                        if kind == "URL" and ("schemas." in m or "xmlns" in k):
                            continue
                        hard_rows.append([wid, rel, kind, f"{k} on '{name or tag}'", m[:200], "Yes" if dis else "No"])
        lines, off_lines = [f"{wid}  {rel}", ""], [f"{wid}  {rel}  - DISABLED BLOCKS (not current behaviour)", ""]
        sink = [lines]

        def walk(el, depth):
            tag = local(el.tag)
            name = next((v for k, v in el.attrib.items() if local(k) == "DisplayName"), None)
            pad, off = "  " * depth, "[DISABLED] " if disabled(el) else ""
            put = sink[-1].append
            if tag == "CommentOut" and len(sink) == 1:  # keep disabled detail out of the main outline
                inner = sum(1 for d in el.iter() if is_activity(d)) - 1
                block = sum(1 for x in off_lines if x.startswith("=== ")) + 1
                put(f"{pad}[DISABLED] CommentOut: {name or ''} - {inner} activities inside, not current behaviour "
                    f"(disabled block {block} in outlines/disabled)")
                off_lines.append(f"=== disabled block {block}: {name or ''} (inside: {owner(parent.get(el)) or 'workflow root'})")
                sink.append(off_lines)
                for ch in el:
                    walk(ch, 1)
                sink.pop()
                off_lines.append("")
                return
            if tag == "Variable" and el.get("Name"):
                t = next((v for k, v in el.attrib.items() if local(k) == "TypeArguments"), "")
                put(f"{pad}{off}var {el.get('Name')} : {t}" + (f" = {el.get('Default')}" if el.get("Default") else ""))
                return
            if tag == "Property" or tag == "Members":
                return
            shown = is_activity(el) or tag in ("Target", "Catch")
            if shown:
                kind = next((v for k, v in el.attrib.items() if local(k) == "TypeArguments"), "") if tag == "Catch" else ""
                put(f"{pad}{off}{tag}{' ' + kind if kind else ''}: {name or ''}".rstrip())
                for k, v in props(el):
                    put(f"{pad}    . {k} = {v[:1500]}")
                if tag == "InvokeCode" and el.get("Code"):
                    for cl in CODE_SECRET.sub(r'\1\2"[REDACTED]"', el.get("Code"))[:8000].splitlines():
                        put(f"{pad}    | {cl}")
                for g in graph_lines.get(id(el), ()):
                    put(f"{pad}    {g}")
                depth += 1
            elif "." in tag and tag.split(".")[-1] in BRANCHES and any(is_activity(d) for d in el.iter()):
                put(f"{pad}{off}<{tag.split('.')[-1]}>")
                depth += 1
            for ch in el:
                walk(ch, depth)

        walk(r, 0)
        safe = re.sub(r"[^A-Za-z0-9._-]", "_", rel.replace("/", "__"))
        open(os.path.join(out, "outlines", f"{wid}_{safe}.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
        if len(off_lines) > 2:
            open(os.path.join(out, "outlines", "disabled", f"{wid}_{safe}.txt"), "w", encoding="utf-8").write(
                "\n".join(off_lines) + "\n")
        wf_rows.append([wid, rel, root_kind, n_args, n_act, n_dis, ""])
        for ident, where in sorted(used.items()):
            if ident.lower() not in declared:
                undecl_rows.append([wid, rel, ident, where])

    reach, todo = set(), [lower[e.lower()] for e in entries if e.lower() in lower]
    while todo:
        x = todo.pop()
        if x not in reach:
            reach.add(x)
            todo.extend(edges.get(x, ()))
    dynamic = any(c[3] != "Literal" and c[5] == "No" for c in call_rows)
    for w in wf_rows:
        w[6] = ("Entry point" if w[1] in [lower.get(e.lower()) for e in entries] else
                "Reachable" if w[1] in reach else
                "Not reached from entry point" + (" (dynamic invokes exist - check manually)" if dynamic else "")) \
            if entries else "Entry point unknown"
        if str(w[6]) == "Not reached from entry point":  # certain only when no invoke uses a computed file name
            name = f"{w[0]}_" + re.sub(r"[^A-Za-z0-9._-]", "_", w[1].replace("/", "__")) + ".txt"
            os.makedirs(os.path.join(out, "outlines", "unreached"), exist_ok=True)
            for sub in ("", "disabled"):
                src = os.path.join(out, "outlines", sub, name)
                if os.path.exists(src):
                    os.replace(src, os.path.join(out, "outlines", "unreached", ("disabled_" if sub else "") + name))

    others = [f.lower() for d, _, fs in os.walk(project_dir) for f in fs]
    if not xamls:
        warnings.append("No XAML files found." + (" The package contains .dll files: it was published without sources, "
                        "so the workflow logic cannot be read." if any(f.endswith(".dll") for f in others) else ""))
    if not pj_path:
        warnings.append("No project.json found: entry point and dependencies are unknown.")
    for e in entries:
        if e.lower() not in lower:
            warnings.append(f"Entry workflow '{e}' named in project.json is not among the supplied files.")
    if parse_errors:
        warnings.append(f"{len(parse_errors)} XAML file(s) could not be parsed; see Parse_Errors.csv.")
    if (pj.get("expressionLanguage") or "").lower() == "csharp":
        warnings.append("C# project: config-key usage and undeclared-variable candidates cover VB-style expressions only.")
    for msg in warnings:
        print("  WARNING:", msg)
    deps = pj.get("dependencies") or {}
    summary = {
        "project_json": os.path.relpath(pj_path, project_dir) if pj_path else None,
        "warnings": warnings,
        "name": pj.get("name"), "description": pj.get("description"),
        "main": pj.get("main"), "entryPoints": entries,
        "projectVersion": pj.get("projectVersion"), "studioVersion": pj.get("studioVersion"),
        "schemaVersion": pj.get("schemaVersion"), "targetFramework": pj.get("targetFramework"),
        "expressionLanguage": pj.get("expressionLanguage"),
        "outputType": (pj.get("designOptions") or {}).get("outputType"),
        "projectProfile": (pj.get("designOptions") or {}).get("projectProfile"),
        "runtimeOptions": pj.get("runtimeOptions"),
        "architecture_signals": {
            "workflows_containing_a_state_machine": sm_files,
            "reframework_files_present": sorted(x for x in xamls if os.path.basename(x) in (
                "InitAllSettings.xaml", "GetTransactionData.xaml", "Process.xaml", "SetTransactionStatus.xaml",
                "InitAllApplications.xaml", "CloseAllApplications.xaml", "KillAllProcesses.xaml",
                "RetryCurrentTransaction.xaml", "TakeScreenshot.xaml")),
            "queue_activities": sorted({a[2] for a in asset_rows if a[3] == "QueueName"}),
        },
        "counts": {"workflows": len(xamls), "invocations": len(call_rows), "selectors": len(sel_rows),
                   "disabled_activities": sum(w[5] for w in wf_rows), "parse_errors": len(parse_errors),
                   "invoke_code_blocks": len(code_rows), "active_image_or_ocr_activities": n_image,
                   "flow_nodes_no_link_leads_to": sum(1 for f in flow_rows if str(f[7]).startswith("No")),
                   "unreached_workflows": sum(1 for w in wf_rows if str(w[6]).startswith("Not reached"))},
        "non_xaml_files": sorted(os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/")
                                 for d, _, fs in os.walk(root) for f in fs if not f.lower().endswith(".xaml"))[:500],
    }
    json.dump(summary, open(os.path.join(out, "project_summary.json"), "w", encoding="utf-8"), indent=2)
    print("  wrote", os.path.join(out, "project_summary.json"))
    write_csv(out, "Workflow_Inventory.csv", ["Workflow ID", "File", "Root type", "Arguments", "Activities",
                                              "Disabled activities", "Reachability"], wf_rows)
    write_csv(out, "Workflow_Call_Map.csv", ["Parent ID", "Parent", "Child", "Reference type", "Child file exists",
                                             "Inside disabled block", "Invoke display name", "Arguments"], call_rows)
    write_csv(out, "Workflow_Arguments.csv", ["Workflow ID", "File", "Name", "Direction", "Type"], arg_rows)
    write_csv(out, "Activities.csv", ["Workflow ID", "File", "Activity type", "Display name", "Disabled", "Key properties"], act_rows)
    write_csv(out, "Selectors.csv", ["Workflow ID", "File", "Activity type", "Display name", "Selector", "Wildcard",
                                     "Dynamic", "Uses idx", "Disabled"], sel_rows)
    write_csv(out, "Config_Key_Usage.csv", ["Config key", "Workflow ID", "File", "Used in", "Disabled"], cfg_rows)
    write_csv(out, "Orchestrator_References.csv", ["Workflow ID", "File", "Activity type", "Property", "Value", "Disabled"], asset_rows)
    write_csv(out, "Hardcoded_Values.csv", ["Workflow ID", "File", "Kind", "Location", "Value", "Disabled"], hard_rows)
    write_csv(out, "Dependencies.csv", ["Package", "Version constraint"], sorted(deps.items()))
    write_csv(out, "Parse_Errors.csv", ["Workflow ID", "File", "Error"], parse_errors)
    write_csv(out, "Filter_Conditions.csv", ["Workflow ID", "File", "Filter activity", "And/Or", "Column", "Operator",
                                             "Operand", "Disabled"], flt_rows)
    write_csv(out, "File_References.csv", ["Workflow ID", "File", "Activity", "Property", "Value", "Kind", "Disabled"], file_rows)
    write_csv(out, "Flow_Nodes.csv", ["Workflow ID", "File", "Flowchart / State Machine", "Order", "Node type", "Node",
                                      "Goes to", "Reachable from start", "Disabled"], flow_rows)
    write_csv(out, "Invoke_Code.csv", ["Workflow ID", "File", "Display name", "Language", "Lines of code", "Arguments",
                                       "Disabled"], code_rows)
    print(f"  wrote {len(xamls)} workflow outline(s) to {os.path.join(out, 'outlines')}")
    write_csv(out, "Undeclared_Variable_Candidates.csv", ["Workflow ID", "File", "Name", "First used in"], undecl_rows)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    analyze(sys.argv[1], sys.argv[2])
```

### re_deliver.py

```python
#!/usr/bin/env python3
"""re_deliver.py - fixed-format deliverables (Phases 40 and 44). Needs python-docx and openpyxl.
Fixed tool of the uipath-reverse-engineering skill: run it as is, do not rewrite it per process.
The layout, styles, section titles, sheet names and columns below ARE the standard template.

  python re_deliver.py seed      ROOT        -> ROOT/08_ANALYSIS/_DELIVERABLE_SOURCE/content.json + registers.json,
                                                pre-filled from the intake and analysis registers
  python re_deliver.py skeleton  OUT_DIR     -> empty content.json + registers.json
  python re_deliver.py docx      content.json OUT.docx   (registers.json is read from the same folder)
  python re_deliver.py registers registers.json OUT_DIR [--single]
"""
import csv, json, os, re, sys

SECTIONS = ["Document Control", "Purpose", "Executive Summary", "Analysis Scope", "Evidence and Source Artifacts",
            "Artifact Intake and Normalization", "Artifact Version Analysis", "Primary Artifact Set", "Process Overview",
            "Trigger and Schedule", "Applications and Systems", "Prerequisites", "Configuration", "Input Files/Data",
            "Reference and Mapping Files", "Detailed Process Steps", "Business Rules", "Data Transformations",
            "Output Files/Data", "Exception Handling", "Retry and Recovery", "Notifications", "Logging and Audit",
            "UiPath Workflow Architecture", "Dependencies", "Credential and Asset Usage", "Legacy PDD/SDD Comparison",
            "Historical Version Differences", "Assumptions and Inferences", "Unknowns", "Risks", "Confidence Assessment",
            "Conclusion"]
APPENDICES = {"A": "Artifact Inventory", "B": "Workflow Inventory", "C": "Workflow Call Map", "D": "Configuration Register",
              "E": "Business Rule Register", "F": "Data Mapping", "G": "Filename Normalization Register",
              "H": "Version Register", "I": "Dependency Register", "J": "Open Questions"}
META = ["process_name", "process_id", "document_version", "document_date", "prepared_by", "date_artifacts_received",
        "primary_artifact_set", "status"]
CONFIDENCE = [("Confirmed", "Directly proven from code/artifacts."),
              ("Strongly inferred", "Several artifacts support the conclusion but intent is not explicitly stated."),
              ("Possible", "Some evidence exists but is not sufficient for a strong conclusion."),
              ("Unverified", "Cannot be established from available artifacts.")]
# file name -> (sheet name, columns)
REGISTERS = {
    "Artifact_Inventory.xlsx": ("Artifact Inventory", ["Artifact ID", "Original file", "Normalized file", "Standardized file",
        "Category", "Environment", "Period", "Version", "Artifact set", "Source package", "SHA-256", "Used by workflow",
        "Relevance", "Confidence"]),
    "Business_Rule_Register.xlsx": ("Business Rules", ["Rule ID", "Rule", "Workflow", "Technical location", "Configuration",
        "Evidence", "Confidence"]),
    "Data_Mapping.xlsx": ("Data Mapping", ["Map ID", "Source file / system", "Source field", "Transformation",
        "Target file / system", "Target field", "Rule ref", "Evidence", "Confidence"]),
    "Config_Register.xlsx": ("Config Register", ["Config file", "Sheet", "Key", "Value (secrets redacted)", "Class",
        "Used by workflow", "Usage note", "Confidence"]),
    "Version_Register.xlsx": ("Version Register", ["Artifact ID", "File", "Compared with", "Classification", "Difference",
        "Chronology evidence", "Confidence"]),
    "Dependency_Register.xlsx": ("Dependency Register", ["Package", "Version", "Type", "Supplied / available", "Used by",
        "Risk note"]),
    "Risk_Register.xlsx": ("Risk Register", ["Risk ID", "Category", "Description", "Evidence", "Impact", "Suggested action"]),
    "Open_Questions.xlsx": ("Open Questions", ["Unknown ID", "Unknown", "Area", "What was checked",
        "Evidence that would resolve it", "Impact if unresolved"]),
}
SHEETS = {v[0]: v[1] for v in REGISTERS.values()}
NAVY, GREY = "1F3864", "595959"
PORTRAIT_W, LANDSCAPE_W, MAX_IMG_H = 16.6, 25.3, 19.0  # usable widths / image height in cm
BLOCK_TYPES = [{"h": "Sub-heading"}, {"p": "Paragraph", "confidence": "Strongly inferred"},
               {"bullets": ["item", {"text": "item with a rating", "confidence": "Possible"}]},
               {"steps": ["numbered step", {"text": "step with a rating", "confidence": "Strongly inferred"}]},
               {"table": {"headers": ["A", "B"], "rows": [["1", "2"]]}},
               {"register": "Business Rules", "columns": ["Rule ID", "Rule", "Confidence"], "max_rows": 60},
               {"csv": "../WORKFLOW_INVENTORY/Workflow_Inventory.csv", "columns": ["Workflow ID", "File"], "max_rows": 60},
               {"image": "path/to/diagram.png", "caption": "Figure caption"}, {"code": "expression"}]


def read_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def empty_content():
    return {"meta": {k: "" for k in META},
            "sections": {str(i): [{"p": "TODO"}] for i in range(2, len(SECTIONS) + 1)},
            "appendices": {"A": [{"register": "Artifact Inventory", "columns": ["Artifact ID", "Normalized file", "Category",
                                  "Environment", "Period", "Version", "Artifact set", "Used by workflow", "Confidence"]}],
                           "B": [{"p": "TODO"}], "C": [{"p": "TODO"}],
                           "D": [{"register": "Config Register"}], "E": [{"register": "Business Rules"}],
                           "F": [{"register": "Data Mapping"}], "G": [{"p": "TODO"}],
                           "H": [{"register": "Version Register"}], "I": [{"register": "Dependency Register"}],
                           "J": [{"register": "Open Questions"}]},
            "_block_types": BLOCK_TYPES}


def skeleton(out):
    os.makedirs(out, exist_ok=True)
    json.dump(empty_content(), open(os.path.join(out, "content.json"), "w", encoding="utf-8"), indent=2)
    json.dump({s: [dict.fromkeys(c, "")] for s, c in SHEETS.items()},
              open(os.path.join(out, "registers.json"), "w", encoding="utf-8"), indent=2)
    print("Skeleton written to", out)


def seed(root):
    """Pre-fill registers.json and the appendix wiring of content.json from the intake and analysis registers."""
    from urllib.parse import unquote
    out = os.path.join(root, "08_ANALYSIS", "_DELIVERABLE_SOURCE")
    if os.path.exists(os.path.join(out, "registers.json")) or os.path.exists(os.path.join(out, "content.json")):
        sys.exit(f"{out} already holds content.json / registers.json. Not overwritten.")
    os.makedirs(out, exist_ok=True)
    ev = os.path.join(root, "08_ANALYSIS", "EVIDENCE_REGISTER")
    wf = os.path.join(root, "08_ANALYSIS", "WORKFLOW_INVENTORY")
    skip = ("/.screenshots/", "/_rels/", "/package/services/", "[Content_Types].xml", ".psmdcp", ".rels")
    arts, seen = [], set()
    for r in read_csv(os.path.join(ev, "Source_Inventory.csv")):
        arts.append((r["Relative path"], r["Original filename"], "(received file)", r["SHA-256"]))
        seen.add(r["SHA-256"] + "|" + r["Original filename"])
    for r in read_csv(os.path.join(ev, "Extracted_Inventory.csv")):
        inner, src = r["Path inside archive"], r["Source archive / original"]
        if inner == "(loose file)" or inner.lower().endswith(".xaml") or any(s in "/" + inner for s in skip):
            continue  # loose files are already listed; XAML is covered by the Workflow Inventory
        arts.append((inner, os.path.basename(inner), src, r["SHA-256"]))
    rows = [{"Artifact ID": f"ART-{i:03d}", "Original file": p, "Normalized file": unquote(p), "Source package": s, "SHA-256": h}
            for i, (p, n, s, h) in enumerate(arts, 1)]
    reg = {s: [] for s in SHEETS}
    reg["Artifact Inventory"] = rows
    reg["Dependency Register"] = [{"Package": r["Package"], "Version": r["Version constraint"]}
                                  for r in read_csv(os.path.join(wf, "Dependencies.csv"))]
    json.dump(reg, open(os.path.join(out, "registers.json"), "w", encoding="utf-8"), indent=2)
    c = empty_content()
    rel = lambda p: os.path.relpath(p, out).replace(os.sep, "/")
    c["appendices"]["B"] = [{"csv": rel(os.path.join(wf, "Workflow_Inventory.csv"))}]
    c["appendices"]["C"] = [{"csv": rel(os.path.join(wf, "Workflow_Call_Map.csv")),
                             "columns": ["Parent", "Child", "Reference type", "Inside disabled block", "Arguments"]}]
    c["appendices"]["G"] = [{"csv": rel(os.path.join(ev, "Normalization_Register.csv")),
                             "columns": ["Original", "Normalized", "Reason", "Status"]}]
    json.dump(c, open(os.path.join(out, "content.json"), "w", encoding="utf-8"), indent=2)
    print(f"Seeded {out}: {len(rows)} artifact rows, {len(reg['Dependency Register'])} dependency rows.\n"
          "Fill the remaining columns and registers, replace every TODO in content.json, then build.")


def breakable(text):
    """Let Word wrap long names at _ . \\ / @ instead of mid-word, and keep IDs such as BR-007 on one line."""
    def fix(tok):
        if re.fullmatch(r"[A-Z]{2,5}-\d{2,4}[,;.)]?", tok):
            return tok.replace("-", "\u2011")
        return re.sub(r"([_.\\/@])", "\\1\u200b", tok) if len(tok) > 18 else tok
    return " ".join(fix(t) for t in str(text).split(" "))


def col_widths(headers, rows, total, char_w):
    """Column widths in cm: proportional to content, never narrower than the longest word, summing to total."""
    n, scores, mins = len(headers), [], []
    for i in range(n):
        cells = [str(r[i]) for r in rows if i < len(r) and r[i] is not None]
        lens = sorted(len(c) for c in cells) or [0]
        typical = lens[int(0.8 * (len(lens) - 1))]
        words = [len(w) for c in cells + [str(headers[i])] for w in re.split(r"[\s/\\-]+", c)] or [1]  # Word breaks here only
        scores.append(max(len(str(headers[i])) + 2, min(typical, 70), 4) ** 0.75)
        mins.append(min(max(words), 26) * char_w + 0.5)
    if sum(mins) > total:
        mins = [m * total / sum(mins) for m in mins]
    w = [total * s / sum(scores) for s in scores]
    for _ in range(6):
        need = sum(max(0.0, m - x) for m, x in zip(mins, w))
        slack = sum(max(0.0, x - m) for m, x in zip(mins, w))
        if need < 0.01 or slack <= 0:
            break
        take = min(need, slack)
        w = [m if x <= m else x - (x - m) / slack * take for m, x in zip(mins, w)]
    return [x * total / sum(w) for x in w]


def build_docx(content_path, out_path):
    from docx import Document
    from docx.enum.section import WD_ORIENT, WD_SECTION
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    c = json.load(open(content_path, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(content_path))
    reg_path = os.path.join(base, "registers.json")
    registers = json.load(open(reg_path, encoding="utf-8")) if os.path.exists(reg_path) else {}
    meta, secs, apps = c.get("meta", {}), c.get("sections", {}), c.get("appendices", {})
    missing = [k for k in META if not str(meta.get(k, "")).strip()]
    missing += [f"section {i} {SECTIONS[i-1]}" for i in range(2, len(SECTIONS) + 1) if not secs.get(str(i))]
    missing += [f"appendix {k} {v}" for k, v in APPENDICES.items() if not apps.get(k)]
    todo = [f"section {k}" for k, v in secs.items() if any(b.get("p") == "TODO" for b in v)]
    todo += [f"appendix {k}" for k, v in apps.items() if any(b.get("p") == "TODO" for b in v)]
    if missing or todo:
        sys.exit("Document not built. Every section must be present (write 'Not applicable - <reason>' where there is "
                 "nothing to report).\nMissing: " + "; ".join(missing) + "\nStill TODO: " + "; ".join(todo))

    d = Document()
    sec0 = d.sections[0]
    sec0.page_width, sec0.page_height = Cm(21), Cm(29.7)
    sec0.left_margin = sec0.right_margin = sec0.top_margin = sec0.bottom_margin = Cm(2.2)
    st = d.styles
    st["Normal"].font.name, st["Normal"].font.size = "Calibri", Pt(10.5)
    st["Normal"].paragraph_format.space_after = Pt(6)
    for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11)):
        f = st[name].font
        f.name, f.size, f.bold, f.color.rgb = "Calibri", Pt(size), True, RGBColor.from_string(NAVY)
        rf = st[name].element.rPr.rFonts
        for k in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
            rf.attrib.pop(qn("w:" + k), None)
        rf.set(qn("w:ascii"), "Calibri"), rf.set(qn("w:hAnsi"), "Calibri")
        st[name].paragraph_format.space_before, st[name].paragraph_format.space_after = Pt(14 if size > 11 else 8), Pt(6)
        st[name].paragraph_format.keep_with_next = True
    state = {"width": PORTRAIT_W}

    def field(par, instr):
        for t, text in (("begin", None), (None, instr), ("separate", None), (None, "Update field"), ("end", None)):
            r = par.add_run()
            if t:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), t)
            elif text == instr:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = instr
            else:
                r.text = text
                continue
            r._r.append(el)

    def shade(cell, color):
        sh = OxmlElement("w:shd")
        sh.set(qn("w:val"), "clear"), sh.set(qn("w:color"), "auto"), sh.set(qn("w:fill"), color)
        cell._tc.get_or_add_tcPr().append(sh)

    def table(headers, rows, widths=None):
        """Every table spans the full text width, with fixed column widths sized to the content."""
        n, total = len(headers), state["width"]
        size = 9.5 if n <= 5 else 9 if n <= 7 else 8
        if total > PORTRAIT_W and n <= 9:
            size = max(size, 9)
        if widths:
            widths = [x * total / sum(widths) for x in widths]
        else:
            widths = col_widths(headers, rows, total, 0.19 if size >= 9.5 else 0.18 if size >= 9 else 0.16)
        t = d.add_table(rows=1, cols=n)
        t.style, t.alignment, t.autofit = "Table Grid", WD_TABLE_ALIGNMENT.LEFT, False
        pr = t._tbl.tblPr
        for tag in ("w:tblW", "w:tblCellMar"):
            for old in pr.findall(qn(tag)):
                pr.remove(old)
        tw = OxmlElement("w:tblW")
        tw.set(qn("w:w"), str(int(total * 567))), tw.set(qn("w:type"), "dxa")
        pr.append(tw)
        mar = OxmlElement("w:tblCellMar")
        for side, v in (("top", 45), ("left", 85), ("bottom", 45), ("right", 85)):
            m = OxmlElement("w:" + side)
            m.set(qn("w:w"), str(v)), m.set(qn("w:type"), "dxa")
            mar.append(m)
        pr.append(mar)

        def fill(cells, values, header, alt):
            for i in range(n):
                cell = cells[i]
                cell.width, cell.vertical_alignment = Cm(widths[i]), WD_CELL_VERTICAL_ALIGNMENT.TOP
                v = values[i] if i < len(values) and values[i] is not None else ""
                par = cell.paragraphs[0]
                par.alignment, par.paragraph_format.space_after = WD_ALIGN_PARAGRAPH.LEFT, Pt(0)
                run = par.add_run(breakable(v))
                run.font.size = Pt(size)
                if header:
                    run.bold, run.font.color.rgb = True, RGBColor(255, 255, 255)
                    shade(cell, NAVY)
                elif alt:
                    shade(cell, "F2F2F2")

        fill(t.rows[0].cells, headers, True, False)
        hdr = OxmlElement("w:tblHeader")
        hdr.set(qn("w:val"), "true")
        t.rows[0]._tr.get_or_add_trPr().append(hdr)
        for k, row in enumerate(rows):
            r = t.add_row()
            fill(r.cells, list(row), False, k % 2 == 1)
            cs = OxmlElement("w:cantSplit")
            cs.set(qn("w:val"), "true")
            r._tr.get_or_add_trPr().append(cs)
        for i, col in enumerate(t.columns):
            col.width = Cm(widths[i])
        d.add_paragraph().paragraph_format.space_after = Pt(2)
        return t

    def rated(par, item):
        text, conf = (item.get("text", ""), item.get("confidence")) if isinstance(item, dict) else (item, None)
        par.add_run(str(text))
        if conf:
            r = par.add_run(f"  [{conf}]")
            r.italic, r.font.size, r.font.color.rgb = True, Pt(9), RGBColor.from_string(GREY)

    def from_rows(data, b, label):
        if not data:
            d.add_paragraph(f"No entries ({label}).")
            return
        cols = b.get("columns") or list(data[0].keys())
        bad = [x for x in cols if x not in data[0]]
        if bad:
            sys.exit(f"{label}: unknown column(s) {bad}. Available: {list(data[0].keys())}")
        limit = int(b.get("max_rows", 60))
        table(cols, [[r.get(x, "") for x in cols] for r in data[:limit]])
        if len(data) > limit:
            d.add_paragraph(f"First {limit} of {len(data)} rows shown. The complete list is in {label}.").runs[0].italic = True

    def blocks(items):
        for b in items:
            if "h" in b:
                d.add_heading(str(b["h"]), level=2)
            elif "p" in b:
                rated(d.add_paragraph(), {"text": b["p"], "confidence": b.get("confidence")})
            elif "bullets" in b:
                for x in b["bullets"]:
                    rated(d.add_paragraph(style="List Bullet"), x)
            elif "steps" in b:
                for k, x in enumerate(b["steps"], 1):
                    p = d.add_paragraph()
                    p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Cm(1.0), Cm(-0.8)
                    p.add_run(f"{k}.\t")
                    rated(p, x)
            elif "table" in b:
                table(b["table"]["headers"], b["table"]["rows"], b["table"].get("widths"))
            elif "register" in b:
                if b["register"] not in SHEETS:
                    sys.exit(f"Unknown register '{b['register']}'. Allowed: {sorted(SHEETS)}")
                rows = [r for r in registers.get(b["register"], []) if any(r.values())]
                rows = [{k: r.get(k, "") for k in SHEETS[b["register"]]} for r in rows]
                from_rows(rows, b, f"the {b['register']} register workbook")
            elif "csv" in b:
                path = b["csv"] if os.path.isabs(b["csv"]) else os.path.join(base, b["csv"])
                if not os.path.exists(path):
                    sys.exit(f"CSV not found: {path}")
                from_rows(read_csv(path), b, os.path.basename(path))
            elif "code" in b:
                p = d.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.6)
                r = p.add_run(str(b["code"]))
                r.font.name, r.font.size = "Consolas", Pt(9)
            elif "image" in b:
                path = b["image"] if os.path.isabs(b["image"]) else os.path.join(base, b["image"])
                if not os.path.exists(path):
                    sys.exit(f"Image not found: {path}")
                pic = d.add_picture(path, width=Cm(min(state["width"], 16.0)))
                if pic.height > Cm(MAX_IMG_H):  # tall diagram: fit the page height instead
                    ratio = Cm(MAX_IMG_H) / pic.height
                    pic.width, pic.height = int(pic.width * ratio), Cm(MAX_IMG_H)
                d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                d.paragraphs[-1].paragraph_format.keep_with_next = True
                cap = d.add_paragraph()
                cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cr = cap.add_run(str(b.get("caption", "")))
                cr.italic, cr.font.size = True, Pt(9)
            else:
                sys.exit(f"Unknown block type: {list(b)}")

    # cover
    for _ in range(6):
        d.add_paragraph()
    p = d.add_paragraph()
    r = p.add_run("UiPath Process Reverse-Engineering Document")
    r.bold, r.font.size, r.font.color.rgb = True, Pt(26), RGBColor.from_string(NAVY)
    p = d.add_paragraph()
    r = p.add_run(f"{meta['process_name']}  ({meta['process_id']})")
    r.font.size, r.font.color.rgb = Pt(16), RGBColor.from_string(GREY)
    d.add_paragraph()
    table(["Item", "Detail"], [["Document version", meta["document_version"]], ["Document date", meta["document_date"]],
                               ["Prepared by", meta["prepared_by"]], ["Status", meta["status"]],
                               ["Basis of analysis", meta["primary_artifact_set"]]], widths=[5, 11.6])
    p = d.add_paragraph()
    r = p.add_run("This document was reconstructed from the supplied artifacts only. No subject-matter expert, original "
                  "developer or support contact was available. Every statement is classified by evidence confidence.")
    r.italic, r.font.size = True, Pt(9.5)
    d.add_page_break()
    d.add_heading("Contents", level=1)
    titles = [f"{i}. {t}" for i, t in enumerate(SECTIONS, 1)] + [f"Appendix {k}: {v}" for k, v in APPENDICES.items()]
    last = None
    for n, title in enumerate(titles):  # a TOC field Word can refresh, pre-filled so the page is never empty
        last = d.add_paragraph()
        last.paragraph_format.space_after = Pt(1)
        if n == 0:
            for kind in ("begin", "instr", "separate"):
                el = OxmlElement("w:instrText" if kind == "instr" else "w:fldChar")
                if kind == "instr":
                    el.set(qn("xml:space"), "preserve")
                    el.text = 'TOC \\o "1-2" \\h \\z \\u'
                else:
                    el.set(qn("w:fldCharType"), kind)
                    if kind == "begin":
                        el.set(qn("w:dirty"), "true")
                last.add_run()._r.append(el)
        last.add_run(title)
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    last.add_run()._r.append(end)
    d.add_page_break()

    # 1 Document Control is generated, so it is identical in every document
    d.add_heading("1. Document Control", level=1)
    table(["Item", "Detail"], [["Process name", meta["process_name"]], ["Process identifier", meta["process_id"]],
                               ["Date artifacts received", meta["date_artifacts_received"]],
                               ["Primary artifact set", meta["primary_artifact_set"]],
                               ["Prepared by", meta["prepared_by"]], ["Status", meta["status"]]], widths=[5, 11.6])
    d.add_heading("Revision history", level=2)
    hist = meta.get("revision_history") or [[meta["document_version"], meta["document_date"], meta["prepared_by"], "Initial issue"]]
    table(["Version", "Date", "Author", "Change"], hist, widths=[2.2, 3, 4, 7.4])
    d.add_heading("Evidence confidence classification", level=2)
    table(["Class", "Meaning"], CONFIDENCE, widths=[4, 12.6])
    blocks(secs.get("1", []))
    for i in range(2, len(SECTIONS) + 1):
        d.add_heading(f"{i}. {SECTIONS[i-1]}", level=1)
        blocks(secs[str(i)])

    # appendices on landscape pages, so the wide registers stay readable
    land = d.add_section(WD_SECTION.NEW_PAGE)
    land.orientation, land.page_width, land.page_height = WD_ORIENT.LANDSCAPE, Cm(29.7), Cm(21)
    land.left_margin = land.right_margin = land.top_margin = land.bottom_margin = Cm(2.2)
    state["width"] = LANDSCAPE_W
    for k, title in APPENDICES.items():
        d.add_heading(f"Appendix {k}: {title}", level=1)
        blocks(apps[k])

    hp = sec0.header.paragraphs[0]  # later sections are linked to these, so they are written once
    hr = hp.add_run(f"{meta['process_name']} - Process Reverse-Engineering Document")
    hr.font.size, hr.font.color.rgb = Pt(8.5), RGBColor.from_string(GREY)
    fp = sec0.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fr = fp.add_run(f"Version {meta['document_version']}  |  {meta['document_date']}  |  Page ")
    fr.font.size = Pt(8.5)
    field(fp, "PAGE")
    upd = OxmlElement("w:updateFields")
    upd.set(qn("w:val"), "true")
    d.settings.element.append(upd)
    d.save(out_path)
    print("Wrote", out_path)


def build_registers(path, out, single):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    data = json.load(open(path, encoding="utf-8"))
    extra = [k for k in data if k not in SHEETS]
    if extra:
        sys.exit(f"Unknown register sheet(s): {extra}. Allowed: {sorted(SHEETS)}")
    os.makedirs(out, exist_ok=True)

    def fill(ws, cols, rows):
        ws.append(cols)
        for r in rows:
            bad = [k for k in r if k not in cols]
            if bad:
                sys.exit(f"Sheet '{ws.title}': unknown column(s) {bad}. Allowed: {cols}")
            ws.append(["" if r.get(c) is None else r.get(c) for c in cols])
        for i, c in enumerate(cols, 1):
            cell = ws.cell(row=1, column=i)
            cell.font, cell.fill = Font(bold=True, color="FFFFFF", name="Calibri"), PatternFill("solid", fgColor=NAVY)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            longest = max([len(str(c))] + [len(str(r.get(c, "") or "")) for r in rows])
            ws.column_dimensions[get_column_letter(i)].width = max(12, min(60, longest + 2))
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions

    if single:
        wb = Workbook()
        wb.remove(wb.active)
        for fname, (sheet, cols) in REGISTERS.items():
            fill(wb.create_sheet(sheet), cols, [r for r in data.get(sheet, []) if any(r.values())])
        p = os.path.join(out, "Reverse_Engineering_Registers.xlsx")
        wb.save(p)
        print("Wrote", p)
    else:
        for fname, (sheet, cols) in REGISTERS.items():
            wb = Workbook()
            wb.active.title = sheet
            fill(wb.active, cols, [r for r in data.get(sheet, []) if any(r.values())])
            wb.save(os.path.join(out, fname))
            print("Wrote", os.path.join(out, fname))


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "seed":
        seed(a[1])
    elif len(a) == 2 and a[0] == "skeleton":
        skeleton(a[1])
    elif len(a) == 3 and a[0] == "docx":
        build_docx(a[1], a[2])
    elif len(a) in (3, 4) and a[0] == "registers":
        build_registers(a[1], a[2], "--single" in a)
    else:
        sys.exit(__doc__)
```

## End of toolkit

The three scripts end above this line. Nothing below this heading is code.