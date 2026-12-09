import io, json, os, secrets, sys, tempfile, threading, unittest, urllib.error, urllib.request
from datetime import datetime, timezone
ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.join(ROOT, "api")); sys.path.insert(0, os.path.join(ROOT, "tools"))


def write(path, content=b""):
    with open(path, "wb" if isinstance(content, bytes) else "w") as f: f.write(content) if isinstance(content, (bytes, str)) else json.dump(content, f)


def read_json(path):
    with open(path) as f: return json.load(f)


from studio import liveops as L, checks as C, monitor as M, players as P, assets as A
import studio_server, studio_push, shot_plan

NOW = datetime(2030, 1, 15, 12, 0, tzinfo=timezone.utc)
FLAG = {"key": "shop.enabled", "type": "bool", "value": True, "overrides": [], "rollout": None}


class Versions(unittest.TestCase):
    def test_parse_and_compare(self):
        self.assertEqual(L.parse_build("v2.0.1-beta+7"), [2, 0, 1]); self.assertEqual(L.parse_build(512), [512])
        self.assertIsNone(L.parse_build("beta")); self.assertIsNone(L.parse_build(True))
        self.assertEqual(L.compare_builds("1.2", "1.2.0"), 0); self.assertEqual(L.compare_builds("1.10.0", "1.9.9"), 1)
        self.assertIsNone(L.compare_builds("1.0", "nope"))

    def test_version_status(self):
        self.assertEqual(L.version_status("1.4.0", "1.6.0", "1.3.9"), "update_required")
        self.assertEqual(L.version_status("1.4.0", "1.6.0", "1.5"), "update_recommended")
        self.assertEqual(L.version_status("1.4.0", "1.6.0", "1.6.0"), "ok")
        self.assertEqual(L.version_status("1.4.0", None, "typo"), "unknown")      # never locked out by a typo
        self.assertEqual(L.version_status(None, None, None), "ok")


class Flags(unittest.TestCase):
    def test_first_matching_override_wins(self):
        k = {"key": "match.max_players", "type": "number", "value": 8, "rollout": None,
             "overrides": [{"env": "staging", "value": 16}, {"min_build": "1.4.0", "max_build": "1.5.0", "value": 12}, {"min_build": "1.4.0", "value": 10}]}
        self.assertEqual(L.resolve_key(k, {"env": "production", "build": "1.3.0"}), (8, "default"))
        self.assertEqual(L.resolve_key(k, {"env": "staging", "build": "1.4.2"}), (16, "override"))
        self.assertEqual(L.resolve_key(k, {"env": "production", "build": "1.4.2"}), (12, "override"))
        self.assertEqual(L.resolve_key(k, {"env": "production", "build": "2.0"}), (10, "override"))
        self.assertEqual(L.resolve_key(k, {"env": "production", "build": None}), (8, "default"))   # a build rule never matches an unreadable build

    def test_rollout_is_stable_spread_and_independent_per_key(self):
        ids = [f"player-{i:05d}" for i in range(10000)]
        a = {i for i in ids if L.in_rollout("shop.enabled", i, 10)}
        self.assertEqual(a, {i for i in ids if L.in_rollout("shop.enabled", i, 10)})           # same player, same answer
        self.assertTrue(850 <= len(a) <= 1150, len(a))                                          # about 10%
        self.assertTrue(a <= {i for i in ids if L.in_rollout("shop.enabled", i, 30)})           # raising the share never removes anyone
        b = {i for i in ids if L.in_rollout("night.races", i, 10)}
        self.assertTrue(len(a & b) < 250, len(a & b))                                           # another key shuffles everyone again
        self.assertFalse(L.in_rollout("shop.enabled", None, 99)); self.assertTrue(L.in_rollout("shop.enabled", None, 100))

    def test_rollout_only_turns_a_true_flag_off(self):
        k = dict(FLAG, rollout=0)
        self.assertEqual(L.resolve_key(k, {"subject": "player-00000001"}), (False, "rollout"))
        self.assertEqual(L.resolve_key(dict(k, value=False), {"subject": "player-00000001"}), (False, "default"))

    def test_clean_key(self):
        self.assertTrue(L.clean_key({"key": "shop.enabled", "type": "bool", "value": "true", "rollout": 100})[1]["rollout"] is None)
        for bad in ({"key": "Shop", "type": "bool", "value": True}, {"key": "a", "type": "number", "value": "x"},
                    {"key": "a", "type": "number", "value": 1, "rollout": 10}, {"key": "a", "type": "bool", "value": True, "overrides": [{"value": False}]},
                    {"key": "a", "type": "bool", "value": True, "overrides": [{"min_build": "2", "max_build": "1", "value": False}]}):
            self.assertFalse(L.clean_key(bad)[0], bad)

    def test_canonical_ignores_key_order(self):
        self.assertTrue(L.same({"a": 1, "b": {"x": [1, 2], "y": None}}, {"b": {"y": None, "x": [1, 2]}, "a": 1}))
        self.assertFalse(L.same({"a": [1, 2]}, {"a": [2, 1]}))                                  # list order is meaning, key order is not


class LiveState(unittest.TestCase):
    def test_maintenance_window_and_allow_list(self):
        s = {"maintenance_on": True, "maintenance_starts_at": "2030-01-15T11:00:00Z", "maintenance_ends_at": "2030-01-15T13:00:00Z", "maintenance_allow": ["tester-1"]}
        self.assertEqual(L.maintenance_phase(s, NOW), "active")
        self.assertEqual(L.maintenance_phase(dict(s, maintenance_starts_at="2030-01-15T12:30:00Z"), NOW), "scheduled")
        self.assertEqual(L.maintenance_phase(dict(s, maintenance_ends_at="2030-01-15T11:30:00Z"), NOW), "over")
        self.assertEqual(L.maintenance_phase(dict(s, maintenance_on=False), NOW), "off")
        self.assertTrue(L.maintenance_for(s, NOW, "someone")["active"])
        m = L.maintenance_for(s, NOW, "tester-1"); self.assertFalse(m["active"]); self.assertTrue(m["allowed"])

    def test_kill_switch_refuses_only_new_sessions(self):
        self.assertEqual(L.kill_refusal({"kill_on": True}, "auth_device")["status"], 503)
        self.assertIsNone(L.kill_refusal({"kill_on": True}, "auth_refresh")); self.assertIsNone(L.kill_refusal({"kill_on": True}, "put_save"))
        self.assertIsNone(L.kill_refusal({"kill_on": False}, "auth_device"))

    def test_announcements(self):
        anns = [{"id": "a", "title": "Old", "severity": "info", "starts_at": "2030-01-01T00:00:00Z", "ends_at": "2030-01-02T00:00:00Z"},
                {"id": "b", "title": "Info", "severity": "info", "starts_at": "2030-01-10T00:00:00Z"},
                {"id": "c", "title": "Critical for old builds", "severity": "critical", "starts_at": "2030-01-05T00:00:00Z", "max_build": "1.3.0"},
                {"id": "d", "title": "Later", "severity": "info", "starts_at": "2030-02-01T00:00:00Z"}]
        self.assertEqual([a["id"] for a in L.announcements_for(anns, NOW, "1.2.0")], ["c", "b"])
        self.assertEqual([a["id"] for a in L.announcements_for(anns, NOW, "1.4.0")], ["b"])

    def test_answer_and_etag(self):
        a1 = L.client_answer("dune-runner", {}, [FLAG], [], {"env": "production", "build": "1.4.0", "subject": "install-0001"}, NOW)
        a2 = L.client_answer("dune-runner", {}, [dict(FLAG)], [], {"build": "1.4.0", "subject": "install-0001", "env": "production"}, NOW)
        self.assertEqual(a1["flags"], {"shop.enabled": True}); self.assertEqual(L.etag_of(a1), L.etag_of(a2))
        a3 = L.client_answer("dune-runner", {"kill_on": True}, [FLAG], [], {"build": "1.4.0"}, NOW)
        self.assertNotEqual(L.etag_of(a1), L.etag_of(a3)); self.assertTrue(a3["kill_switch"]["active"])
        tag = L.etag_of(a1)
        self.assertTrue(L.etag_matches(f'"other", W/{tag}', tag)); self.assertTrue(L.etag_matches("*", tag)); self.assertFalse(L.etag_matches('"other"', tag))

    def test_revert_plan(self):
        self.assertEqual(L.revert_plan({"area": "config", "target": "a", "before": None})["how"], "archive")
        self.assertEqual(L.revert_plan({"area": "config", "target": "a", "before": FLAG})["to"], FLAG)
        self.assertIsNone(L.revert_plan({"area": "state", "target": "", "before": None}))


class CheckRuns(unittest.TestCase):
    A = [{"name": "c01-overview-approach.png", "set": "core", "role": "overview", "ms": 14.0}, {"name": "c02-town-gate.png", "set": "core", "ms": 16.0},
         {"name": "f-canyon-bridge-side.png", "set": "canyon-bridge"}, {"name": "c03-desert-dune-sea.png", "set": "core", "ms": 20.0}]
    B = [{"name": "C02-Town-Gate.jpg", "set": "core", "ms": 15.4}, {"name": "c01-overview-approach.png", "set": "core", "ms": 15.5},
         {"name": "c04-desert-dusk-skyline.png", "set": "core", "ms": 22.0}, {"name": "f-canyon-bridge-side.png", "set": "canyon-bridge"}]

    def test_verdict(self):
        self.assertEqual(C.verdict("walk PASS; fuzz FAIL 4"), "PARTIAL"); self.assertEqual(C.verdict("passed"), "PASS")
        self.assertEqual(C.verdict("pending", "FAIL"), "FAIL"); self.assertEqual(C.verdict(None), "NONE"); self.assertEqual(C.verdict("bypass"), "NONE")

    def test_compare_matches_by_camera_name(self):
        c = C.compare_runs(self.A, self.B)
        self.assertEqual((c["both"], c["only_a"], c["only_b"]), (3, 1, 1))
        d = {p["key"]: p["delta"] for p in c["pairs"]}
        self.assertEqual(d["c01-overview-approach"], 1.5); self.assertEqual(d["c02-town-gate"], -0.6)       # extension and case ignored
        self.assertIsNone(d["f-canyon-bridge-side"]); self.assertEqual(c["avg_delta"], 0.45)               # untimed views carry no delta
        self.assertEqual([C.fmt_delta(x) for x in (1.5, -0.6, 0.01, None)], ["+1.5 ms", "-0.6 ms", "same", "-"])

    def test_speed_thumb_and_sets(self):
        self.assertEqual(C.speed(self.A), {"n": 3, "avg": 16.7, "worst": 20.0, "worst_name": "c03-desert-dune-sea.png"})
        self.assertEqual(C.thumb_shot(self.A)["name"], "c01-overview-approach.png"); self.assertEqual(C.thumb_shot(self.B)["name"], "C02-Town-Gate.jpg")
        self.assertIsNone(C.thumb_shot([{"name": "plan.png", "role": "plan"}]))
        self.assertEqual([s for s, _ in C.by_set(self.B)], ["core", "canyon-bridge"])

    def test_validate(self):
        self.assertEqual(C.validate({"id": "run-1", "shots": [{"name": "a.png"}]}), [])
        bad = C.validate({"id": "run 1", "result": "MAYBE", "shots": [{"name": "a.png"}, {"name": "A.jpg"}, {"name": "x/y.png"}, {"name": "b.png", "ms": -1}]})
        self.assertEqual(len(bad), 5, bad)


class Monitor(unittest.TestCase):
    def pts(self, verdicts, avgs=None):
        return [{"id": str(i), "number": i, "verdict": v, "avg": (avgs or [None] * len(verdicts))[i], "checked": True} for i, v in enumerate(verdicts)]

    def test_trend(self):
        t = M.trend_of(self.pts(["PASS", "FAIL", "PASS", "NONE", "FAIL", "FAIL"]))
        self.assertEqual((t["fail_streak"], t["pass_rate"], t["counts"]["NONE"]), (2, 40, 1))

    def test_frame_regression(self):
        p = self.pts(["PASS"] * 5, [15.0, None, 16.0, 17.0, 20.0])
        self.assertEqual(M.frame_regression(p), {"build": 4, "now": 20.0, "base": 16.0, "pct": 25.0, "over": 3})
        self.assertIsNone(M.frame_regression(self.pts(["PASS"] * 3, [15.0, 20.0, None])))       # the newest build was not timed
        self.assertIsNone(M.frame_regression(self.pts(["PASS"] * 2, [15.0, 20.0])))             # only one build to compare with

    def test_pipeline(self):
        self.assertEqual(M.pipeline_state(None, False, False, NOW)["state"], "none")
        self.assertEqual(M.pipeline_state("2030-01-15T11:50:00Z", True, False, NOW), {"state": "arriving", "missing": ["map snapshot"], "minutes": 10})
        self.assertEqual(M.pipeline_state("2030-01-15T11:00:00Z", False, False, NOW)["state"], "stale")
        self.assertEqual(M.pipeline_state("2030-01-15T09:00:00Z", True, True, NOW)["state"], "fresh")

    def test_alert_rules(self):
        fresh = M.pipeline_state("2030-01-15T09:00:00Z", True, True, NOW)
        self.assertEqual(M.alerts_of(self.pts(["PASS", "PASS"]), fresh), [])
        self.assertEqual(M.status_line([], fresh)[0], "ok")
        stale = M.pipeline_state("2030-01-15T09:00:00Z", False, True, NOW)
        api = M.api_health([{"door": "POST builds", "calls": 30, "errors": 12, "failed": 2, "limited": 1, "avg_ms": 40.0}, {"door": "GET monitor", "calls": 10, "errors": 0, "failed": 0, "limited": 0, "avg_ms": 90.0}])
        self.assertEqual((api["rate"], api["slowest"][0]["door"], api["noisiest"][0]["door"]), (30.0, "GET monitor", "POST builds"))
        al = M.alerts_of(self.pts(["PASS"] * 3 + ["FAIL"] * 6, [15.0, 15.0, 15.0, 15.0, 15.0, 15.0, 15.0, 15.0, 22.0]), stale, api, {"kill": True, "maintenance": False})
        self.assertEqual([(a["key"], a["level"]) for a in al],
                         [("kill_switch_on", "crit"), ("pipeline_stale", "warn"), ("builds_failing", "crit"), ("frame_regressed", "crit"), ("api_errors", "warn")])
        self.assertEqual(M.status_line(al, stale)[0], "crit")
        quiet = M.api_health([{"door": "x", "calls": 5, "errors": 5, "failed": 0, "limited": 0, "avg_ms": 1.0}])
        self.assertEqual(M.alerts_of([], fresh, quiet), [])                                      # too few calls to judge
        self.assertEqual(M.rules_from({"fail_streak": 5, "frame_window": 900, "nope": 1})["fail_streak"], 5)
        self.assertEqual(M.rules_from({"frame_window": 900})["frame_window"], 5)

    def test_prune_plan_keeps_newest_and_shared_folders(self):
        runs = [{"id": f"r{i}", "group": "checks", "at": f"2030-01-{i:02d}", "dir": f"checks/dune-runner/r{i}"} for i in range(1, 6)]
        runs.append({"id": "s1", "group": "snap:canyon", "at": "2030-01-01", "dir": "snapshots/canyon/r4x"})
        runs.append({"id": "old-shared", "group": "checks", "at": "2029-12-01", "dir": "checks/dune-runner/r5/sub"})
        runs.append({"id": "loose", "group": "checks", "at": "2029-12-02", "dir": "checks"})
        runs.append({"id": "escape", "group": "checks", "at": "2029-12-03", "dir": "checks/../../etc"})
        p = M.prune_plan(runs, keep=2)
        self.assertEqual([m["dir"] for m in p["moves"]], ["checks/dune-runner/r1", "checks/dune-runner/r2", "checks/dune-runner/r3"])
        self.assertEqual({s["id"] for s in p["skipped"]}, {"old-shared", "loose", "escape"}); self.assertEqual(p["kept"], 3)
        self.assertEqual(M.trash_path("20300115-120000", "checks/dune-runner/r1"), "trash/20300115-120000/checks/dune-runner/r1")


class PlayerRules(unittest.TestCase):
    def test_revision_check(self):
        self.assertEqual(P.revision_check(None, 0), (True, 1)); self.assertEqual(P.revision_check(4, 4), (True, 5))
        self.assertEqual(P.revision_check(4, 3), (False, "conflict", 4)); self.assertEqual(P.revision_check(None, 2), (False, "conflict", 0))
        for bad in (-1, "4", 4.0, True, None): self.assertEqual(P.revision_check(4, bad)[1], "invalid")

    def test_save_size(self):
        self.assertEqual(P.save_size({"gold": 12}), (True, 11)); self.assertEqual(P.save_size([1])[1], "invalid")
        self.assertEqual(P.save_size({"blob": "x" * P.SAVE_MAX_BYTES})[1], "too_big")

    def test_keys_and_doors(self):
        key, h = P.new_game_key()
        self.assertEqual(P.game_key_of(f" {key} "), key); self.assertEqual(P.sha256(key), h); self.assertIsNone(P.game_key_of("Bearer something-else"))
        t = P.new_session_tokens()
        self.assertEqual(P.session_of("Bearer " + t["session"]), t["session"]); self.assertIsNone(P.session_of("Bearer " + t["refresh"]))
        self.assertEqual(P.door_for("put", "saves/main"), ("put_save", "session", False, "main")); self.assertIsNone(P.door_for("PUT", "saves/Not A Slot"))
        self.assertEqual(P.door_for("POST", "auth/device")[:3], ("auth_device", "key", True)); self.assertIsNone(P.door_for("DELETE", "config"))
        self.assertEqual(P.gate_refusal(True, False, "dune-runner", "other-game", True), P.gate_refusal(True, False, "dune-runner", "dune-runner", False))
        self.assertIsNone(P.gate_refusal(True, False, "dune-runner", "dune-runner", True)); self.assertEqual(P.gate_refusal(False, False, "a", "a", True)["status"], 401)
        self.assertEqual(len(P.limit_buckets("k1", None, True)), 3); self.assertEqual(P.clean_name(" <b>Sand\tFox</b>  "), "bSand Fox/b")
        self.assertIsNone(P.clean_device_id("short")); self.assertEqual(P.clean_device_id("a" * 16), "a" * 16)


class Catalogue(unittest.TestCase):
    def test_versions_follow_the_hash(self):
        old = {"sha256": "a" * 64, "version": "1", "size": 10, "at": "t1", "versions": []}
        self.assertEqual(A.next_versions(None, {"sha256": "a" * 64}), []); self.assertEqual(A.next_versions(old, {"sha256": "a" * 64, "version": "2"}), [])
        self.assertEqual(A.next_versions(old, {"sha256": "b" * 64}), [{"version": "1", "sha256": "a" * 64, "size": 10, "at": "t1"}])
        self.assertEqual(len(A.next_versions({"version": "1", "versions": []}, {"version": "2"})), 1)

    def test_duplicates_tags_where_used(self):
        cat = [{"id": "env/rock-a", "name": "Rock", "sha256": "a" * 64, "size": 5, "used_in": [{"map": "canyon", "place": "bridge", "count": 2}]},
               {"id": "env/rock-copy", "name": "rock ", "sha256": "a" * 64, "size": 5}, {"id": "env/cactus", "name": "Cactus", "sha256": "c" * 64, "size": 7}]
        self.assertEqual(A.duplicates(cat), [["env/rock-a", "env/rock-copy"]]); self.assertEqual(A.dup_reason(cat[0], cat[1]), "same content")
        self.assertEqual(A.dup_reason({"name": "Rock", "size": 5}, {"name": "rock ", "size": 5}), "same name and size"); self.assertIsNone(A.dup_reason(cat[0], cat[2]))
        self.assertEqual(A.where_used(cat), {"canyon": [{"id": "env/rock-a", "place": "bridge", "role": None, "count": 2}]})
        self.assertEqual(A.clean_tags("canyon, Arch,  canyon ,arch"), ["canyon", "Arch"]); self.assertEqual(A.merge_tags(["canyon"], ["hero", "Canyon"]), ["canyon", "hero"])
        self.assertEqual(A.type_of_path("a/rock_arch_a.FBX"), "model"); self.assertEqual(A.type_of_path("README"), "other")

    def test_validate(self):
        self.assertEqual(A.validate_catalog([{"id": "env/rock-a", "type": "model", "name": "Rock"}]), [])
        self.assertEqual(len(A.validate_catalog([{"id": "a", "type": "model", "name": "x"}, {"id": "a", "type": "rock", "name": "", "sha256": "zz", "used_in": [{"map": "Bad Key"}]}])), 5)

    def test_snapshot_diff(self):
        prev = {"map_key": "canyon", "places": [{"key": "bridge", "x": 0, "y": 320, "r": 30}, {"key": "camp", "x": 50, "y": 50}], "cams": [{"file": "c01.png"}]}
        cur = {"map_key": "canyon", "build": "0.4.3", "bounds": {"min": [-500, -500], "max": [500, 500]}, "images": [{"name": "c01.png"}, {"name": "c02.png"}],
               "places": [{"key": "bridge", "x": 0, "y": 326, "r": 30}, {"key": "well", "x": 9, "y": 9}], "cams": [{"file": "c01.png"}, {"file": "c02.png"}]}
        self.assertEqual(A.validate_snapshot(cur), []); self.assertEqual(A.snapshot_ref(cur), "canyon@0.4.3")
        self.assertEqual(A.diff_snapshots(prev, cur), {"added": ["well"], "moved": ["bridge"], "removed": ["camp"], "cams_added": ["c02.png"], "cams_removed": []})
        self.assertEqual(A.diff_snapshots(None, cur)["added"], [])
        self.assertEqual(len(A.validate_snapshot({"map_key": "canyon", "bounds": {"min": [0, 0], "max": [0, 9]}, "cams": [{"file": "x.png"}], "places": [{"key": "a"}, {"key": "a"}]})), 3)


class ShotPlan(unittest.TestCase):
    def test_focus_add_retire(self):
        d = tempfile.mkdtemp(); f = os.path.join(d, "check_shots.json")
        with open(os.path.join(ROOT, "unity", "com.thyrsa.gaming", "Samples~", "check_shots.example.json")) as fh: plan = fh.read()
        with open(f, "w") as fh: fh.write(plan)
        shot_plan.PLAN = shot_plan.Path(f); out = io.StringIO(); old, sys.stdout = sys.stdout, out
        try:
            shot_plan.main([]); shot_plan.main(["add", "well", "top", "well", "1", "2", "3", "4", "5", "6"]); shot_plan.main(["focus", "well,oasis"]); shot_plan.main(["retire", "well"])
            with self.assertRaises(SystemExit): shot_plan.main(["retire", "core"])
            with self.assertRaises(SystemExit): shot_plan.main(["focus", "no-such-set"])
        finally: sys.stdout = old
        p = read_json(f); runs = {s["name"]: s["run"] for s in p["sets"]}
        self.assertEqual(out.getvalue().splitlines()[4], "pictures next build: 10")                 # 6 core + 4 focus views of the sample
        self.assertEqual(runs, {"core": "core", "canyon-bridge": "focus", "oasis": "focus", "well": "retired"}); self.assertEqual(p["focus"], "oasis")


class ReferenceServer(unittest.TestCase):
    """The whole pipeline against api/studio_server.py on a free local port: build row -> check run -> map snapshot -> asset
    catalogue (through tools/studio_push.py), then the player doors and the live-ops config call."""
    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp(); cls.sk = secrets.token_urlsafe(32); cls.gk = "thp_" + secrets.token_urlsafe(32)
        cls.srv = studio_server.make_server(os.path.join(cls.d, "studio.db"), cls.sk, cls.gk, "dune-runner", port=0)
        cls.base = f"http://localhost:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown(); cls.srv.server_close()

    def call(self, method, path, body=None, headers=None):
        req = urllib.request.Request(self.base + path, data=json.dumps(body).encode() if body is not None else None, method=method, headers={"Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=10) as r: return r.status, json.loads(r.read() or b"{}"), r.headers
        except urllib.error.HTTPError as e: return e.code, json.loads(e.read() or b"{}"), e.headers

    def studio(self, method, path, body=None):
        return self.call(method, "/v1/studio/" + path, body, {"Authorization": "Bearer " + self.sk})[:2]

    def player(self, method, path, body=None, session=None, extra=None):
        h = {"X-Game-Key": self.gk, **(extra or {})}
        if session: h["Authorization"] = "Bearer " + session
        return self.call(method, "/player/v1/dune-runner/" + path, body, h)

    def run_dir(self, name, ms):
        run = os.path.join(self.d, name); os.makedirs(os.path.join(run, "sheets"), exist_ok=True)
        shots = [{"set": "core", "area": "overview", "file": "c01-overview-approach.png", "ms": ms}, {"set": "core", "area": "town", "file": "c02-town-gate.png", "ms": ms + 2},
                 {"set": "canyon-bridge", "area": "focus-canyon-bridge", "file": "f-canyon-bridge-side.png", "ms": -1}]
        write(os.path.join(run, "shot_plan.json"), {"focus": "canyon-bridge", "shots": shots})
        for s in shots: write(os.path.join(run, s["file"]))
        write(os.path.join(run, "sheets", "00-overview.jpg"))
        return run

    def push(self, *argv):
        out = io.StringIO(); old = sys.stdout; sys.stdout = out
        env = {"THYRSA_STUDIO_URL": self.base, "THYRSA_STUDIO_KEY": self.sk}; saved = {k: os.environ.get(k) for k in env}; os.environ.update(env)
        try: code = studio_push.main(list(argv))
        finally:
            sys.stdout = old
            for k, v in saved.items(): os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        self.assertNotIn(self.sk, out.getvalue())                                               # the key is never printed
        return code, out.getvalue()

    def test_1_pipeline_plugs_in(self):
        self.assertEqual(self.call("POST", "/v1/studio/builds", {"id": "0.4.1"})[0], 401)       # no key, no door
        self.assertEqual(self.studio("GET", "monitor")[1]["pipeline"]["state"], "none")
        self.assertEqual(self.push("checks", self.run_dir("run-a", 14.0), "--build", "0.4.1")[0], 1)   # check run before its build row: refused
        for build, run, ms in (("0.4.1", "run-a", 14.0), ("0.4.2", "run-b", 15.5)):
            self.assertEqual(self.push("build-row", "--build", build, "--result", "walk PASS")[0], 0)
            code, out = self.push("checks", self.run_dir(run, ms), "--build", build)
            self.assertEqual(code, 0, out); self.assertIn("3 shots, 1 sheets", out)
        m = self.studio("GET", "monitor")[1]
        self.assertEqual((m["pipeline"]["state"], m["pipeline"]["missing"]), ("arriving", ["map snapshot"]))
        snap = os.path.join(self.d, "snapshot-canyon.json")
        write(snap, {"map_key": "canyon", "bounds": {"min": [-500, -500], "max": [500, 500]}, "places": [{"key": "bridge", "name": "Rope bridge", "x": 0, "y": 320, "r": 30}],
                   "cams": [{"file": "c01-overview-approach.png", "pos": [0, -400, 40], "fwd": [0, 1, 0], "fov": 60}], "images": [{"name": "c01-overview-approach.png", "role": "shot"}]})
        self.assertEqual(self.push("snapshot", snap, "--build", "0.4.2")[0], 0)
        m = self.studio("GET", "monitor")[1]
        self.assertEqual((m["pipeline"]["state"], m["status"]["tone"], m["trend"]["pass_rate"], m["builds"][-1]["avg"]), ("fresh", "ok", 100, 16.5))
        cmp = self.studio("GET", "builds/compare?a=0.4.1&b=0.4.2")[1]
        self.assertEqual((cmp["both"], cmp["avg_delta"], cmp["pairs"][0]["delta_text"]), (3, 1.5, "+1.5 ms"))

    def test_2_asset_catalogue_versions(self):
        root = os.path.join(self.d, "bld"); os.makedirs(os.path.join(root, "rock_arch_a"))
        fbx = os.path.join(root, "rock_arch_a", "rock_arch_a.fbx")
        write(fbx, b"mesh v1"); write(os.path.join(root, "rock_arch_a", "copy.fbx"), b"mesh v1")
        write(os.path.join(root, "rock_arch_a", "rock_arch_a_info.json"),
              {"source": "own Blender script", "license": "own work", "tris": 3820, "tags": ["canyon"], "used_in": [{"map": "canyon", "place": "bridge", "count": 2}]})
        code, out = self.push("assets", root, "--prefix", "env", "--dry-run")
        self.assertEqual(code, 0); self.assertIn("DRY RUN assets: 2 assets", out)
        self.assertEqual(self.studio("GET", "assets/catalog")[1]["assets"], [])                 # a dry run sends nothing
        self.assertEqual(self.push("assets", root, "--prefix", "env")[0], 0)
        write(fbx, b"mesh v2"); self.assertEqual(self.push("assets", root, "--prefix", "env")[0], 0)
        cat = self.studio("GET", "assets/catalog?map=canyon")[1]["assets"]
        self.assertEqual([(a["id"], a["licence"], a["tris"], len(a["versions"])) for a in cat], [("env/rock_arch_a/rock_arch_a", "own work", 3820, 1)])
        self.assertEqual(self.studio("GET", "assets/catalog")[1]["duplicates"], [])             # v2 no longer matches the copy

    def test_3_player_sign_in_and_save_revisions(self):
        self.assertEqual(self.call("POST", "/player/v1/dune-runner/auth/device", {"device_id": "d" * 20}, {"X-Game-Key": "thp_" + "x" * 40})[0], 401)
        self.assertEqual(self.call("POST", "/player/v1/other-game/auth/device", {"device_id": "d" * 20}, {"X-Game-Key": self.gk})[0], 404)
        self.assertEqual(self.call("GET", "/player/v1/dune-runner/config", None, {"Authorization": "Bearer " + self.sk})[0], 401)   # the studio key is not a game key
        s, a, _ = self.player("POST", "auth/device", {"device_id": "device-0001-abcdefgh", "display_name": "Sand Fox"})
        self.assertEqual((s, a["created"]), (200, True)); tok = a["session"]
        again = self.player("POST", "auth/device", {"device_id": "device-0001-abcdefgh"})[1]
        self.assertEqual((again["created"], again["player"]["id"]), (False, a["player"]["id"]))  # same device, same player
        self.assertEqual(self.player("GET", "saves/main")[0], 401); self.assertEqual(self.player("GET", "saves/main", session=tok)[1]["code"], "no_save")
        self.assertEqual(self.player("PUT", "saves/main", {"revision": 0, "data": {"gold": 12}}, tok)[1]["save"]["revision"], 1)
        s, c, _ = self.player("PUT", "saves/main", {"revision": 0, "data": {"gold": 99}}, tok)   # a second device with a stale revision
        self.assertEqual((s, c["code"], c["current_revision"]), (409, "conflict", 1))
        self.assertEqual(self.player("PUT", "saves/main", {"revision": 1, "data": {"gold": 30}}, tok)[1]["save"]["revision"], 2)
        self.assertEqual(self.player("GET", "saves/main", session=tok)[1]["save"]["data"], {"gold": 30})
        self.assertEqual(self.player("PUT", "saves/main", {"revision": 2, "data": {"blob": "x" * 300000}}, tok)[0], 413)

    def test_4_live_ops_config_etag_kill_and_revert(self):
        self.assertEqual(self.studio("POST", "live/config", {"keys": [{"key": "shop.enabled", "type": "bool", "value": True, "rollout": 50},
                         {"key": "match.max_players", "type": "number", "value": 8, "overrides": [{"env": "staging", "value": 16}]}]})[1]["changed"], ["shop.enabled", "match.max_players"])
        again = {"keys": [{"rollout": 50, "value": True, "type": "bool", "key": "shop.enabled"}]}
        self.assertEqual(self.studio("POST", "live/config", again)[1]["changed"], [])           # the same value in another key order is not a change
        s, a, h = self.player("GET", "config?build=1.4.0&env=staging&uid=install-0001-abcdef")
        self.assertEqual((s, a["config"], a["version"]["status"], a["poll_seconds"]), (200, {"match.max_players": 16}, "ok", 60))
        tag = h["ETag"]
        s2, _, h2 = self.player("GET", "config?build=1.4.0&env=staging&uid=install-0001-abcdef", extra={"If-None-Match": tag})
        self.assertEqual((s2, h2["ETag"]), (304, tag))                                           # unchanged: an empty 304
        self.assertEqual(self.studio("POST", "live/state", {"kill_on": True})[0], 422)           # on needs the typed word
        self.assertTrue(self.studio("POST", "live/state", {"kill_on": True, "confirm": "KILL", "min_build": "1.5.0"})[1]["changed"])
        s3, b, _ = self.player("GET", "config?build=1.4.0&env=staging&uid=install-0001-abcdef", extra={"If-None-Match": tag})
        self.assertEqual((s3, b["kill_switch"]["active"], b["version"]["status"]), (200, True, "update_required"))
        self.assertEqual(self.player("POST", "auth/device", {"device_id": "device-0002-abcdefgh"})[1]["code"], "kill_switch")
        self.assertEqual(self.studio("GET", "monitor")[1]["alerts"][0]["key"], "kill_switch_on")
        hist = self.studio("GET", "live/history")[1]["changes"]
        self.assertEqual([(c["area"], c["target"]) for c in hist], [("state", ""), ("config", "match.max_players"), ("config", "shop.enabled")])
        self.assertEqual(self.studio("POST", "live/revert", {"id": hist[0]["id"]})[1]["how"], "restore")
        self.assertFalse(self.player("GET", "config?build=1.4.0")[1]["kill_switch"]["active"])
        self.assertEqual(self.studio("POST", "live/revert", {"id": hist[2]["id"]})[1]["how"], "archive")   # undoing a create archives the key
        self.assertEqual(self.player("GET", "config?build=1.4.0")[1]["flags"], {})
        self.assertEqual(self.call("DELETE", "/v1/studio/live/config")[0], 405)


if __name__ == "__main__":
    unittest.main()
