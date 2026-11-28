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
