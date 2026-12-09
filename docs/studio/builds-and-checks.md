# Builds and check runs

A build that compiles can still look wrong or run slowly. After every build the pipeline sends one **check run**: the views it photographed, how long a frame took at each, the contact sheets, the errors. The Builds door draws it and can put any two builds side by side.

Rules: [`api/studio/checks.py`](../../api/studio/checks.py). Capture side: [`CheckShots`](../03-unity-build-loop.md) with a shot plan, and [`tools/shot_sheets.py`](../../tools/shot_sheets.py).

## Data model

| Table | Fields |
|---|---|
| `builds` | `id` (the sender's: `0.4.2`), `number`, `version`, `result` (free text: `walk PASS; pop test PASS`), `at` |
| `check_runs` | `id` (the sender's), `build_id`, `result` (`PASS` / `FAIL` / `PARTIAL`), `data` (JSON below), `at` |
| `check_images` | `run_id`, `kind` (shot / sheet / film), `name`, where the file is. Server side only |

A shot:

| Field | Meaning |
|---|---|
| `name` | The **camera's stable name**. Two builds are compared by it. Extension and letter case are ignored, so `Gate.PNG` matches `gate.jpg` |
| `set` | `core` = taken every build. Any other name is a focus set (the piece being worked on) |
| `role` | `view`, `overview` (may be the build's thumbnail), `plan`, `diff` |
| `area` | Groups views on a sheet: `town`, `desert` |
| `ms` | Frame time at that view. Leave it out when not timed; never send 0 |

## API contract

```http
POST /v1/studio/builds
Authorization: Bearer <studio key>

{ "id": "0.4.2", "number": 42, "version": "0.4.2", "result": "walk PASS; pop test PASS" }
```

```http
POST /v1/studio/builds/checks

{ "id": "run-0.4.2", "build": "0.4.2", "result": "PASS", "runner": "unity-player",
  "summary": "26 views, core average 15.1 ms",
  "shots": [
    { "name": "c01-overview-approach.png", "set": "core", "role": "overview", "area": "overview", "ms": 14.2 },
    { "name": "c02-town-gate.png", "set": "core", "area": "town", "ms": 16.0 },
    { "name": "f-canyon-bridge-side.png", "set": "canyon-bridge" } ],
  "sheets": [ { "name": "00-overview.jpg", "views": 26 } ],
  "errors": [],
  "timelapse": { "name": "day.mp4", "frames": 144 } }
```

```json
{ "ok": true, "check_run": "run-0.4.2", "shots": 3,
  "speed": { "n": 2, "avg": 15.1, "worst": 16.0, "worst_name": "c02-town-gate.png" } }
```

```http
GET /v1/studio/builds/compare?a=0.4.1&b=0.4.2
```

```json
{ "ok": true, "both": 3, "only_a": 0, "only_b": 0, "avg_delta": 1.5,
  "pairs": [ { "key": "c01-overview-approach", "delta": 1.5, "delta_text": "+1.5 ms",
               "a": { "name": "c01-overview-approach.png", "ms": 14.0 },
               "b": { "name": "c01-overview-approach.png", "ms": 15.5 } } ] }
```

## Rules

- **The build row goes first.** A check run that names an unknown build is refused (`422 unknown_build`), so a run can never float free.
- **Same id replaces.** Re-running the checks for a build overwrites its run.
- **Verdict from free text.** A build's result line is whatever the build script wrote. `PASS` and `FAIL` in the same line is `PARTIAL`; a line that says neither falls back to the check run's own result; otherwise `NONE`. Whole words only: `bypass` is not a pass.
- **Speed uses timed views only.** A view without `ms` was not timed and is left out of the average, not counted as zero. Trends use the `core` set only, because focus sets come and go and would move the average for no reason.
- **Thumbnail order.** The first `overview` picture, else the first core view, else the first view. Never a plan or a diff.
- **Compare by camera name.** A's order first, then what only B has. `delta` is B minus A; it is null unless both sides were timed. Under 0.05 ms reads as "same".
- **Sheets are made once, by the pipeline.** One picture per area: this build next to the last two. The backend stores and shows them; it does not rebuild them.
- **Retention.** Check pictures are the heaviest thing a studio stores. Keep the newest N runs whole, move the rest to trash: see [monitoring](monitoring.md) and [`tools/check_retention.py`](../../tools/check_retention.py).

## How we proved it

- `tests/test_studio.py` `CheckRuns`: verdict words, compare with a renamed extension and a case change, a view only one build has, untimed views, thumbnail order.
- `ReferenceServer.test_1_pipeline_plugs_in`: a check run sent before its build row is refused; two builds are pushed through `tools/studio_push.py`; compare answers `+1.5 ms` on the matched cameras.
- In production we opened a real build's page signed in and looked at its sheets, its shots by set and its speed bars. One finding only a person could make: in a full-page screenshot the lazy-loaded sheets were black tiles. That was the capture, not the page. Viewport-sized screenshots showed every sheet.

**Not in the reference server:** picture storage and the media route, the web pages, restore points.
