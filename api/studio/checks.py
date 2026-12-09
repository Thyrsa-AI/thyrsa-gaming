"""Build check runs: what a pipeline sends after a build, and how two builds are read side by side.

A check run is a dict:
  {"id": "run-0.4.2", "build": "0.4.2", "result": "PASS" | "FAIL" | "PARTIAL", "runner": "unity-player", "summary": "...",
   "shots":  [{"name": "c01-overview-approach.png", "set": "core", "role": "overview", "area": "overview", "ms": 14.2}],
   "sheets": [{"name": "00-overview.jpg", "views": 6}], "errors": ["one line per error"], "timelapse": {"name": "day.mp4"}}
A shot's name is the CAMERA's stable name: two builds are compared by it. set "core" = taken every build; any other name is a
focus set. role "overview" = may be the build's thumbnail. ms = frame time at that view (leave out when not timed).
Docs: docs/studio/builds-and-checks.md.
"""
import re

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.()-]{0,159}$")          # a plain file name, no folders
REF_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:/@-]{0,119}$")
ROLES = ("view", "overview", "plan", "diff")
MAX_SHOTS, MAX_SHEETS, MAX_ERRORS = 480, 60, 200


def cam_key(name):
    """The name two builds are matched by: no extension, lower case ("Gate.PNG" in one build matches "gate.jpg" in the next)."""
    return re.sub(r"\.[A-Za-z0-9]{2,5}$", "", name).lower()


def validate(run):
    """Return a list of problems (empty = the run may be stored). Fills the defaults set="core" and role="view" in place."""
    bad = []
    if not isinstance(run, dict): return ["a check run is a JSON object"]
    if not REF_RE.match(str(run.get("id", ""))): bad.append("id: your own stable id for this run (letters, numbers and _ . : / @ -)")
    if run.get("result") not in (None, "PASS", "FAIL", "PARTIAL"): bad.append("result: PASS, FAIL or PARTIAL")
    shots, sheets, errors = run.setdefault("shots", []), run.setdefault("sheets", []), run.setdefault("errors", [])
    if len(shots) > MAX_SHOTS or len(sheets) > MAX_SHEETS or len(errors) > MAX_ERRORS:
        bad.append(f"at most {MAX_SHOTS} shots, {MAX_SHEETS} sheets and {MAX_ERRORS} error lines")
    seen = set()
    for s in shots:
        name = str(s.get("name", "")) if isinstance(s, dict) else ""
        if not NAME_RE.match(name): bad.append(f"shot name {name!r}: a plain file name (no folders)"); continue
        if cam_key(name) in seen: bad.append(f"two shots share the camera name {name}")
        seen.add(cam_key(name)); s.setdefault("set", "core"); s.setdefault("role", "view")
        if s["role"] not in ROLES: bad.append(f"{name}: role is one of {', '.join(ROLES)}")
        ms = s.get("ms")
        if ms is not None and (isinstance(ms, bool) or not isinstance(ms, (int, float)) or not 0 <= ms <= 100000): bad.append(f"{name}: ms is a frame time in milliseconds")
    names = [str(s.get("name", "")) if isinstance(s, dict) else "" for s in sheets]
    if len(set(names)) != len(names) or not all(NAME_RE.match(n) for n in names): bad.append("sheet names must be unique plain file names")
    return bad


def verdict(result, check_result=None):
    """A build's result line is free text ("PASS", "walk PASS; fuzz FAIL 4", "pending"): the tag it earns. PASS and FAIL in one
    line is PARTIAL. When the build's own line says nothing, the check run's result is the fallback. Returns PASS/FAIL/PARTIAL/NONE."""
    def of(text):
        s = (text or "").upper()
        ok, no = bool(re.search(r"\bPASS(ED)?\b", s)), bool(re.search(r"\bFAIL(ED|URE)?\b", s))
        return "PARTIAL" if re.search(r"\bPARTIAL\b", s) or (ok and no) else "FAIL" if no else "PASS" if ok else "NONE"
    v = of(result)
    return of(check_result) if v == "NONE" else v


def timed(shot):
    ms = shot.get("ms")
    return isinstance(ms, (int, float)) and not isinstance(ms, bool) and ms > 0


def speed(shots, core_only=False):
    """Speed of a run from its timed views: {"n", "avg", "worst", "worst_name"}. A view sent without ms was not timed."""
    t = [s for s in shots if timed(s) and (not core_only or s.get("set", "core") == "core")]
    if not t: return {"n": 0, "avg": None, "worst": None, "worst_name": None}
    w = max(t, key=lambda s: s["ms"])
    return {"n": len(t), "avg": round(sum(s["ms"] for s in t) / len(t), 1), "worst": round(w["ms"], 1), "worst_name": w["name"]}


def thumb_shot(shots):
    """The build's thumbnail: the first overview picture, else the first core view, else the first view. Never a plan or a diff."""
    views = [s for s in shots if s.get("role", "view") in ("overview", "view")]
    for pick in (lambda s: s.get("role") == "overview", lambda s: s.get("set", "core") == "core", lambda s: True):
        hit = next((s for s in views if pick(s)), None)
        if hit: return hit
    return None


def by_set(shots):
    """Shots grouped for a grid: core first, then every focus set in the order the run sent them. [(set, [shots])]."""
    groups = {}
    for s in shots: groups.setdefault(s.get("set", "core"), []).append(s)
    return sorted(groups.items(), key=lambda kv: kv[0] != "core")


def compare_runs(a, b):
    """Two runs side by side, matched by camera name: A's order first, then what only B has.
    delta = B - A in ms (below 0 = B is faster); None unless both sides were timed."""
    other = {cam_key(s["name"]): s for s in b}
    pairs = []
    for s in a:
        k = cam_key(s["name"]); o = other.pop(k, None)
        pairs.append({"key": k, "a": s, "b": o, "delta": round(o["ms"] - s["ms"], 2) if o and timed(s) and timed(o) else None})
    pairs += [{"key": k, "a": None, "b": s, "delta": None} for k, s in other.items()]
    d = [p["delta"] for p in pairs if p["delta"] is not None]
    return {"pairs": pairs, "both": sum(1 for p in pairs if p["a"] and p["b"]), "only_a": sum(1 for p in pairs if p["a"] and not p["b"]),
            "only_b": sum(1 for p in pairs if p["b"] and not p["a"]), "avg_delta": round(sum(d) / len(d), 2) if d else None}


def fmt_delta(d):
    """"+1.4 ms" / "-0.6 ms" / "same" (under 0.05 ms) / "-" (not comparable)."""
    if d is None: return "-"
    return "same" if abs(d) < 0.05 else f"{'+' if d > 0 else '-'}{abs(d):.1f} ms"
