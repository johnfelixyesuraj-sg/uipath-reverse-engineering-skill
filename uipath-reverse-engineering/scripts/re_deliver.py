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
