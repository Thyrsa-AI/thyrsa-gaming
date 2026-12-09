# Check shots: core plus focus

## Problem

Check shots started as one list of camera poses. Every new piece of work added a few poses to it, and nothing ever took one away. The list only grew: each build photographed more and more work that was already finished, the pictures that mattered for the current piece were buried among them, and the frame-time average moved from build to build simply because the list had changed.

## What we ruled out

- **Cutting the list by hand.** The views that get cut are the ones of finished areas, which are exactly the views that catch a change breaking something far from where the work is.
- **A separate pose list per piece of work.** Then the whole-game views stop being taken while a piece is in progress.
- **Taking everything and looking at a sample.** A sample is the pictures a problem is not in.

## Fix

Split the list by purpose, in one data file (a **shot plan**):

- **Core:** about 20 fixed views, sorted by area, taken **every** build, each with its frame time. They never change, so they can be compared build after build and their average means something.
- **Focus:** 4 to 6 views of the piece being worked on now: both sides, end-on, a high three-quarter view, a person-height view, one in context. Only the focus set named in the plan runs.
- **Retired:** when a piece is done, its focus set is retired. It stays in the file and stops running. If the piece is reopened, its views come back with one command.

```json
{ "focus": "canyon-bridge",
  "sets": [ { "name": "core", "run": "core", "shots": [ { "id": "approach", "area": "overview", "cam": [0, 40, -400], "look": [0, 10, 0] } ] },
            { "name": "canyon-bridge", "run": "focus", "shots": [ { "id": "side", "area": "canyon-bridge", "cam": [-80, 6, 300], "look": [0, 10, 320] } ] },
            { "name": "oasis", "run": "retired", "shots": [] } ] }
```

```bash
python3 tools/shot_plan.py                      # what the next build will take
python3 tools/shot_plan.py focus canyon-bridge
python3 tools/shot_plan.py retire canyon-bridge
python3 tools/shot_sheets.py checks/0.4.2       # one sheet per area: two builds ago | last build | this build
```

File names carry the purpose (`c03-town-gate.png`, `f-canyon-bridge-side.png`), so a folder listing already reads as core then focus. Sheets put this build beside the last two, so "what changed" is one picture per area instead of sixty files.

## How we proved it

- `shot_plan.py` prints how many pictures the next build takes. With a fixed core and one small focus set, that number stops growing with the age of the project.
- With the same core cameras every build, frame times are comparable: the [performance](../studio/performance.md) and [monitoring](../studio/monitoring.md) patterns are built on the core set for that reason.
- `tests/test_studio.py` `ShotPlan` runs add, focus and retire against the sample plan and checks the picture count and the state of every set.
- Not measured: how many regressions the split has caught. That is a claim we cannot yet back with a number.
