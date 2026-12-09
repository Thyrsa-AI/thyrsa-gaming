"""Thyrsa Gaming studio reference server - the studio backend's contracts in one small file, for learning and for local tests.

Standard library + SQLite only. It is a REFERENCE, not a hosted service: one game, one studio key, no rate limiter, no email
sign-in, no picture storage. The rules it applies live in api/studio/*.py; copy those into your own stack.

  export THYRSA_STUDIO_KEY=<long random string>     # secret: the build pipeline's key (Authorization: Bearer ...)
  export THYRSA_GAME_KEY=thp_<long random string>   # publishable: ships inside the game build (X-Game-Key: ...)
  python api/studio_server.py --game dune-runner [--db studio.db] [--port 8788]

Pipeline doors (studio key):
  POST /v1/studio/builds              {"id", "number"?, "version"?, "result"?}             a build row (send it first)
  POST /v1/studio/builds/checks       a check run (api/studio/checks.py)                   same id again = replace
  GET  /v1/studio/builds/compare?a=<build>&b=<build>                                       two builds by camera name
  POST /v1/studio/maps/snapshot       a map snapshot (api/studio/assets.py)                same map + build again = replace
  POST /v1/studio/assets/catalog      {"assets": [...]}                                    same id again = replace, old hash -> history
  GET  /v1/studio/assets/catalog?map=<key>&type=<type>
  GET  /v1/studio/monitor             build trend, pipeline freshness, API health, alerts
  GET  /v1/studio/live/config         every key as stored      POST {"keys": [...]}        change config and flags
  POST /v1/studio/live/state          {"maintenance_on", "kill_on", "min_build", ...}      maintenance, kill switch, version pins
  GET  /v1/studio/live/history        every change, newest first   POST /v1/studio/live/revert {"id": <change id>}
Player doors (game key; saves also need "Authorization: Bearer pst_..."):
  POST /player/v1/<game>/auth/device  {"device_id", "display_name"?}  ->  {"player", "session", "refresh", "expires_in"}
  GET  /player/v1/<game>/me           GET /player/v1/<game>/saves
  GET  /player/v1/<game>/saves/<slot> PUT {"revision", "data"}   (409 conflict names current_revision)
  GET  /player/v1/<game>/config?build=&env=&uid=   live ops in ONE call; send the ETag back as If-None-Match -> empty 304
Every answer is JSON: {"ok": true, ...} or {"ok": false, "code": "...", "error": "..."}. There is no DELETE door.
"""
import os, sys, json, hmac, time, sqlite3, argparse, uuid
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from studio import liveops, checks, monitor, players, assets

MAX_BODY = 2 * 1024 * 1024
SCHEMA = """
create table if not exists builds        (id text primary key, number integer, version text, result text, at text not null);
create table if not exists check_runs    (id text primary key, build_id text, result text, data text not null, at text not null);
create table if not exists map_snapshots (ref text primary key, map_key text not null, build_id text, data text not null, at text not null);
create table if not exists assets        (id text primary key, type text not null, name text not null, sha256 text, size integer, version text,
                                          data text not null, versions text not null default '[]', owner_tags text not null default '[]', at text not null);
create table if not exists live_keys     (key text primary key, data text not null);
create table if not exists live_state    (id integer primary key check (id = 1), data text not null);
create table if not exists live_changes  (id integer primary key autoincrement, area text not null, target text not null, before text, after text, at text not null);
create table if not exists players       (id text primary key, device_hash text unique, display_name text, created_at text not null, last_seen_at text);
create table if not exists sessions      (token_hash text primary key, refresh_hash text, player_id text not null, expires_at text not null);
create table if not exists saves         (player_id text not null, slot text not null, revision integer not null, data text not null, size_bytes integer, updated_at text not null,
                                          primary key (player_id, slot));
create table if not exists api_calls     (door text not null, status integer not null, ms real not null, at text not null);
"""


def now():
    return datetime.now(timezone.utc)


def iso(t=None):
    return (t or now()).strftime("%Y-%m-%dT%H:%M:%SZ")


class Refuse(Exception):
    def __init__(self, status, code, error, **extra):
        self.status, self.body = status, {"ok": False, "code": code, "error": error, **extra}


class Studio:
    """Everything the handler needs, so tests can start a server on any port with any keys."""
    def __init__(self, db, studio_key, game_key, game):
        self.db, self.studio_key, self.game_key, self.game = db, studio_key, game_key, game
        c = self.con(); c.executescript(SCHEMA); c.commit(); c.close()

    def con(self):
        c = sqlite3.connect(self.db, timeout=10); c.row_factory = sqlite3.Row
        return c

    # ---- pipeline doors -------------------------------------------------------------------------------------------
    def post_build(self, c, b):
        if not checks.REF_RE.match(str(b.get("id", ""))): raise Refuse(422, "invalid", "id: your own stable id for this build")
        c.execute("insert into builds (id, number, version, result, at) values (?, ?, ?, ?, ?) on conflict(id) do update set "
                  "number = excluded.number, version = excluded.version, result = excluded.result",
                  (b["id"], b.get("number"), b.get("version"), b.get("result"), iso()))
        return {"build": b["id"]}

    def post_checks(self, c, run):
        bad = checks.validate(run)
        if bad: raise Refuse(422, "invalid", "; ".join(bad[:5]))
        if run.get("build") and not c.execute("select 1 from builds where id = ?", (run["build"],)).fetchone():
            raise Refuse(422, "unknown_build", "send the build row first (POST /v1/studio/builds)")
        c.execute("insert or replace into check_runs (id, build_id, result, data, at) values (?, ?, ?, ?, ?)",
                  (run["id"], run.get("build"), run.get("result"), json.dumps(run), iso()))
        return {"check_run": run["id"], "shots": len(run["shots"]), "speed": checks.speed(run["shots"], core_only=True)}

    def shots_of(self, c, build):
        r = c.execute("select data from check_runs where build_id = ? order by at desc limit 1", (build,)).fetchone()
        if not r: raise Refuse(404, "no_check_run", f"build {build} has no check run")
        return json.loads(r["data"])["shots"]

    def compare(self, c, q):
        cmp = checks.compare_runs(self.shots_of(c, q.get("a", "")), self.shots_of(c, q.get("b", "")))
        for p in cmp["pairs"]: p["delta_text"] = checks.fmt_delta(p["delta"])
        return cmp

    def post_snapshot(self, c, s):
        bad = assets.validate_snapshot(s)
        if bad: raise Refuse(422, "invalid", "; ".join(bad[:5]))
        prev = c.execute("select data from map_snapshots where map_key = ? and ref != ? order by at desc limit 1", (s["map_key"], assets.snapshot_ref(s))).fetchone()
        c.execute("insert or replace into map_snapshots (ref, map_key, build_id, data, at) values (?, ?, ?, ?, ?)",
                  (assets.snapshot_ref(s), s["map_key"], s.get("build"), json.dumps(s), iso()))
        return {"snapshot": assets.snapshot_ref(s), "diff": assets.diff_snapshots(json.loads(prev["data"]) if prev else None, s)}

    def post_catalog(self, c, body):
        batch = body.get("assets")
        bad = assets.validate_catalog(batch)
        if bad: raise Refuse(422, "invalid", "; ".join(bad[:5]))
        new = changed = 0
        for a in batch:
            old = c.execute("select sha256, version, size, at, versions from assets where id = ?", (a["id"],)).fetchone()
            hist = assets.next_versions({**dict(old), "versions": json.loads(old["versions"])} if old else None, a)
            new += old is None; changed += bool(old) and len(hist) > len(json.loads(old["versions"]))
            a["tags"] = assets.clean_tags(a.get("tags"))
            c.execute("insert into assets (id, type, name, sha256, size, version, data, versions, at) values (?, ?, ?, ?, ?, ?, ?, ?, ?) on conflict(id) do update set "
                      "type = excluded.type, name = excluded.name, sha256 = excluded.sha256, size = excluded.size, version = excluded.version, data = excluded.data, "
                      "versions = excluded.versions, at = excluded.at",       # owner_tags is not in this list on purpose: a push never touches it
                      (a["id"], a["type"], a["name"], a.get("sha256"), a.get("size"), a.get("version"), json.dumps(a), json.dumps(hist), iso()))
        return {"stored": len(batch), "new": new, "new_versions": changed}

    def list_catalog(self, c, q):
        rows = [{**json.loads(r["data"]), "versions": json.loads(r["versions"]), "owner_tags": json.loads(r["owner_tags"])} for r in c.execute("select * from assets order by id")]
        if q.get("type"): rows = [a for a in rows if a["type"] == q["type"]]
        if q.get("map"): rows = [a for a in rows if any(u.get("map") == q["map"] for u in a.get("used_in") or [])]
        return {"assets": rows, "duplicates": assets.duplicates(rows)}

    def monitor(self, c):
        builds = [dict(r) for r in c.execute("select * from builds order by at desc, rowid desc limit 20")][::-1]      # oldest first
        points = []
        for b in builds:
            run = c.execute("select result, data from check_runs where build_id = ? order by at desc limit 1", (b["id"],)).fetchone()
            sp = checks.speed(json.loads(run["data"])["shots"], core_only=True) if run else {"avg": None}
            points.append({"id": b["id"], "number": b["number"], "verdict": checks.verdict(b["result"], run["result"] if run else None), "avg": sp["avg"], "checked": bool(run)})
        newest = builds[-1] if builds else None
        pipe = monitor.pipeline_state(newest["at"] if newest else None, bool(newest and points[-1]["checked"]),
                                      bool(newest and c.execute("select 1 from map_snapshots where build_id = ?", (newest["id"],)).fetchone()), now())
        since = iso(now() - timedelta(hours=24))
        api = monitor.api_health([dict(r) for r in c.execute(
            "select door, count(*) calls, sum(status >= 400 and status != 429) errors, sum(status >= 500) failed, sum(status = 429) limited, round(avg(ms), 1) avg_ms "
            "from api_calls where at >= ? group by door", (since,))])
        st = self.state(c)
        alerts = monitor.alerts_of(points, pipe, api, {"kill": st["kill_on"], "maintenance": liveops.maintenance_phase(st, now()) == "active"})
        tone, text = monitor.status_line(alerts, pipe)
        return {"status": {"tone": tone, "text": text}, "alerts": alerts, "pipeline": pipe, "trend": monitor.trend_of(points),
                "regression": monitor.frame_regression(points), "api": api, "builds": points}

    # ---- live ops -------------------------------------------------------------------------------------------------
    def state(self, c):
        r = c.execute("select data from live_state where id = 1").fetchone()
        return {**liveops.EMPTY_STATE, **(json.loads(r["data"]) if r else {})}

    def keys(self, c):
        return [json.loads(r["data"]) for r in c.execute("select data from live_keys order by key")]

    def change(self, c, area, target, before, after):
        if liveops.same(before, after): return False                       # the same value again is not a change (order-insensitive)
        c.execute("insert into live_changes (area, target, before, after, at) values (?, ?, ?, ?, ?)",
                  (area, target, json.dumps(before) if before is not None else None, json.dumps(after) if after is not None else None, iso()))
        if area == "config": c.execute("insert or replace into live_keys (key, data) values (?, ?)", (target, json.dumps(after)))
        else: c.execute("insert or replace into live_state (id, data) values (1, ?)", (json.dumps(after),))
        return True

    def set_config(self, c, body):
        cleaned = []
        for raw in body.get("keys") or []:
            ok, k = liveops.clean_key(raw)
            if not ok: raise Refuse(422, "invalid", f"{raw.get('key') if isinstance(raw, dict) else raw}: {k}")
            cleaned.append(k)
        if not cleaned: raise Refuse(422, "invalid", "send {\"keys\": [...]}")
        have = {k["key"]: k for k in self.keys(c)}
        return {"changed": [k["key"] for k in cleaned if self.change(c, "config", k["key"], have.get(k["key"]), k)]}

    def set_state(self, c, body):
        before = self.state(c); after = {**before, **{k: v for k, v in body.items() if k in liveops.EMPTY_STATE}}
        if body.get("kill_on") is True and body.get("confirm") != "KILL": raise Refuse(422, "confirm", "send \"confirm\": \"KILL\" to turn the kill switch on (off never needs it)")
        for k in ("min_build", "recommended_build"):
            if after[k] and liveops.parse_build(after[k]) is None: raise Refuse(422, "invalid", f"{k} must be a version such as 1.4.0")
        if after["min_build"] and after["recommended_build"] and liveops.compare_builds(after["recommended_build"], after["min_build"]) == -1:
            raise Refuse(422, "invalid", "the recommended build cannot be below the minimum")
        return {"changed": self.change(c, "state", "", before, after), "state": after}

    def revert(self, c, body):
        r = c.execute("select * from live_changes where id = ?", (body.get("id"),)).fetchone()
        plan = liveops.revert_plan({"area": r["area"], "target": r["target"], "before": json.loads(r["before"]) if r["before"] else None}) if r else None
        if not plan: raise Refuse(404, "no_change", "no such change, or nothing to put back")
        if r["area"] == "config":
            cur = next((k for k in self.keys(c) if k["key"] == r["target"]), None)
            self.change(c, "config", r["target"], cur, plan["to"] if plan["how"] == "restore" else {**cur, "archived": True})
        else: self.change(c, "state", "", self.state(c), plan["to"])
        return {"reverted": r["id"], "how": plan["how"]}                    # a revert is itself a change, so it can be reverted too

    # ---- player doors ---------------------------------------------------------------------------------------------
    def player(self, c, headers):
        tok = players.session_of(headers.get("Authorization"))
        r = c.execute("select player_id, expires_at from sessions where token_hash = ?", (players.sha256(tok),)).fetchone() if tok else None
        if not r or r["expires_at"] < iso(): raise Refuse(401, "no_session" if not tok else "bad_session", "Sign in (again).")
        return r["player_id"]

    def auth_device(self, c, body):
        dev = players.clean_device_id(body.get("device_id"))
        if not dev: raise Refuse(422, "invalid", "device_id: 16-128 of A-Z a-z 0-9 . _ : -")
        h = players.sha256(dev); row = c.execute("select id from players where device_hash = ?", (h,)).fetchone()
        pid = row["id"] if row else str(uuid.uuid4())
        if not row: c.execute("insert into players (id, device_hash, display_name, created_at) values (?, ?, ?, ?)", (pid, h, players.clean_name(body.get("display_name")), iso()))
        c.execute("update players set last_seen_at = ? where id = ?", (iso(), pid))
        t = players.new_session_tokens()
        c.execute("insert into sessions (token_hash, refresh_hash, player_id, expires_at) values (?, ?, ?, ?)",
                  (t["session_hash"], t["refresh_hash"], pid, iso(now() + timedelta(seconds=players.SESSION_SECONDS))))
        return {"created": not row, "player": {"id": pid}, "session": t["session"], "refresh": t["refresh"], "expires_in": players.SESSION_SECONDS}

    def get_save(self, c, pid, slot):
        r = c.execute("select * from saves where player_id = ? and slot = ?", (pid, slot)).fetchone()
        if not r: raise Refuse(404, "no_save", "That slot is empty.")
        return {"save": {"slot": slot, "revision": r["revision"], "size_bytes": r["size_bytes"], "updated_at": r["updated_at"], "data": json.loads(r["data"])}}

    def put_save(self, c, pid, slot, body):
        size = players.save_size(body.get("data"))
        if not size[0]: raise Refuse(413 if size[1] == "too_big" else 422, size[1], size[2])
        c.execute("begin immediate")                                        # the check and the write are one step
        cur = c.execute("select revision from saves where player_id = ? and slot = ?", (pid, slot)).fetchone()
        if not cur and c.execute("select count(*) n from saves where player_id = ?", (pid,)).fetchone()["n"] >= players.MAX_SLOTS:
            raise Refuse(422, "slots_full", f"a player has at most {players.MAX_SLOTS} save slots")
        rev = players.revision_check(cur["revision"] if cur else None, body.get("revision"))
        if not rev[0]:
            if rev[1] == "conflict": raise Refuse(409, "conflict", "Someone saved first: read the slot again, merge, and write with its revision.", current_revision=rev[2])
            raise Refuse(422, "invalid", "revision: the revision you last read (0 for a new slot)")
        c.execute("insert or replace into saves (player_id, slot, revision, data, size_bytes, updated_at) values (?, ?, ?, ?, ?, ?)",
                  (pid, slot, rev[1], json.dumps(body["data"]), size[1], iso()))
        return {"save": {"slot": slot, "revision": rev[1], "size_bytes": size[1]}}

    def config(self, c, q, headers):
        pid = None
        if players.session_of(headers.get("Authorization")):
            try: pid = self.player(c, headers)
            except Refuse: pid = None                                       # a stale session only loses the personal part
        caller = {"env": q.get("env") or None, "build": q.get("build") or None, "subject": pid or q.get("uid") or None}
        return liveops.client_answer(self.game, self.state(c), self.keys(c), [], caller, now(), pid)


def handler(studio):
    class H(BaseHTTPRequestHandler):
        def _send(self, code, obj, etag=None):
            b = b"" if code == 304 else json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
            if etag: self.send_header("ETag", etag); self.send_header("Cache-Control", "private, no-cache")
            self.end_headers(); self.wfile.write(b)
            self._status = code

        def _body(self):
            n = int(self.headers.get("Content-Length", 0) or 0)
            if n > MAX_BODY: raise Refuse(413, "too_big", "body too large")
            try: d = json.loads(self.rfile.read(n) or b"{}")
            except json.JSONDecodeError: raise Refuse(400, "bad_json", "the body is not JSON")
            if not isinstance(d, dict): raise Refuse(400, "bad_json", "the body must be a JSON object")
            return d

        def _route(self, method):
            t0 = time.time(); self._status = 500; door = "unknown"
            u = urlparse(self.path); parts = [p for p in u.path.split("/") if p]; q = {k: v[0] for k, v in parse_qs(u.query).items()}
            c = studio.con()
            try:
                if parts[:2] == ["v1", "studio"]:
                    got = self.headers.get("Authorization", "")
                    if not hmac.compare_digest(got.encode(), f"Bearer {studio.studio_key}".encode()): raise Refuse(401, "bad_key", "missing or wrong studio key")
                    door = f"{method} {'/'.join(parts[2:])}"
                    routes = {"POST builds": lambda: studio.post_build(c, self._body()), "POST builds/checks": lambda: studio.post_checks(c, self._body()),
                              "GET builds/compare": lambda: studio.compare(c, q), "POST maps/snapshot": lambda: studio.post_snapshot(c, self._body()),
                              "POST assets/catalog": lambda: studio.post_catalog(c, self._body()), "GET assets/catalog": lambda: studio.list_catalog(c, q),
                              "GET monitor": lambda: studio.monitor(c), "GET live/config": lambda: {"keys": studio.keys(c), "state": studio.state(c)},
                              "POST live/config": lambda: studio.set_config(c, self._body()), "POST live/state": lambda: studio.set_state(c, self._body()),
                              "GET live/history": lambda: {"changes": [dict(r) for r in c.execute("select * from live_changes order by id desc limit 100")]},
                              "POST live/revert": lambda: studio.revert(c, self._body())}
                    if door not in routes: raise Refuse(404, "no_door", "no such door (there is no DELETE)")
                    out = routes[door](); c.commit()
                    return self._send(200, {"ok": True, **out})
                if parts[:2] == ["player", "v1"] and len(parts) >= 4:
                    key = players.game_key_of(self.headers.get("X-Game-Key"))
                    found = bool(key) and hmac.compare_digest(key.encode(), studio.game_key.encode())
                    no = players.gate_refusal(found, False, studio.game, parts[2], True)
                    if no: raise Refuse(no["status"], no["code"], no["error"])
                    hit = players.door_for(method, "/".join(parts[3:]))
                    if not hit: raise Refuse(404, "no_door", "no such door")
                    door, needs, _, slot = hit
                    kill = liveops.kill_refusal(studio.state(c), door)
                    if kill: raise Refuse(kill["status"], kill["code"], kill["error"])
                    pid = studio.player(c, self.headers) if needs == "session" else None
                    if door == "config":
                        ans = studio.config(c, q, self.headers); tag = liveops.etag_of(ans)
                        if liveops.etag_matches(self.headers.get("If-None-Match"), tag): return self._send(304, None, tag)
                        return self._send(200, {"ok": True, **ans}, tag)
                    if door == "auth_device": out = studio.auth_device(c, self._body())
                    elif door == "me": out = {"player": dict(c.execute("select id, display_name, created_at, last_seen_at from players where id = ?", (pid,)).fetchone())}
                    elif door == "list_saves": out = {"saves": [dict(r) for r in c.execute("select slot, revision, size_bytes, updated_at from saves where player_id = ?", (pid,))], "max_slots": players.MAX_SLOTS}
                    elif door == "get_save": out = studio.get_save(c, pid, slot)
                    elif door == "put_save": out = studio.put_save(c, pid, slot, self._body())
                    else: raise Refuse(501, "not_in_reference", f"{door} is part of the pattern (docs/studio/players.md) but not of this reference server")
                    c.commit()
                    return self._send(200, {"ok": True, **out})
                raise Refuse(404, "no_door", "use /v1/studio/... or /player/v1/<game>/...")
            except Refuse as r:
                c.rollback(); self._send(r.status, r.body)
            finally:
                try:
                    c.execute("insert into api_calls (door, status, ms, at) values (?, ?, ?, ?)", (door, self._status, round((time.time() - t0) * 1000, 2), iso())); c.commit()
                finally: c.close()

        def do_GET(self): self._route("GET")
        def do_POST(self): self._route("POST")
        def do_PUT(self): self._route("PUT")
        def do_DELETE(self): self._send(405, {"ok": False, "code": "no_delete", "error": "this reference server has no DELETE door"})
        def log_message(self, fmt, *args): pass
    return H


def make_server(db, studio_key, game_key, game, host="localhost", port=8788):
    return ThreadingHTTPServer((host, port), handler(Studio(db, studio_key, game_key, game)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--game", required=True); ap.add_argument("--db", default=os.environ.get("THYRSA_STUDIO_DB", "studio.db"))
    ap.add_argument("--host", default="localhost"); ap.add_argument("--port", type=int, default=8788); a = ap.parse_args()
    sk, gk = os.environ.get("THYRSA_STUDIO_KEY", ""), os.environ.get("THYRSA_GAME_KEY", "")
    if len(sk) < 24: sys.exit("set THYRSA_STUDIO_KEY to a random string of 24+ characters first (python -c 'import secrets; print(secrets.token_urlsafe(32))')")
    if not players.game_key_of(gk): sys.exit("set THYRSA_GAME_KEY to thp_ + 16 or more random characters (python -c 'import secrets; print(\"thp_\" + secrets.token_urlsafe(32))')")
    print(f"thyrsa studio reference server on http://{a.host}:{a.port}  game={a.game}  db={a.db}")
    make_server(a.db, sk, gk, a.game, a.host, a.port).serve_forever()
