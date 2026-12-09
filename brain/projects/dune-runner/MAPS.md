# Dune Runner: maps

What areas exist, how big they are, and how they connect. Units are metres; +Z is north.

| Area | Size | Centre | Connects to | Status |
|---|---|---|---|---|
| Oasis town | 300 x 300 | (0, 0) | Dune sea (south gate) | built, scoring |
| Dune sea | 2000 x 1200 | (0, -900) | Oasis, canyon | terrain built, dressing in progress |
| Canyon | 400 x 1500 | (900, -1600) | Dune sea (east) | blocked out |

## Rules

- Streamed in 250 m tiles; at most 9 tiles loaded.
- Way-markers every 300 to 400 m along the main route, visible from the previous one.
- The player can always see either the oasis palms or the canyon rim, so nobody gets lost.

## Check-shot poses

| Name | Position | Rotation | Hour |
|---|---|---|---|
| oasis_noon | (0, 2, -40) | (5, 0, 0) | 12 |
| dunes_dusk | (0, 30, -700) | (8, 200, 0) | 18.5 |
| canyon_night | (900, 12, -1500) | (0, 160, 0) | 23 |
