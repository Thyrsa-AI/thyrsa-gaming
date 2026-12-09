# Monitoring

The question a monitor page answers is "does anything need me right now?". This pattern answers it **without sending any new data**: every number is computed from rows the build pipeline and the game already send.

Rules: [`api/studio/monitor.py`](../../api/studio/monitor.py).

## What to compute from what already arrives

| Signal | Computed from | Function |
|---|---|---|
| Build health: pass rate, how many of the newest builds failed in a row | `builds.result` + `check_runs.result` | `trend_of` |
| Frame-time regression | `ms` of the core views in each check run | `frame_regression` |
| Pipeline freshness | does the newest build have a check run and a map snapshot? | `pipeline_state` |
| API health: error rate, slowest doors, rate-limited calls | one log row per API call: door, status, milliseconds | `api_health` |
| Live switches left on | `live_state` | `alerts_of` |
| Storage | sizes of the folders that hold check and snapshot pictures | `prune_plan` |

The only table monitoring adds is the API call log: `api_calls (door, status, ms, at)`.

## API contract

```http
GET /v1/studio/monitor
Authorization: Bearer <studio key>
```

```json
{ "ok": true,
  "status": { "tone": "warn", "text": "The newest build arrived without its map snapshot" },
  "alerts": [ { "key": "pipeline_stale", "level": "warn",
                "title": "The newest build arrived without its map snapshot",
                "detail": "The pipeline sends both by itself at the end of every build. Until they arrive, every page is looking at an older build." } ],
  "pipeline": { "state": "stale", "missing": ["map snapshot"], "minutes": 95 },
  "trend": { "n": 20, "counts": { "PASS": 15, "FAIL": 2, "PARTIAL": 2, "NONE": 1 }, "pass_rate": 79, "fail_streak": 0, "checked": 18, "timed": 18 },
  "regression": { "build": 42, "now": 16.5, "base": 15.2, "pct": 8.6, "over": 5 },
  "api": { "calls": 412, "errors": 3, "failed": 0, "limited": 1, "rate": 0.7, "slowest": [], "noisiest": [] } }
```

## Alert rules

| Alert | Fires when | Default | Critical when |
|---|---|---|---|
| `kill_switch_on` | the kill switch is on | - | always |
| `maintenance_on` | maintenance is active | - | never (warn) |
| `pipeline_stale` | the newest build has no check run or no map snapshot after the grace period | 30 minutes | never (warn) |
| `builds_failing` | the newest N builds all failed | 3 | 2 x the rule |
| `frame_regressed` | the newest timed build is slower than the average of the builds before it | more than 20% over the 5 before | 2 x the rule |
| `api_errors` | error rate over the last 24 hours, with enough calls to judge | more than 10% over at least 20 calls | 3 x the rule |

Order is how much each one blocks: a switch somebody left on, a blind pipeline, failing builds, speed, the API.

- **Rules are evaluated when the page loads.** No background job, no alert table, nothing to fall out of step. An alert disappears the moment its cause does.
- **Every threshold is a setting** with a default and sane limits. A value outside the limits keeps the default instead of breaking the page.
- **Small samples stay silent.** Five calls with five errors is not an API problem. One timed build is not a trend.
- **An untimed newest build says nothing about speed.** The regression rule returns nothing rather than comparing an older build and calling it news.
- **`arriving` is not `stale`.** Inside the grace period after a build row lands, missing parts are still on their way.
- `429` answers are counted apart from errors: a rate limit doing its job is not a failure.

### Why pipeline freshness comes first

The pushes at the end of a build are non-fatal by design, so a broken push fails nothing. Without this one rule, the studio would go on showing the last build that arrived whole, and everyone would be reading old pictures as if they were new.

## Retention: to trash, not delete

Check pictures are the heaviest thing a studio stores.

- **Keep the newest N runs per group** (N = 10 by default). A group is one game's check runs, or one map's snapshots.
- **Move, never delete.** An older run's folder moves to `trash/<UTC stamp>/<the same relative path>`. Restoring is moving it back. Emptying the trash is a separate, deliberate act.
- **A folder moves only when no run that stays has pictures in it, under it or above it.** Runs that share a folder are skipped and listed with the reason.
- **Review, then confirm exactly that list.** The plan is shown first. The confirm step sends back a token of the reviewed list, and the server refuses if the folders changed in between.
- **Paths are checked, not trusted:** a run folder must sit inside the data folder, at least one level below its area. `..` and absolute paths are skipped.

[`tools/check_retention.py`](../../tools/check_retention.py) is the same idea for a build machine's own check folders: keep the newest runs whole and pack older runs' pictures into one archive per run.

## Watch the door from outside too

Everything above runs *inside* the backend. It cannot tell you that the backend is unreachable. Add one check that asks for the public address from outside and restarts the tunnel or proxy when it stalls: [the lesson](../lessons/silent-stall-outside-in-check.md).

## How we proved it

- `tests/test_studio.py` `Monitor`: the fail streak and pass rate; a 25% regression found, and none reported when the newest build is untimed or there is one build to compare with; all four pipeline states; one input that fires five alerts in blocking order; too few calls staying silent; out-of-range settings keeping their defaults; the prune plan keeping the newest runs, skipping a shared folder, a folder that is not a run's own, and a path that climbs out.
- `ReferenceServer.test_1_pipeline_plugs_in`: with no builds the state is `none`; after the build row and check run it is `arriving` with `map snapshot` missing; after the snapshot it is `fresh` and the status line is all clear.
- In production the monitor page was opened signed in against real rows and read section by section: build health, pipeline, API health, storage with the prune plan, alerts.

**Not in the reference server:** per-day sign-in and save series, storage sizes, the prune action itself (the plan is in `monitor.py`), crash reports.
