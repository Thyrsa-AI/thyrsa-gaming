"""Monitoring rules: everything here is computed from rows the build pipeline and the game already send by themselves.

  build points  -> trend_of, frame_regression        (from build rows + check runs)
  newest rows   -> pipeline_state                    (did the newest build arrive with its check run and map snapshot?)
  API call log  -> api_health                        (errors, rate limits, slow doors)
  all of it     -> alerts_of, status_line            (the "needs you" list)
  staged runs   -> prune_plan                        (retention: older runs move to a trash folder, nothing is deleted)
Docs: docs/studio/monitoring.md.
"""
from datetime import datetime, timezone

DEFAULT_RULES = {"fail_streak": 3, "frame_regress_pct": 20, "frame_window": 5, "api_error_pct": 10, "api_min_calls": 20, "pipeline_grace_min": 30}
_RULE_LIMITS = {"fail_streak": (1, 50), "frame_regress_pct": (1, 500), "frame_window": (2, 20), "api_error_pct": (0.1, 100),
                "api_min_calls": (1, 100000), "pipeline_grace_min": (0, 1440)}
KEEP_DEFAULT = 10


def rules_from(setting):
    """Rules from a settings value: only known keys, only numbers inside sane limits; anything else keeps its default."""
    out = dict(DEFAULT_RULES)
    for k, (lo, hi) in _RULE_LIMITS.items():
        v = setting.get(k) if isinstance(setting, dict) else None
        if isinstance(v, (int, float)) and not isinstance(v, bool) and lo <= v <= hi: out[k] = v
    return out


# ---- build health -----------------------------------------------------------------------------------------------------
# A build point is {"id", "number", "verdict": PASS|FAIL|PARTIAL|NONE, "avg": ms | None, "checked": bool}. Lists are OLDEST FIRST.
def trend_of(points):
    """Counts per verdict, the pass rate of the builds that have a verdict, and how many of the NEWEST builds failed in a row."""
    counts = {"PASS": 0, "FAIL": 0, "PARTIAL": 0, "NONE": 0}
    for p in points: counts[p["verdict"]] += 1
    judged = counts["PASS"] + counts["FAIL"] + counts["PARTIAL"]
    streak = 0
    for p in reversed(points):
        if p["verdict"] != "FAIL": break
        streak += 1
    return {"n": len(points), "counts": counts, "pass_rate": round(counts["PASS"] / judged * 100) if judged else None, "fail_streak": streak,
            "checked": sum(1 for p in points if p.get("checked")), "timed": sum(1 for p in points if p.get("avg") is not None)}


def frame_regression(points, window=5, minimum=2):
    """The newest TIMED build against the average of the `window` timed builds before it. None when there are fewer than
    `minimum` builds to compare with, or when the newest build of all was not timed (an untimed build says nothing about speed,
    and an older regression is old news)."""
    if not points or points[-1].get("avg") is None: return None
    before = [p for p in points[:-1] if p.get("avg") is not None][-window:]
    if len(before) < minimum: return None
    base = sum(p["avg"] for p in before) / len(before)
    if base <= 0: return None
    last = points[-1]
    return {"build": last.get("number"), "now": last["avg"], "base": round(base, 1), "pct": round((last["avg"] - base) / base * 100, 1), "over": len(before)}


# ---- pipeline freshness -----------------------------------------------------------------------------------------------
def _minutes(at, now):
    try: t = datetime.fromisoformat(str(at).replace("Z", "+00:00"))
    except ValueError: return None
    if t.tzinfo is None: t = t.replace(tzinfo=timezone.utc)
    return max(0, round((now - t).total_seconds() / 60))


def pipeline_state(build_at, has_check, has_snapshot, now, grace_min=30):
    """none | fresh | arriving | stale. build_at = when the newest build row arrived (None = no build yet); has_check /
    has_snapshot = does the NEWEST build have its check run / map snapshot. The pipeline sends both by itself after every build,
    so a build that stays without them past the grace window means the pipeline went blind, and every page is showing an older build."""
    if build_at is None: return {"state": "none", "missing": [], "minutes": None}
    missing = ([] if has_check else ["check run"]) + ([] if has_snapshot else ["map snapshot"])
    minutes = _minutes(build_at, now)
    if not missing: return {"state": "fresh", "missing": [], "minutes": minutes}
    return {"state": "arriving" if minutes is not None and minutes < grace_min else "stale", "missing": missing, "minutes": minutes}


# ---- API health -------------------------------------------------------------------------------------------------------
def api_health(rows, top=5, min_calls=3):
    """rows = one per door over a window: {"door", "calls", "errors", "failed", "limited", "avg_ms"}. errors = answers of 400 and
    above except 429; failed = the 5xx among them; limited = 429. Returns totals, the error rate and the doors worth a look."""
    total = lambda k: sum(int(r.get(k) or 0) for r in rows)
    calls, errors = total("calls"), total("errors")
    return {"calls": calls, "errors": errors, "failed": total("failed"), "limited": total("limited"),
            "rate": round(errors / calls * 100, 1) if calls else None,
            "slowest": sorted((r for r in rows if r["calls"] >= min_calls and r.get("avg_ms") is not None), key=lambda r: (-r["avg_ms"], r["door"]))[:top],
            "noisiest": sorted((r for r in rows if r.get("errors")), key=lambda r: (-r["errors"], r["door"]))[:top]}


# ---- alerts -----------------------------------------------------------------------------------------------------------
def alerts_of(points, pipeline, api=None, live=None, rules=None):
    """The rule set, evaluated when a page loads (no background job needed). Order = how much it blocks: a switch somebody left
    on, a blind pipeline, failing builds, speed, the API. Each alert: {"key", "level": warn|crit, "title", "detail"}."""
    r = rules or DEFAULT_RULES; out = []
    if live and live.get("kill"):
        out.append({"key": "kill_switch_on", "level": "crit", "title": "The kill switch is on", "detail": "Nobody can start a new session until it is turned off."})
    if live and live.get("maintenance"):
        out.append({"key": "maintenance_on", "level": "warn", "title": "Maintenance mode is on", "detail": "Game clients are told the game is down. Switch it off, or let its window end."})
    if pipeline["state"] == "stale":
        out.append({"key": "pipeline_stale", "level": "warn", "title": "The newest build arrived without its " + " and ".join(pipeline["missing"]),
                    "detail": "The pipeline sends both by itself at the end of every build. Until they arrive, every page is looking at an older build."})
    t = trend_of(points)
    if t["fail_streak"] >= r["fail_streak"]:
        out.append({"key": "builds_failing", "level": "crit" if t["fail_streak"] >= r["fail_streak"] * 2 else "warn", "title": f"{t['fail_streak']} builds failed in a row",
                    "detail": f"The rule is {r['fail_streak']} or more."})
    g = frame_regression(points, r["frame_window"])
    if g and g["pct"] > r["frame_regress_pct"]:
        out.append({"key": "frame_regressed", "level": "crit" if g["pct"] > r["frame_regress_pct"] * 2 else "warn", "title": f"Frame time is {round(g['pct'])}% slower in the newest build",
                    "detail": f"Core views average {g['now']:.1f} ms against {g['base']:.1f} ms over the {g['over']} timed builds before it (the rule is more than {r['frame_regress_pct']}%)."})
    if api and api["calls"] >= r["api_min_calls"] and api["rate"] is not None and api["rate"] > r["api_error_pct"]:
        out.append({"key": "api_errors", "level": "crit" if api["rate"] > r["api_error_pct"] * 3 else "warn", "title": f"{api['rate']}% of API calls answered an error",
                    "detail": f"{api['errors']} of {api['calls']} calls ({api['failed']} were server errors). The rule is more than {r['api_error_pct']}% over at least {r['api_min_calls']} calls."})
    return out


def status_line(alerts, pipeline):
    """One line for the overview: ("ok" | "warn" | "crit" | "idle", text)."""
    if alerts:
        tone = "crit" if any(a["level"] == "crit" for a in alerts) else "warn"
        return tone, alerts[0]["title"] if len(alerts) == 1 else f"{len(alerts)} things need you: {alerts[0]['title']}"
    if pipeline["state"] == "none": return "idle", "No build has arrived yet"
    if pipeline["state"] == "arriving": return "idle", "The newest build's " + " and ".join(pipeline["missing"]) + " still arriving"
    return "ok", "All clear: builds, pipeline and API are inside their rules"


# ---- retention --------------------------------------------------------------------------------------------------------
def prune_plan(runs, keep=KEEP_DEFAULT):
    """Which staged run folders may move to the trash. runs = [{"id", "group", "at", "dir"}] where group is what a "newest N"
    is counted over (a game's check runs; one map's snapshots) and dir is the run's own folder, relative to the data folder.
    Per group the newest `keep` runs stay. An older run's folder moves ONLY when no run that stays has pictures in it, under it or
    above it. Returns {"keep", "moves": [{"id", "dir"}], "kept", "skipped": [{"id", "why"}]}. Nothing is deleted: see trash_path."""
    def norm(d):
        parts = [p for p in str(d or "").split("/") if p and p != "."]
        return None if not parts or ".." in parts or str(d).startswith("/") else "/".join(parts)
    overlaps = lambda a, b: a == b or a.startswith(b + "/") or b.startswith(a + "/")
    groups = {}
    for r in runs: groups.setdefault(r["group"], []).append(r)
    old, kept = [], 0
    for g in groups.values():
        g = sorted(g, key=lambda r: (r["at"], r["id"]), reverse=True)
        kept += min(keep, len(g)); old += g[keep:]
    old_ids = {r["id"] for r in old}
    protected = [d for d in (norm(r["dir"]) for r in runs if r["id"] not in old_ids) if d]
    moves, skipped = [], []
    for r in sorted(old, key=lambda r: str(r["dir"])):
        d = norm(r["dir"])
        if d is None or d.count("/") < 1: skipped.append({"id": r["id"], "why": "its pictures are not in a run folder of their own"}); continue
        if any(overlaps(d, p) for p in protected): skipped.append({"id": r["id"], "why": "a run that stays shares its folder"}); continue
        if any(overlaps(d, m["dir"]) for m in moves): continue
        moves.append({"id": r["id"], "dir": d})
    return {"keep": keep, "moves": moves, "kept": kept, "skipped": skipped}


def trash_path(stamp, rel):
    """Where a pruned folder goes, relative to the data folder: trash/<UTC stamp>/<the same relative path>. Restoring = moving it back."""
    return f"trash/{stamp}/{rel}"
