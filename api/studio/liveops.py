"""Live ops rules: what a running game asks its backend, decided without a database or a clock of its own.

A config key is a dict:  {"key": "shop.enabled", "type": "bool" | "number" | "string" | "json", "value": <default>,
                          "overrides": [{"env": "staging", "min_build": "1.2.0", "max_build": "1.4.0", "value": ...}],
                          "rollout": None | 0..100, "archived": False}
A caller is a dict:      {"env": "production" | None, "build": "1.4.0" | None, "subject": "<player or install id>" | None}
Docs: docs/studio/live-ops.md.
"""
import hashlib, json, re
from datetime import datetime, timezone

POLL_SECONDS = 60
KEY_RE = re.compile(r"^[a-z][a-z0-9_.-]{0,63}$")
TYPES = ("bool", "number", "string", "json")
KILL_DOORS = ("auth_device", "auth_email_register", "auth_email_login")   # the doors that START a session
KILL_DEFAULT = "The game is not accepting new sessions right now."
MAINTENANCE_DEFAULT = "The game is down for maintenance."
EMPTY_STATE = {"maintenance_on": False, "maintenance_message": "", "maintenance_allow": [], "maintenance_starts_at": None,
               "maintenance_ends_at": None, "kill_on": False, "kill_message": "", "min_build": None, "recommended_build": None,
               "update_url": None}


# ---- build versions ---------------------------------------------------------------------------------------------------
def parse_build(v):
    """The numeric parts of a build version, or None: "1.20.3" -> [1, 20, 3]; 512 -> [512]; "v2.0.1-beta+7" -> [2, 0, 1]."""
    if isinstance(v, bool) or not isinstance(v, (str, int)):
        return None
    m = re.match(r"^[vV]?(\d{1,9}(?:\.\d{1,9}){0,5})(?!\d)", str(v).strip())
    return [int(x) for x in m.group(1).split(".")] if m else None


def compare_builds(a, b):
    """-1, 0 or 1; None when either side is not a version. Missing parts count as 0, so "1.2" equals "1.2.0"."""
    x, y = parse_build(a), parse_build(b)
    if x is None or y is None:
        return None
    n = max(len(x), len(y)); x += [0] * (n - len(x)); y += [0] * (n - len(y))
    return (x > y) - (x < y)


def version_status(min_build, recommended_build, build):
    """ok | update_recommended | update_required | unknown. A build we cannot read is "unknown": nobody is locked out by a typo."""
    if not min_build and not recommended_build:
        return "ok"
    if parse_build(build) is None:
        return "unknown"
    if min_build and compare_builds(build, min_build) == -1:
        return "update_required"
    if recommended_build and compare_builds(build, recommended_build) == -1:
        return "update_recommended"
    return "ok"


# ---- config + flags ---------------------------------------------------------------------------------------------------
def clean_value(typ, raw):
    """(True, value) or (False, why). Numbers may arrive as numeric text from a form; a json value is any JSON but null."""
    if typ == "bool":
        if isinstance(raw, bool): return True, raw
        if raw in ("true", "false"): return True, raw == "true"
        return False, "a flag is true or false"
    if typ == "number":
        if isinstance(raw, (int, float)) and not isinstance(raw, bool): return True, raw
        if isinstance(raw, str) and re.match(r"^-?\d+(\.\d+)?$", raw.strip()): return True, float(raw) if "." in raw else int(raw)
        return False, "a number is needed"
    if typ == "string":
        return (True, raw) if isinstance(raw, str) and len(raw) <= 2000 and "\x00" not in raw else (False, "text of at most 2000 characters is needed")
    if typ == "json":
        if raw is None: return False, "a JSON value is needed"
        try: text = json.dumps(raw)
        except (TypeError, ValueError): return False, "the value must be plain JSON"
        return (True, raw) if len(text) <= 16000 else (False, "a JSON value is at most 16000 characters")
    return False, "type is one of " + ", ".join(TYPES)


def clean_key(raw):
    """One whole key as an owner or a pipeline sends it: (True, key dict) or (False, why)."""
    raw = raw if isinstance(raw, dict) else {}
    key, typ = str(raw.get("key", "")).strip(), raw.get("type")
    if not KEY_RE.match(key): return False, "key: a lower-case letter, then letters, numbers and . _ - (e.g. shop.enabled)"
    ok, value = clean_value(typ, raw.get("value"))
    if not ok: return False, "value: " + value
    overrides = []
    for i, o in enumerate(raw.get("overrides") or [], 1):
        if not isinstance(o, dict): return False, f"override {i}: must be an object"
        env, lo, hi = o.get("env") or None, o.get("min_build") or None, o.get("max_build") or None
        if not (env or lo or hi): return False, f"override {i}: give it an environment or a build range (otherwise change the default)"
        if (lo and parse_build(lo) is None) or (hi and parse_build(hi) is None): return False, f"override {i}: a build bound must be a version such as 1.4.0"
        if lo and hi and compare_builds(lo, hi) == 1: return False, f"override {i}: the lower build is above the upper build"
        ok, v = clean_value(typ, o.get("value"))
        if not ok: return False, f"override {i}: {v}"
        cond = {k: x for k, x in (("env", env), ("min_build", lo), ("max_build", hi)) if x}
        cond["value"] = v; overrides.append(cond)
    rollout = raw.get("rollout")
    if rollout in ("", None): rollout = None
    elif typ != "bool": return False, "rollout: only a flag can be rolled out to a share of players"
    elif isinstance(rollout, bool) or not isinstance(rollout, int) or not 0 <= rollout <= 100: return False, "rollout: a whole number from 0 to 100"
    elif rollout == 100: rollout = None
    return True, {"key": key, "type": typ, "description": str(raw.get("description", ""))[:300], "value": value, "overrides": overrides,
                  "rollout": rollout, "archived": bool(raw.get("archived", False))}


def bucket_of(key, subject):
    """0..9999 for one (key, player). The same player always lands in the same bucket for a key, and a different key shuffles
    everyone again, so the first 10% of one flag are not the first 10% of every flag. FNV-1a (32 bit) over the UTF-8 bytes of
    key + 0x01 + subject, then a 32-bit avalanche so near-identical ids spread out. Not a secret."""
    h = 0x811C9DC5
    for b in (key + "\x01" + subject).encode("utf-8"):
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    h ^= h >> 16; h = (h * 0x85EBCA6B) & 0xFFFFFFFF; h ^= h >> 13; h = (h * 0xC2B2AE35) & 0xFFFFFFFF; h ^= h >> 16
    return h % 10000


def in_rollout(key, subject, pct):
    """Is this player inside a rollout of pct percent? A caller with no id is inside nothing but a 100% rollout."""
    return pct >= 100 or (pct > 0 and bool(subject) and bucket_of(key, subject) < pct * 100)


def override_matches(o, env, build):
    """Every condition the override has must hold. A build condition never matches a caller without a readable build."""
    if o.get("env") and o["env"] != env: return False
    if o.get("min_build") and compare_builds(build, o["min_build"]) not in (0, 1): return False
    if o.get("max_build") and compare_builds(build, o["max_build"]) not in (0, -1): return False
    return True


def resolve_key(k, caller):
    """(value, source) for one caller: the FIRST matching override, else the default; a true flag with a rollout is then true
    only for the players inside it. source = "default" | "override" | "rollout" (the rollout turned it off for this caller)."""
    hit = next((o for o in k.get("overrides") or [] if override_matches(o, caller.get("env"), caller.get("build"))), None)
    value = hit["value"] if hit else k["value"]
    if k["type"] == "bool" and value is True and k.get("rollout") is not None and not in_rollout(k["key"], caller.get("subject"), k["rollout"]):
        return False, "rollout"
    return value, "override" if hit else "default"


def resolve_all(keys, caller):
    """Every live key for one caller: bools under flags, the rest under config. Archived keys are never served. Sorted by key."""
    flags, config = {}, {}
    for k in sorted(keys, key=lambda k: k["key"]):
        if k.get("archived"): continue
        v = resolve_key(k, caller)[0]
        if k["type"] == "bool": flags[k["key"]] = v is True
        else: config[k["key"]] = v
    return flags, config


# ---- maintenance, kill switch -----------------------------------------------------------------------------------------
def _t(at):
    if not at: return None
    try: return datetime.fromisoformat(str(at).replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError: return None


def maintenance_phase(state, now):
    """off | active | scheduled | over. The switch must be on; with a window it is active only inside it."""
    if not state.get("maintenance_on"): return "off"
    start, end = _t(state.get("maintenance_starts_at")), _t(state.get("maintenance_ends_at"))
    if end and now >= end: return "over"
    if start and now < start: return "scheduled"
    return "active"


def maintenance_for(state, now, player_id=None):
    """What one caller is told. A player on the allow-list gets active=False, allowed=True; a coming window is announced."""
    phase = maintenance_phase(state, now)
    allowed = phase == "active" and bool(player_id) and player_id in (state.get("maintenance_allow") or [])
    show = phase in ("active", "scheduled")
    return {"active": phase == "active" and not allowed, "allowed": allowed, "scheduled": phase == "scheduled",
            "message": (state.get("maintenance_message") or MAINTENANCE_DEFAULT) if show else "",
            "starts_at": state.get("maintenance_starts_at") if show else None, "ends_at": state.get("maintenance_ends_at") if show else None}


def kill_refusal(state, door):
    """The refusal a sign-in door answers while the kill switch is on, or None. A signed-in player keeps the session they have
    (and may refresh it), so nobody loses a save in flight; the game reads kill_switch.active from the config call and stops."""
    if state.get("kill_on") and door in KILL_DOORS:
        return {"status": 503, "code": "kill_switch", "error": state.get("kill_message") or KILL_DEFAULT}
    return None


# ---- announcements ----------------------------------------------------------------------------------------------------
_SEV = {"critical": 0, "warning": 1, "info": 2}


def announcement_phase(a, now):
    end, start = _t(a.get("ends_at")), _t(a.get("starts_at"))
    if a.get("ended_at") or (end and now >= end): return "ended"
    return "scheduled" if start and now < start else "live"


def announcements_for(anns, now, build):
    """The announcements one build sees now: live ones whose build range holds it, the most severe first, then the newest. Max 20."""
    live = [a for a in anns if announcement_phase(a, now) == "live" and override_matches(a, None, build)]
    live.sort(key=lambda a: a.get("starts_at") or "", reverse=True)          # newest first ...
    live.sort(key=lambda a: _SEV.get(a.get("severity", "info"), 2))           # ... inside each severity (sort is stable)
    return [{k: a.get(k) for k in ("id", "title", "body", "severity", "starts_at", "ends_at")} for a in live[:20]]


# ---- change history ---------------------------------------------------------------------------------------------------
def canonical(v):
    """JSON text with every object's keys sorted, so two values that differ only in key order are the same text. Databases hand
    JSON objects back with their keys re-ordered; without this, saving the same value twice looks like a change."""
    return json.dumps(v, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def same(a, b):
    return canonical(a) == canonical(b)


def revert_plan(change):
    """What reverting ONE change does: it puts back that change's `before`. A change that created a key is undone by archiving it.
    change = {"area": "config" | "state", "target": "<key>" | "", "before": dict | None}."""
    if change.get("area") == "config":
        return {"how": "restore", "target": change["target"], "to": change["before"]} if change.get("before") else {"how": "archive", "target": change["target"], "to": None}
    if change.get("area") == "state" and change.get("before"):
        return {"how": "restore", "target": "", "to": change["before"]}
    return None


# ---- the one answer a game client reads -------------------------------------------------------------------------------
def client_answer(game, state, keys, anns, caller, now, player_id=None):
    """Everything a client needs, resolved for THIS caller. It carries no clock value of its own, so two calls against the same
    state give the same text and the same ETag. The allow-list and other players' ids are never in it."""
    state = {**EMPTY_STATE, **(state or {})}
    flags, config = resolve_all(keys, caller)
    m = maintenance_for(state, now, player_id)
    return {"game": game, "build": caller.get("build"), "env": caller.get("env"),
            "version": {"status": version_status(state["min_build"], state["recommended_build"], caller.get("build")),
                        "min": state["min_build"], "recommended": state["recommended_build"], "update_url": state["update_url"]},
            "maintenance": m,
            "kill_switch": {"active": bool(state["kill_on"]), "message": (state["kill_message"] or KILL_DEFAULT) if state["kill_on"] else ""},
            "flags": flags, "config": config, "announcements": announcements_for(anns, now, caller.get("build")),
            "poll_seconds": POLL_SECONDS}


def etag_of(answer):
    """A strong ETag over the canonical text of the answer."""
    return '"' + hashlib.sha256(canonical(answer).encode("utf-8")).hexdigest()[:32] + '"'


def etag_matches(header, etag):
    """Does an If-None-Match header name this ETag? Handles a list, the weak prefix and "*"."""
    if not header: return False
    bare = lambda s: s.strip()[2:] if s.strip().startswith("W/") else s.strip()
    return any(x.strip() == "*" or bare(x) == bare(etag) for x in header.split(","))
