#!/usr/bin/env python3
"""shot_plan.py - edit a CheckShots plan (core views every build + focus views of the piece you are working on).

Usage (plan path: --plan FILE, or $THYRSA_SHOT_PLAN, default Assets/Resources/check_shots.json):
  shot_plan.py                        show the plan: focus, sets, how many pictures the next build takes
  shot_plan.py focus <set>[,<set>]    point the focus at these sets ("none" = core only)
  shot_plan.py add <set> <id> <area> cx cy cz lx ly lz   add/replace a view (world metres: camera position, look-at point)
  shot_plan.py retire <set>           the piece is done: its views stop running (kept in the file as "retired")
  shot_plan.py timelapse on|off       day time-lapse in the next build; reset-one-build turns it off again
Rule of thumb: ~20 core views sorted by area; 4-6 focus views per piece (both sides, end-on, high three-quarter, person height,
in context); retire the set when the piece is done. See docs/lessons/check-shots-core-focus.md.
"""
import json, os, sys
from pathlib import Path

PLAN = Path(os.environ.get("THYRSA_SHOT_PLAN", "Assets/Resources/check_shots.json"))

def load(): return json.loads(PLAN.read_text())
def save(p): PLAN.write_text(json.dumps(p, indent=1, ensure_ascii=False) + "\n")

def show(p):
    focus = [f for f in (p.get("focus") or "").split(",") if f.strip()]
    print(f"focus: {', '.join(focus) or '(none: core only)'} | time-lapse: {p.get('timelapse')} ({p.get('timelapseFrames', 72)} frames)")
    for s in p["sets"]:
        state = s["run"] if s["run"] != "focus" else ("FOCUS" if s["name"] in focus else "focus set (idle)")
        areas = sorted({q.get("area", "") for q in s["shots"]})
        print(f"  {s['name']:<14} {state:<18} {len(s['shots']):>3} shots  areas: {', '.join(areas)}")
    n = sum(len(s["shots"]) for s in p["sets"] if s["run"] == "core" or (s["run"] == "focus" and s["name"] in focus))
    print(f"pictures next build: {n}" + (" + time-lapse" if p.get("timelapse") else ""))

def main(a):
    p = load()
    if not a: return show(p)
    cmd = a[0]
    if cmd == "focus":
        names = [] if a[1] == "none" else [x.strip() for x in a[1].split(",")]
        known = {s["name"] for s in p["sets"] if s["run"] in ("focus", "retired")}
        for n in names:
            if n not in known: sys.exit(f"no focus set '{n}' (sets: {', '.join(sorted(known))}); add views first with: add {n} ...")
        for s in p["sets"]:
            if s["name"] in names and s["run"] == "retired": s["run"] = "focus"
        p["focus"] = ",".join(names)
    elif cmd == "timelapse": p["timelapse"] = a[1] == "on"
    elif cmd == "reset-one-build": p["timelapse"] = False
    elif cmd == "add":
        st, sid, area = a[1], a[2], a[3]; v = [float(x) for x in a[4:10]]
        s = next((s for s in p["sets"] if s["name"] == st), None)
        if s is None: s = {"name": st, "run": "focus", "shots": []}; p["sets"].append(s)
        s["shots"] = [q for q in s["shots"] if q["id"] != sid] + [{"id": sid, "area": area, "cam": v[:3], "look": v[3:]}]
    elif cmd == "retire":
        s = next((s for s in p["sets"] if s["name"] == a[1]), None)
        if s is None or s["run"] == "core": sys.exit("only focus sets retire")
        s["run"] = "retired"; p["focus"] = ",".join(f for f in (p.get("focus") or "").split(",") if f and f != a[1])
    else: sys.exit(__doc__)
    save(p); show(p)

if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--plan"]: PLAN = Path(args[1]); args = args[2:]
    main(args)
