# Performance

Frame time **per view, across builds**, from the check runs the pipeline already sends. Nothing is typed in by hand.

## Data model

No new tables. Each check run has one `ms` per timed camera ([builds and check runs](builds-and-checks.md)). A view's series is that camera's `ms` in every run of a window, matched by camera name (extension and case ignored); `null` where a build did not time it.

```json
{ "key": "c02-town-gate", "set": "core", "area": "town",
  "points": [15.8, 16.0, null, 16.1, 19.4],
  "last": 19.4, "prev": 16.1, "best": 15.8, "worst": 19.4, "delta": 3.3, "pct": 20.5 }
```

## Rules

- **Time the same views every build.** A frame-time average over a changing set of cameras measures the set, not the game. That is what the `core` set is for.
- **Measure at the view, with vsync off,** after a few frames to settle, averaged over a fixed number of frames. `CheckShots` does this for every core view when it runs a shot plan.
- **A gap breaks the line.** A build that did not time a view is `null`, never 0 and never the previous value carried forward.
- **Sort by what hurts now:** core first, then the newest frame time, slowest first. "Worst views" is the top of that list.
- **Regression between two builds** is per view: `delta` in ms and percent against the last timed value. The build-wide rule (newest build against the average of the five before) lives in [monitoring](monitoring.md).
- Show ms, with frames per second beside it (`1000 / ms`). Milliseconds add up; frames per second do not.

## How we proved it

`compare_runs` and `speed` in [`api/studio/checks.py`](../../api/studio/checks.py) and `frame_regression` in [`monitor.py`](../../api/studio/monitor.py) are covered by `tests/test_studio.py`; `GET /v1/studio/builds/compare` returns the per-view deltas. The per-view series over a window is described here as a pattern and is **not** in the reference code.
