# Check run: Dune Runner 0.4.2

Date: 2026-12-09. Machine: the build machine (editor closed). Change under test: smooth dusk palette blend (`sky/duskBlend` = 1).

| Shot | Seen? | What it shows | vs 0.4.1 |
|---|---|---|---|
| shot_00_oasis_noon | yes | Slightly softer noon; shadows lifted | better |
| shot_01_dunes_dusk | yes | Warm amber horizon, no grey band | better |
| shot_02_canyon_night | yes | Unchanged | same |

Time-lapse: watched end to end. No flash at sunset (0.4.1 had one at frame 072).

Pop test: `python3 tools/pop_test.py dune-runner-0.4.2 --cyclic` -> 0 pops, exit 0.

Not checked yet: play on the second machine; frame time at oasis_noon measured by me.
