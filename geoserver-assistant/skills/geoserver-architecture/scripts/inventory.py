#!/usr/bin/env python3
"""Static inventory of a GeoServer source checkout.

Read-only: parses pom.xml, applicationContext.xml, Java and docs as text; never builds or runs project code.

Usage:
    python3 -I inventory.py <repo_path> [--module NAME] [--section S ...] [--format md|json] [--max N]

Sections: modules, rest, extension-points, properties, docs-gaps
"""
import argparse
import json
import os
import re
import subprocess
import sys
from collections import defaultdict

SKIP = {".git", "target", "node_modules", ".idea", ".settings"}
SECTIONS = ["modules", "rest", "extension-points", "properties", "docs-gaps"]
MAPPING = re.compile(r"@(Request|Get|Post|Put|Patch|Delete)Mapping\b")
STRING = re.compile(r'"((?:[^"\\]|\\.)*)"')
PROP = re.compile(r'(?:GeoServerExtensions\.getProperty|System\.getProperty|System\.getenv|Boolean\.getBoolean|Integer\.getInteger)\(\s*("[^"]+"|[A-Z][A-Z0-9_]{3,})')
PROP_BARE = re.compile(r'(?<![.\w])getProperty\(\s*("[A-Z][A-Z0-9_]{4,}")')
CONST = re.compile(r'static\s+final\s+String\s+(\w+)\s*=\s*"([^"]+)"')
EXT = re.compile(r"GeoServerExtensions\s*\.\s*(?:extensions|bean)\(\s*([A-Z]\w+)\.class")


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return ""


def git(root, *a):
    try:
        return subprocess.run(["git", "-C", root, *a], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


def line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def tag(xml, name):
    m = re.search(rf"<{name}>\s*([^<]+?)\s*</{name}>", xml)
    return m.group(1) if m else ""


def balanced(text, start):
    """Text inside the parentheses that open at or right after start ('' if none)."""
    i = start
    while i < len(text) and text[i].isspace():
        i += 1
    if i >= len(text) or text[i] != "(":
        return ""
    depth, j, instr = 0, i, False
    while j < len(text):
        ch = text[j]
        if instr:
            if ch == "\\":
                j += 1
            elif ch == '"':
                instr = False
        elif ch == '"':
            instr = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[i + 1:j]
        j += 1
    return ""


def paths_in(args):
    """Path strings of a mapping annotation, ignoring produces/consumes/params/headers."""
    args = re.sub(r"\b(produces|consumes|params|headers|name)\s*=\s*(\{[^}]*\}|[^,]+)", "", args)
    prefix = "/rest" if "ROOT_PATH" in args else ""
    found = [prefix + s for s in STRING.findall(args)] or ([prefix] if prefix else [])
    if not found and re.search(r"[A-Z_]{4,}", args):
        return ["<" + " ".join(args.split()) + ">"]  # path comes from a constant: show the expression
    return found


def find_modules(root):
    src = os.path.join(root, "src")
    mods = []
    for d, dirs, files in os.walk(src):
        dirs[:] = sorted(x for x in dirs if x not in SKIP)
        if "pom.xml" not in files:
            continue
        if not os.path.isdir(os.path.join(d, "src", "main")):
            continue
        xml = read(os.path.join(d, "pom.xml"))
        own = re.sub(r"<(parent|dependencies|dependencyManagement|build|profiles)>.*?</\1>", "", xml, flags=re.S)
        rel = os.path.relpath(d, root)
        kind = "extension" if rel.startswith("src/extension") else "community" if rel.startswith("src/community") else "core"
        deps = sorted(set(re.findall(r"<artifactId>(gs-[\w-]+)</artifactId>",
                                     "".join(re.findall(r"<dependencies>.*?</dependencies>", xml, flags=re.S)))))
        mods.append({"artifact": tag(own, "artifactId"), "name": tag(own, "name"), "path": rel, "kind": kind, "depends_on": deps})
    return mods


def scan(root, modules):
    rest, points, props = [], defaultdict(list), defaultdict(list)
    consts, pending = {}, []
    for m in modules:
        for d, dirs, files in os.walk(os.path.join(root, m["path"], "src", "main", "java")):
            dirs[:] = [x for x in dirs if x not in SKIP]
            for f in files:
                if not f.endswith(".java"):
                    continue
                path = os.path.join(d, f)
                rel, text = os.path.relpath(path, root), read(path)
                local = dict(CONST.findall(text))
                consts.update({k: v for k, v in local.items() if k not in consts})
                for x in EXT.finditer(text):
                    points[x.group(1)].append(f"{rel}:{line_of(text, x.start())}")
                for x in list(PROP.finditer(text)) + list(PROP_BARE.finditer(text)):
                    pending.append((x.group(1), local, f"{rel}:{line_of(text, x.start())}"))
                if "@RestController" in text or "@Controller" in text:
                    cls = re.search(r"\bclass\s+\w+", text)
                    split = cls.start() if cls else 0
                    bases = [""]
                    for x in MAPPING.finditer(text):
                        args = balanced(text, x.end())
                        if x.start() < split:
                            bases = paths_in(args) or [""]
                            continue
                        verb = x.group(1).upper()
                        if verb == "REQUEST":
                            verb = ",".join(re.findall(r"RequestMethod\.(\w+)", args)) or "ANY"
                        for b in bases:
                            for p in paths_in(args) or [""]:
                                rest.append({"method": verb, "path": (b.rstrip("/") + "/" + p.lstrip("/")).rstrip("/") or "/",
                                             "source": f"{rel}:{line_of(text, x.start())}", "module": m["artifact"]})
    for raw, local, where in pending:
        name = raw.strip('"') if raw.startswith('"') else local.get(raw) or consts.get(raw)
        if name and not re.match(r"(java|user|os|file|line|path)\.", name):
            props[name].append(where)
    # interfaces: where each extension point is declared
    wanted, declared = set(points), {}
    for m in modules:
        for d, _, files in os.walk(os.path.join(root, m["path"], "src", "main", "java")):
            for f in files:
                if f[:-5] in wanted and f.endswith(".java"):
                    declared[f[:-5]] = os.path.relpath(os.path.join(d, f), root)
    pts = [{"type": k, "declared_in": declared.get(k, "(outside this checkout or nested type)"), "looked_up_at": v}
           for k, v in sorted(points.items())]
    rest = [dict(t) for t in {tuple(sorted(r.items())) for r in rest}]
    return sorted(rest, key=lambda r: (r["path"], r["method"])), pts, {k: sorted(set(v)) for k, v in sorted(props.items())}


def docs_gaps(root, props, rest):
    parts = []
    for base in ("doc/en/user", "doc/en/api"):
        for d, dirs, files in os.walk(os.path.join(root, base)):
            dirs[:] = [x for x in dirs if x not in SKIP]
            for f in files:
                if f.endswith((".md", ".rst", ".yaml", ".txt")):
                    parts.append(read(os.path.join(d, f)))
    docs = "\n".join(parts)
    if not docs:
        return {"note": "no documentation found under doc/en"}
    undocumented = sorted(p for p in props if p not in docs)
    first = sorted({r["path"].split("/")[2] for r in rest if r["path"].startswith("/rest/") and len(r["path"].split("/")) > 2})
    first = [s for s in first if s and "{" not in s and f"/{s}" not in docs]
    parts = []
    for d, dirs, files in os.walk(os.path.join(root, "src")):
        dirs[:] = [x for x in dirs if x not in SKIP and x != "test"]
        for f in files:
            if f.endswith((".java", ".xml", ".properties")):
                parts.append(read(os.path.join(d, f)))
    java = "\n".join(parts)
    ref = read(os.path.join(root, "doc/en/user/configuration/properties/index.md"))
    listed = {re.split(r"<br>|\s", c)[0] for c in re.findall(r"^\|\s*([A-Za-z][\w.\-]+(?:<br>[^|]*)?)\s*\|", ref, flags=re.M)}
    return {"properties_read_in_code_but_not_in_docs": undocumented,
            "documented_properties_absent_from_this_repo": sorted(x for x in listed - set(props) if x != "Application" and x not in java),
            "rest_roots_not_in_docs": first}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo")
    ap.add_argument("--module", help="only modules whose artifact id or path contains this text")
    ap.add_argument("--section", action="append", choices=SECTIONS)
    ap.add_argument("--format", choices=["md", "json"], default="md")
    ap.add_argument("--max", type=int, default=80, help="rows per table in md output")
    a = ap.parse_args()
    root = os.path.abspath(a.repo)
    if not os.path.isfile(os.path.join(root, "src", "pom.xml")) or not os.path.isdir(os.path.join(root, "src", "main")):
        sys.exit("Not a GeoServer checkout: src/pom.xml and src/main not found.")
    want = a.section or SECTIONS
    mods = find_modules(root)
    if a.module:
        mods = [m for m in mods if a.module.lower() in (m["artifact"] + " " + m["path"]).lower()]
        if not mods:
            sys.exit(f"No module matches {a.module!r}")
        want = [s for s in want if s != "docs-gaps"] if not a.section else want
    pom = read(os.path.join(root, "src", "pom.xml"))
    out = {"repo": {"branch": git(root, "rev-parse", "--abbrev-ref", "HEAD"), "commit": git(root, "rev-parse", "--short", "HEAD"),
                    "version": tag(pom, "revision") or tag(pom, "version"), "geotools": tag(pom, "gt.version"), "geowebcache": tag(pom, "gwc.version")}}
    rest = points = props = None
    if set(want) - {"modules"}:
        rest, points, props = scan(root, mods)
    if "modules" in want:
        out["modules"] = mods
    if "rest" in want:
        out["rest"] = rest
    if "extension-points" in want:
        out["extension_points"] = points
    if "properties" in want:
        out["properties"] = props
    if "docs-gaps" in want:
        out["docs_gaps"] = docs_gaps(root, props, rest)
    if a.format == "json":
        print(json.dumps(out, indent=2))
        return

    def table(title, head, rows):
        print(f"\n## {title} ({len(rows)})\n\n| " + " | ".join(head) + " |\n|" + "---|" * len(head))
        for r in rows[:a.max]:
            print("| " + " | ".join(str(c).replace("|", "\\|") for c in r) + " |")
        if len(rows) > a.max:
            print(f"\n... {len(rows) - a.max} more; raise --max or use --format json")

    r = out["repo"]
    print(f"# GeoServer inventory\n\nBranch `{r['branch']}`, commit `{r['commit']}`, version {r['version']}, GeoTools {r['geotools']}, GeoWebCache {r['geowebcache']}")
    if "modules" in out:
        table("Modules", ["kind", "artifact", "path", "gs dependencies"], [(m["kind"], m["artifact"], m["path"], len(m["depends_on"])) for m in mods])
    if "rest" in out:
        table("REST mappings", ["method", "path", "source"], [(x["method"], f"`{x['path']}`", x["source"]) for x in rest])
    if "extension_points" in out:
        table("Extension points looked up through GeoServerExtensions", ["type", "declared in", "lookups", "first lookup"],
              [(p["type"], p["declared_in"], len(p["looked_up_at"]), p["looked_up_at"][0]) for p in points])
    if "properties" in out:
        table("Application properties read in code", ["property", "read at"], [(f"`{k}`", v[0]) for k, v in props.items()])
    if "docs_gaps" in out:
        print("\n## Docs gaps (leads to verify)\n")
        for k, v in out["docs_gaps"].items():
            print(f"- **{k.replace('_', ' ')}** ({len(v) if isinstance(v, list) else 'n/a'}): " + (", ".join(f"`{i}`" for i in v[:a.max]) if isinstance(v, list) else v))


if __name__ == "__main__":
    main()
