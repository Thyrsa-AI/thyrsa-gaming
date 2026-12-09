#!/usr/bin/env python3
"""studio_push.py - send what a build produced to your studio backend. Each kind has two halves:

  build   an ADAPTER that turns files on disk into the contract JSON (yours will differ per game; these read this kit's own
          layouts: a CheckShots run folder, an asset folder with <name>_info.json files)
  send    the generic SENDER: checks the basics, then POSTs the JSON to a base URL with a key from the environment

  studio_push.py build-row   --build ID [--number N] [--version V] [--result TEXT]        the build row (send it first)
  studio_push.py checks      RUN_DIR --build ID [--result PASS|FAIL|PARTIAL] [--out FILE]  a check run from a CheckShots folder
  studio_push.py assets      ASSET_DIR [--prefix env] [--out FILE]                         an asset catalogue (sha256, size, _info.json)
  studio_push.py snapshot    FILE.json [--build ID]                                        a map snapshot your game wrote
  studio_push.py send        checks|assets|snapshot FILE.json                              send a JSON made earlier with --out
Add --dry-run to any of them: everything is built and checked, the request is printed (never the key), nothing is sent.

  THYRSA_STUDIO_URL   e.g. http://localhost:8788     (api/studio_server.py, or your own server with the same doors)
  THYRSA_STUDIO_KEY   the pipeline's secret key; read from the environment only, never printed, never written to a file

Exit 0 = sent (or dry run), 1 = refused or unreachable, 2 = bad input. In a build script call it NON-FATALLY: a studio that is
down must never fail a build (see tools/studio_after_build.sh). Safe to re-run: the same id replaces the same row.
"""
import argparse, hashlib, ipaddress, json, os, sys, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "api"))
from studio import assets as A, checks as C

DOORS = {"build-row": "/v1/studio/builds", "checks": "/v1/studio/builds/checks", "assets": "/v1/studio/assets/catalog", "snapshot": "/v1/studio/maps/snapshot"}
PICS = (".png", ".jpg", ".jpeg", ".webp")


def is_local(host):
    """localhost or a loopback address: the only place a key may travel over plain http."""
    if host == "localhost": return True
    try: return ipaddress.ip_address(host or "").is_loopback
    except ValueError: return False


def load_json(path):
    with open(path, encoding="utf-8") as f: return json.load(f)


# ---- adapters ---------------------------------------------------------------------------------------------------------
def checks_from_run(run_dir, build, result=None):
    """A CheckShots run folder -> a check run. Reads shot_plan.json when the run used a shot plan (set, area, frame time per view);
    otherwise every picture in the folder is a core view. Sheets come from RUN_DIR/sheets (tools/shot_sheets.py)."""
    name = os.path.basename(os.path.normpath(run_dir)); shots = []
    plan = os.path.join(run_dir, "shot_plan.json")
    if os.path.exists(plan):
        for s in load_json(plan).get("shots", []):
            shot = {"name": s["file"], "set": s.get("set") or "core", "area": s.get("area") or None, "role": "overview" if s.get("area") == "overview" else "view"}
            if isinstance(s.get("ms"), (int, float)) and s["ms"] > 0: shot["ms"] = s["ms"]
            shots.append(shot)
    else:
        shots = [{"name": f, "set": "core", "role": "view"} for f in sorted(os.listdir(run_dir)) if f.lower().endswith(PICS) and not f.startswith("frame_")]
    sheets_dir = os.path.join(run_dir, "sheets")
    sheets = [{"name": f} for f in sorted(os.listdir(sheets_dir)) if f.lower().endswith(PICS)] if os.path.isdir(sheets_dir) else []
    errors = []
    log = os.path.join(run_dir, "errors.txt")
    if os.path.exists(log):
        with open(log, encoding="utf-8", errors="replace") as f: errors = [l.strip()[:2000] for l in f if l.strip()][:C.MAX_ERRORS]
    run = {"id": f"{name}@{build}"[:120], "build": build, "runner": "checkshots", "shots": shots, "sheets": sheets, "errors": errors}
    if result: run["result"] = result
    elif errors: run["result"] = "FAIL"
    film = next((f for f in ("day.mp4", "day.webm") if os.path.exists(os.path.join(run_dir, f))), None)
    if film: run["timelapse"] = {"name": film}
    return run


def catalogue_from_dir(root, prefix=""):
    """An asset folder -> catalogue entries: one per file, id = its relative path, with sha256 and size. A sibling <stem>_info.json
    (docs/05-assets.md) supplies source, licence, tris, tags and used_in. Files without a known type are skipped."""
    out = []
    for d, _, files in sorted(os.walk(root)):
        for f in sorted(files):
            if f.endswith("_info.json") or f.endswith(".meta"): continue
            p = os.path.join(d, f); rel = os.path.relpath(p, root).replace(os.sep, "/"); typ = A.type_of_path(f)
            if typ in ("other", "doc", "code"): continue
            h = hashlib.sha256()
            with open(p, "rb") as fh:
                for chunk in iter(lambda: fh.read(1 << 20), b""): h.update(chunk)
            stem = os.path.splitext(f)[0]; info = {}
            ip = os.path.join(d, stem + "_info.json")
            if os.path.exists(ip):
                try: info = load_json(ip)
                except (OSError, ValueError): info = {}
            e = {"id": (prefix.strip("/") + "/" if prefix else "") + os.path.splitext(rel)[0] + ("" if typ == "model" else "." + f.rsplit(".", 1)[-1]),
                 "type": typ, "name": stem.replace("_", " "), "path": rel, "sha256": h.hexdigest(), "size": os.path.getsize(p),
                 "tags": A.clean_tags(info.get("tags")), "collection": os.path.dirname(rel) or None}
            for src, dst in (("source", "source"), ("license", "licence"), ("licence", "licence"), ("tris", "tris"), ("used_in", "used_in")):
                if info.get(src) is not None: e[dst] = info[src]
            out.append({k: v for k, v in e.items() if v is not None})
    return {"assets": out}


# ---- sender -----------------------------------------------------------------------------------------------------------
def problems(kind, body):
    if kind == "checks": return C.validate(body)
    if kind == "assets": return A.validate_catalog(body.get("assets"))
    if kind == "snapshot": return A.validate_snapshot(body)
    return [] if C.REF_RE.match(str(body.get("id", ""))) else ["--build: a stable id (letters, numbers and _ . : / @ -)"]


def send(kind, body, dry=False):
    """Check, then POST. Returns the exit code. Assets go in batches of 500."""
    bad = problems(kind, body)
    if bad:
        print(f"studio_push: {kind} not sent, {len(bad)} problem(s): " + "; ".join(bad[:5])); return 2
    base, key = os.environ.get("THYRSA_STUDIO_URL", "").rstrip("/"), os.environ.get("THYRSA_STUDIO_KEY", "")
    batches = [body] if kind != "assets" else [{"assets": body["assets"][i:i + A.MAX_BATCH]} for i in range(0, len(body["assets"]), A.MAX_BATCH)]
    what = {"checks": lambda: f"{len(body['shots'])} shots, {len(body['sheets'])} sheets, {len(body['errors'])} errors",
            "assets": lambda: f"{len(body['assets'])} assets in {len(batches)} call(s)", "snapshot": lambda: f"map {body['map_key']}, {len(body.get('places') or [])} places, {len(body.get('cams') or [])} cameras",
            "build-row": lambda: f"build {body['id']}"}[kind]()
    if dry:
        print(f"studio_push: DRY RUN {kind}: {what} -> POST {base or '<THYRSA_STUDIO_URL not set>'}{DOORS[kind]} (key {'set' if key else 'NOT set'}); nothing sent"); return 0
    if not base or not key:
        print("studio_push: set THYRSA_STUDIO_URL and THYRSA_STUDIO_KEY (or use --dry-run)"); return 2
    u = urllib.parse.urlparse(base)
    if not (u.scheme == "https" or (u.scheme == "http" and is_local(u.hostname))):
        print("studio_push: refusing to send the key over plain http to a non-local host; use https or localhost"); return 2
    for b in batches:
        req = urllib.request.Request(base + DOORS[kind], data=json.dumps(b).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": "Bearer " + key, "User-Agent": "thyrsa-studio-push/1"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r: answer = json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            try: why = json.loads(e.read() or b"{}").get("error", "")
            except ValueError: why = ""
            print(f"studio_push: {kind} REFUSED {e.code}: {str(why)[:200]}"); return 1
        except (urllib.error.URLError, OSError) as e:
            print(f"studio_push: {kind} not sent, studio unreachable: {str(getattr(e, 'reason', e))[:120]}"); return 1
    print(f"studio_push: {kind} sent: {what} ({json.dumps({k: v for k, v in answer.items() if k != 'ok'})[:160]})"); return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Send a build row, a check run, an asset catalogue or a map snapshot to the studio backend.")
    ap.add_argument("kind", choices=["build-row", "checks", "assets", "snapshot", "send"]); ap.add_argument("args", nargs="*")
    ap.add_argument("--build"); ap.add_argument("--number", type=int); ap.add_argument("--version"); ap.add_argument("--result")
    ap.add_argument("--prefix", default=""); ap.add_argument("--out"); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv); kind = a.kind
    try:
        if kind == "send":
            kind = a.args[0]; body = load_json(a.args[1])
        elif kind == "build-row":
            body = {k: v for k, v in (("id", a.build), ("number", a.number), ("version", a.version), ("result", a.result)) if v is not None}
        elif kind == "checks": body = checks_from_run(a.args[0], a.build or "", a.result)
        elif kind == "assets": body = catalogue_from_dir(a.args[0], a.prefix)
        else:
            body = load_json(a.args[0])
            if a.build: body["build"] = a.build
    except (IndexError, KeyError, OSError, ValueError) as e:
        print(f"studio_push: bad input: {e}"); return 2
    if kind not in DOORS: print(f"studio_push: unknown kind {kind}"); return 2
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f: json.dump(body, f, indent=1)
        print(f"studio_push: wrote {a.out}"); return 0
    return send(kind, body, a.dry_run)


if __name__ == "__main__":
    sys.exit(main())
