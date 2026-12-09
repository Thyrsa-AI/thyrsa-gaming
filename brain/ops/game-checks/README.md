# ops/game-checks/

One folder per build run, named `<game>-<version>` (add `-b` for a second run of the same version). Everything for a run sits flat in its folder, so a top-level-only copy from the build machine brings it all back.

```
dune-runner-0.4.2/
  shot_00_oasis_noon.png        check shots (from CheckShots)
  shot_01_dunes_dusk.png
  frame_000.png ... frame_143.png   time-lapse frames
  day.mp4                       tools/timelapse.sh output
  done.txt                      written by CheckShots when it finished
  notes.md                      the run report: what was looked at and what it showed
  RESULT.txt                    one-line verdict + pop test result
```

Images and video stay out of git (they are large and change every build); keep `notes.md` and `RESULT.txt`. Keep the last few runs locally and the rest in object storage.

## RESULT.txt format

```
version: 0.4.2
result: PASS | FAIL
pop_test: clean | <n> pops at <steps>
seen: <what you looked at>
reported: <what only logs said>
```

Example run (text files only): `dune-runner-0.4.2/`.
