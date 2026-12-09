# Dune Runner: performance

## Budget

Target: 60 fps at 1080p on a mid-range laptop GPU = **16.6 ms per frame**. Keep 2 ms spare.

| Part | Budget (ms) |
|---|---|
| Terrain + dressing | 5.0 |
| Buildings + props | 3.0 |
| Sky + lighting | 1.0 |
| Post-processing | 1.5 |
| Scripts + physics | 2.0 |
| Spare | 2.0 |

## Measurements

Always say how it was measured and whether you saw it.

| Date | Build | Pose | Frame (ms) | Draw calls | Basis | Note |
|---|---|---|---|---|---|---|
| 2026-12-09 | 0.4.2 | oasis_noon | 15.1 | 410 | reported | worker's profiler capture; not yet seen |
| 2026-12-09 | 0.4.2 | dunes_dusk | 11.8 | 230 | seen | read from the profiler myself |
