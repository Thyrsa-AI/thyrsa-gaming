# 3. The Unity build loop

One script builds the game: `tools/unity_build.sh`. It is a template. Fill in the marked placeholders once, then never build any other way.

## What the script does, in order

1. **Takes the lock.** Only one build runs on a machine at a time (`flock` on a lock file). A second build exits at once.
2. **Refuses if the editor or the game is open** on that machine. An open editor holds the project's `Temp/UnityLockfile` and fights a batch build over the Library folder. A running game holds files the build wants to overwrite.
3. **Compile gate.** Opens the project in batch mode with no build, waits for it to compile, and reads the log. Any `error CS` line stops the build.
4. **Stale-error guard.** Unity sometimes reports a compile error that is already fixed, because the Library still holds the old result. Before trusting a failed gate, the script clears the generated script assemblies (`Library/ScriptAssemblies`) and runs the gate once more. If the errors come back, they are real.
5. **On failure**, pulls the real `error CS` lines into `build-errors.txt` and adds an issue to the journal. Nobody reads a 40,000-line log to find them.
6. **Builds** in batch mode through a build method: `Thyrsa.Gaming.Editor.BuildScript.Build` from the Unity package, or your own. It builds the scenes ticked in the build settings into `$THYRSA_BUILD_OUT` and exits 1 on failure. The script checks the exit code **and** the log, because either alone can lie.
7. **Build stamp.** The `BuildStamp` editor step writes the version and UTC time into a Resources text asset, so a screenshot or bug report can say exactly which build it came from.
8. **Logs the build** in the journal as `reported` (a log said so). It becomes `seen` only after someone looks at the result.

Run it:

```bash
UNITY="<path-to-unity-editor>" PROJECT=~/my-game VERSION=0.4.2 tools/unity_build.sh
```

## Check shots

A build that compiles can still look wrong. `CheckShots` (in the Unity package) renders the same camera poses after every build:

```bash
./DuneRunner -checkshots checks/0.4.2 -screen-width 1920 -screen-height 1080
```

It moves the camera through the poses you listed in the inspector (name, position, rotation, optional hour of day), waits a few frames for lighting to settle, saves `shot_00_oasis_noon.png`, `shot_01_dunes_dusk.png` and so on, writes `done.txt`, and quits. Compare them with the previous build's shots, side by side, at full size.

Run the player with a window. `-batchmode -nographics` renders nothing.

**Flat names.** If your copy-back from the build machine copies only the top level of a folder, subfolders get lost. Put everything in one folder with descriptive flat names (`shot_03_canyon_night.png`), not `canyon/night.png`.

## Shot plan: core plus focus

One flat list of poses grows forever and keeps photographing finished work. Once you have more than a handful, give `CheckShots` a **shot plan** instead (a JSON text asset; sample in `unity/com.thyrsa.gaming/Samples~/check_shots.example.json`):

- **core**: about 20 fixed views sorted by area, taken every build, each with its frame time (`c03-town-gate.png`)
- **focus**: 4 to 6 views of the piece you are working on now (`f-canyon-bridge-side.png`)
- **retired**: a finished piece's views stay in the file and stop running

```bash
python3 tools/shot_plan.py                       # what the next build takes
python3 tools/shot_plan.py focus canyon-bridge   # point the focus at a set
python3 tools/shot_plan.py retire canyon-bridge  # the piece is done
python3 tools/shot_sheets.py checks/0.4.2        # sheets: two builds ago | last build | this build (needs Pillow)
python3 tools/check_retention.py checks archive --keep 5          # dry run; add --apply to pack older runs
```

`shot_sheets.py` writes one picture per area plus `00-overview.jpg`, the one picture to open first. Why this split: [the lesson](lessons/check-shots-core-focus.md).

## After the build: send it to the studio

```bash
tools/studio_after_build.sh 0.4.2 checks/0.4.2 Assets/Resources/DuneRunner/bld
```

Sends the build row, the check run, any `snapshot-<map>.json` in the run folder and the asset catalogue to your [studio backend](08-studio-backend.md). Every push is one printed line and never fails the build.

## Time-lapse of a full day

With a time-of-day callback set, `CheckShots` can also render a fixed pose at 144 evenly spaced hours (one frame every 10 game minutes) as `frame_000.png` to `frame_143.png`:

```bash
./DuneRunner -checkshots checks/0.4.2 -timelapse 144
tools/timelapse.sh checks/0.4.2 checks/0.4.2/day.mp4
```

Watch the video. Day/night bugs that no single screenshot shows (a colour jump at sunset, a black frame at midnight, a light that switches on too late) are obvious in six seconds of video.

## Pop test

Watching is not enough for small jumps, so test them automatically:

```bash
python3 tools/pop_test.py checks/0.4.2 --cyclic
```

It computes the mean brightness of every frame and flags a **pop** where the step between two frames is more than 2.5% of the whole day's range **and** more than 3 times the larger neighbouring step. Smooth sunsets have large but steady steps; a pop is one step that is much bigger than the steps around it. Exit 1 on any pop. See [the day/night pops lesson](lessons/day-night-pops.md).

## One machine at a time

- If you have a build machine and a work machine, build on one of them at a time. Two machines writing the same output folder (or the same synced project) corrupt each other.
- Never build while the editor or the game is open on the build machine. The script checks, but do not rely on it alone.
- Close the editor before you pull changes that touch packages or project settings.

## When it fails

1. Read `build-errors.txt`, not the whole log.
2. Search the journal for the error text: `thyrsa-journal search CS0246 TerrainTiles`.
3. Fix, rebuild, and record what you ruled out on the issue.
