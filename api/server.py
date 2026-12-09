"""Thyrsa Journal HTTP API - the same journal over plain JSON, for tools that do not speak MCP (a Unity editor script, CI, a web page).

Standard library only. Listens on localhost by default and requires a bearer token: set THYRSA_TOKEN (a long random string) before starting.
  THYRSA_TOKEN=... THYRSA_JOURNAL=journal.db python api/server.py [--port 8787]
Endpoints (all JSON):
  GET  /v1/search?q=words            full-text search
  GET  /v1/<table>?status=open       list rows (newest first)
  POST /v1/<table>                   add a row  {"quote": "...", "area": "..."}
  PATCH /v1/<table>/<id>             change a row (there is no DELETE - mark rows instead)
  GET  /v1/score/<piece>             average of the newest score per axis
"""
import os, sys, json, hmac, argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "journal"))
from thyrsa_journal import db as J

TOKEN = os.environ.get("THYRSA_TOKEN", "")
MAX_BODY = 256 * 1024


class H(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)

    def _auth(self):
        got = self.headers.get("Authorization", "")
        if not TOKEN or not hmac.compare_digest(got.encode(), f"Bearer {TOKEN}".encode()):
            self._send(401, {"error": "missing or wrong bearer token"}); return False
        return True

    def _body(self):
        n = int(self.headers.get("Content-Length", 0) or 0)
        if n > MAX_BODY:
            raise ValueError("body too large")
        d = json.loads(self.rfile.read(n) or b"{}")
        if not isinstance(d, dict) or not all(isinstance(v, (str, int, float)) or v is None for v in d.values()):
            raise ValueError("body must be a flat JSON object")
        return d

    def _route(self, method):
        if not self._auth():
            return
        u = urlparse(self.path); parts = [p for p in u.path.split("/") if p]; q = {k: v[0] for k, v in parse_qs(u.query).items()}
        try:
            con = J.connect()
            if len(parts) < 2 or parts[0] != "v1":
                return self._send(404, {"error": "use /v1/..."})
            if method == "GET" and parts[1] == "search":
                return self._send(200, J.search(con, q.get("q", "")))
            if method == "GET" and parts[1] == "score" and len(parts) == 3:
                return self._send(200, J.average(con, parts[2]) or {})
            table = parts[1]
            if method == "GET" and len(parts) == 2:
                st = q.get("status")
                return self._send(200, J.rows(con, table, "status=?" if st else None, (st,) if st else (), int(q.get("limit", 50))))
            if method == "POST" and len(parts) == 2:
                return self._send(201, {"id": J.add(con, table, **self._body())})
            if method == "PATCH" and len(parts) == 3:
                return self._send(200, {"updated": J.update(con, table, int(parts[2]), **self._body())})
            self._send(405, {"error": "not allowed (the journal has no delete)"})
        except (ValueError, json.JSONDecodeError) as e:
            self._send(400, {"error": str(e)})

    def do_GET(self): self._route("GET")
    def do_POST(self): self._route("POST")
    def do_PATCH(self): self._route("PATCH")
    def do_DELETE(self): self._send(405, {"error": "the journal has no delete; mark the row instead"})
    def log_message(self, fmt, *args): sys.stderr.write("api " + fmt % args + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--host", default="localhost"); ap.add_argument("--port", type=int, default=8787)
    a = ap.parse_args()
    if len(TOKEN) < 24:
        sys.exit("set THYRSA_TOKEN to a random string of 24+ characters first (e.g. python -c 'import secrets; print(secrets.token_urlsafe(32))')")
    print(f"thyrsa journal api on http://{a.host}:{a.port}  journal={J.path()}")
    ThreadingHTTPServer((a.host, a.port), H).serve_forever()
