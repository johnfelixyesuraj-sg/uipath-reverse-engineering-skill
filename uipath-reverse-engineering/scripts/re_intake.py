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
