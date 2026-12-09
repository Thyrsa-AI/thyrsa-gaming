"""Assets and world rules: the asset catalogue a pipeline pushes in bulk, and one map snapshot per map per build.

A catalogue entry:  {"id": "env/rock-arch-a", "type": "model", "name": "Rock arch A", "path": "Assets/.../rock_arch_a.fbx",
                     "tags": ["canyon"], "collection": "Canyon / arches", "source": "own", "licence": "own work",
                     "sha256": "<64 hex>", "size": 482133, "tris": 3820, "version": "3",
                     "used_in": [{"map": "canyon", "place": "bridge", "role": "landmark", "count": 2}]}
A map snapshot:     {"map_key": "canyon", "build": "0.4.2", "bounds": {"min": [x, y], "max": [x, y]},
                     "places": [{"key": "bridge", "name": "Rope bridge", "x": 0, "y": 320, "shape": "circle", "r": 30}],
                     "cams": [{"file": "c01-overview-approach.png", "pos": [x, y, z], "fwd": [x, y, z], "fov": 60}],
                     "images": [{"name": "c01-overview-approach.png", "role": "shot"}]}
Coordinates: one flat "map frame" per map, chosen by the game: x east, y north on the plan, z height, one unit throughout.
Docs: docs/studio/assets-and-world.md.
"""
import math, re

TYPES = ("model", "texture", "audio", "animation", "concept", "generation", "map", "material", "scene", "data", "doc", "code", "other")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_./@-]{0,119}$")
MAP_RE = re.compile(r"^[a-z0-9][a-z0-9/_-]{0,79}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_BATCH, MAX_VERSIONS = 500, 40
_EXT = {"model": "fbx obj glb gltf blend dae prefab", "texture": "png jpg jpeg webp tga dds exr psd bmp tif tiff hdr", "audio": "wav ogg mp3 flac",
        "animation": "anim controller", "material": "mat shader shadergraph", "scene": "unity umap tscn", "data": "json bytes asset csv yaml xml",
        "doc": "txt md pdf", "code": "cs cpp h gd py js ts lua"}


def type_of_path(path):
    """The catalogue type for a file, from its extension: "rock.fbx" -> "model"; unknown -> "other"."""
    ext = path.rsplit(".", 1)[-1].lower() if "." in path else ""
    return next((t for t, exts in _EXT.items() if ext in exts.split()), "other")


def clean_tags(raw, limit=40):
    """Tags as typed ("canyon, arch,  stone ") or as a list -> a clean list without repeats (case kept, compared without it)."""
    out, seen = [], set()
    for t in (raw.split(",") if isinstance(raw, str) else raw or []):
        s = re.sub(r"[\x00-\x1f,]+", " ", str(t)).strip()[:40]
        if s and s.lower() not in seen: seen.add(s.lower()); out.append(s)
    return out[:limit]


def merge_tags(pipeline_tags, owner_tags):
    """The pipeline's tags and the owner's as one list. They are STORED apart: a push never touches what the owner added by hand."""
    return clean_tags(list(pipeline_tags or []) + list(owner_tags or []), 80)


def validate_catalog(assets):
    """Return a list of problems (empty = the batch may be stored)."""
    if not isinstance(assets, list) or not 1 <= len(assets) <= MAX_BATCH: return [f"send 1 to {MAX_BATCH} assets per call"]
    bad, seen = [], set()
    for a in assets:
        i = str(a.get("id", "")) if isinstance(a, dict) else ""
        if not ID_RE.match(i): bad.append(f"id {i!r}: your own stable id (letters, numbers and _ . / @ -)"); continue
        if i in seen: bad.append(f"two assets share the id {i}")
        seen.add(i)
        if a.get("type") not in TYPES: bad.append(f"{i}: type is one of {', '.join(TYPES)}")
        if not str(a.get("name", "")).strip(): bad.append(f"{i}: name is needed")
        if a.get("sha256") is not None and not SHA_RE.match(str(a["sha256"])): bad.append(f"{i}: sha256 is 64 lower-case hex characters")
        for u in a.get("used_in") or []:
            if not isinstance(u, dict) or not MAP_RE.match(str(u.get("map", ""))): bad.append(f"{i}: used_in needs a map key")
    return bad


def next_versions(old, incoming, cap=MAX_VERSIONS):
    """The version history after a push. old = the stored entry (None = new) with "sha256", "version", "size", "at", "versions".
    When the content hash changed (or, without hashes, the version label), the stored state joins the history. Newest last."""
    if not old: return []
    history = list(old.get("versions") or [])
    if old.get("sha256") and incoming.get("sha256"): changed = old["sha256"] != incoming["sha256"]
    else: changed = bool(old.get("version")) and bool(incoming.get("version")) and old["version"] != incoming["version"]
    if changed: history.append({k: old.get(k) for k in ("version", "sha256", "size", "at")})
    return history[-cap:]


def dup_reason(a, b):
    """Why two entries are listed as duplicates: "same content" (same hash), "same name and size", or None."""
    if a.get("sha256") and a.get("sha256") == b.get("sha256"): return "same content"
    if a.get("size") and a.get("size") == b.get("size") and str(a.get("name", "")).strip().lower() == str(b.get("name", "")).strip().lower(): return "same name and size"
    return None


def duplicates(assets):
    """Groups of entries that hold the same content: [[id, id, ...]], each group sorted, biggest group first."""
    by = {}
    for a in assets:
        if a.get("sha256"): by.setdefault(a["sha256"], []).append(a["id"])
    return sorted((sorted(g) for g in by.values() if len(g) > 1), key=lambda g: (-len(g), g))


def where_used(assets):
    """{map key: [{"id", "place", "role", "count"}]} from every entry's used_in: the reverse index a map page reads."""
    out = {}
    for a in assets:
        for u in a.get("used_in") or []:
            out.setdefault(u["map"], []).append({"id": a["id"], "place": u.get("place"), "role": u.get("role"), "count": u.get("count", 1)})
    return out


# ---- map snapshots ----------------------------------------------------------------------------------------------------
def validate_snapshot(s):
    """Return a list of problems (empty = the snapshot may be stored)."""
    if not isinstance(s, dict): return ["a snapshot is a JSON object"]
    bad = []
    if not MAP_RE.match(str(s.get("map_key", ""))): bad.append("map_key: a map key of this game, e.g. canyon or desert/oasis")
    b = s.get("bounds") or {}
    try:
        if not (b["max"][0] > b["min"][0] and b["max"][1] > b["min"][1]): bad.append("bounds: max must be above min")
    except (KeyError, IndexError, TypeError): bad.append("bounds: {min: [x, y], max: [x, y]} in the map frame")
    names = [str(i.get("name", "")) for i in s.get("images") or []]
    if len(set(names)) != len(names): bad.append("image names must be unique")
    for c in s.get("cams") or []:
        if c.get("file") not in names: bad.append(f"camera {c.get('file')} has no image")
    keys = [p.get("key") for p in s.get("places") or []]
    if len(set(keys)) != len(keys) or not all(keys): bad.append("every place needs its own stable key")
    return bad


def snapshot_ref(s):
    """The id a snapshot is stored under; sending the same one again replaces it. Default: <map_key>@<build>."""
    return str(s.get("source_ref") or f"{s['map_key']}@{s.get('build') or 'latest'}")[:120]


def diff_snapshots(prev, cur, tol=1.0):
    """What changed between the previous snapshot of a map and this one. Places are matched by key; moved = the pin or the radius
    is off by more than `tol` units. {"added", "moved", "removed", "cams_added", "cams_removed"}; all empty when prev is None."""
    if not prev: return {"added": [], "moved": [], "removed": [], "cams_added": [], "cams_removed": []}
    old = {p["key"]: p for p in prev.get("places") or []}; now = {p["key"] for p in cur.get("places") or []}
    added, moved = [], []
    for p in cur.get("places") or []:
        o = old.get(p["key"])
        if o is None: added.append(p["key"])
        elif math.hypot(o["x"] - p["x"], o["y"] - p["y"]) > tol or abs((o.get("r") or 0) - (p.get("r") or 0)) > tol: moved.append(p["key"])
    oc, nc = [c["file"] for c in prev.get("cams") or []], [c["file"] for c in cur.get("cams") or []]
    return {"added": added, "moved": moved, "removed": [k for k in old if k not in now],
            "cams_added": [f for f in nc if f not in oc], "cams_removed": [f for f in oc if f not in nc]}
