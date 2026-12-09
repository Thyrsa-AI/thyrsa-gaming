#!/usr/bin/env python3
"""handoff_check.py - check the top entry of brain/context/IN-FLIGHT.md before a session hands off.

The top entry is the first '## ' heading outside a code block. It must have all seven fields, each on its own line as
**Field:** value, with a real value (not empty, not a <placeholder>):
  Goal, State, Next, Paths, Proof, Lanes, Open items
Proof must say what was SEEN and what was REPORTED. Every path in backticks on the Paths line must be relative and exist
under the project root.

Usage: python3 tools/handoff_check.py [--file brain/context/IN-FLIGHT.md] [--root <project-root>]
Exit 0 = good, 1 = something to fix (each problem printed), 2 = file missing.
"""
import argparse, os, re, sys

FIELDS = ("Goal", "State", "Next", "Paths", "Proof", "Lanes", "Open items")
FIELD_RX = re.compile(r"^\*\*(" + "|".join(re.escape(f) for f in FIELDS) + r"):\*\*\s*(.*)$")


def top_entry(text):
    """Return (heading, lines) of the first '## ' entry outside fenced code blocks, or (None, [])."""
    fenced, heading, body = False, None, []
    for line in text.splitlines():
        if line.strip().startswith("```"):
            fenced = not fenced
            if heading is not None:
                body.append(line)
            continue
        if not fenced and line.startswith("## "):
            if heading is not None:
                break
            heading = line[3:].strip()
            continue
        if heading is not None:
            body.append(line)
    return heading, body


def parse_fields(lines):
    """Field values; a value continues on following lines until the next field."""
    out, cur = {}, None
    for line in lines:
        m = FIELD_RX.match(line.strip())
        if m:
            cur = m.group(1)
            out[cur] = m.group(2).strip()
        elif cur and line.strip() and not line.startswith("#"):
            out[cur] += " " + line.strip()
    return out


def is_placeholder(v):
    v = v.strip()
    return not v or v.upper() in ("TODO", "TBD", "-", "N/A") or bool(re.fullmatch(r"<[^>]*>[.,]?", v))


def check(file, root):
    problems = []
    with open(file, encoding="utf-8") as fh:
        text = fh.read()
    heading, body = top_entry(text)
    if heading is None:
        return ["no entry found (expected a '## YYYY-MM-DD HH:MM - <game>: <title>' heading)"]
    f = parse_fields(body)
    for name in FIELDS:
        if name not in f:
            problems.append(f"missing field **{name}:**")
        elif is_placeholder(f[name]) or re.search(r"<[a-z][^<>]*>", f[name]):
            problems.append(f"field {name} still holds a placeholder: {f[name][:80]!r}")
    proof = f.get("Proof", "").lower()
    if proof and ("seen" not in proof or "reported" not in proof):
        problems.append("Proof must say what was SEEN and what was only REPORTED (write 'REPORTED: none' if nothing was)")
    paths = re.findall(r"`([^`]+)`", f.get("Paths", ""))
    if "Paths" in f and not paths:
        problems.append("Paths lists no files; put each path in backticks: `brain/projects/<game>/STATE.md`")
    for p in paths:
        if os.path.isabs(p) or p.startswith("~") or re.match(r"^[A-Za-z]:[\\/]", p):
            problems.append(f"path must be relative to the project root: {p}")
        elif ".." in p.replace("\\", "/").split("/"):
            problems.append(f"path must stay inside the project: {p}")
        elif not os.path.exists(os.path.join(root, p)):
            problems.append(f"path does not exist: {p}")
    return problems


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description="Check the top IN-FLIGHT entry before a handoff.")
    ap.add_argument("--root", default=os.path.dirname(here), help="project root (default: the folder above tools/)")
    ap.add_argument("--file", default=None, help="IN-FLIGHT file (default: <root>/brain/context/IN-FLIGHT.md)")
    a = ap.parse_args(argv)
    file = a.file or os.path.join(a.root, "brain", "context", "IN-FLIGHT.md")
    if not os.path.isfile(file):
        print(f"handoff_check: no file {file}")
        return 2
    problems = check(file, a.root)
    if problems:
        print(f"handoff_check: FIX {len(problems)} problem(s) in the top entry:")
        for p in problems:
            print("  - " + p)
        return 1
    print("handoff_check: OK (top entry complete, all paths exist)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
