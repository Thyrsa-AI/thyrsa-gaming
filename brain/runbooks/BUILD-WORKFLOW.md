# Build workflow

From a request to a scored build. Details: `docs/01-method.md` and `docs/03-unity-build-loop.md`.

1. **Log the request** word for word: `thyrsa-journal add requests quote="..." area=...`
2. **Search** the journal for the area and read rejected causes: `thyrsa-journal search <words>`.
3. **State done + proof** in one line (e.g. "dusk has no pop: pop_test exit 0 on 144 frames, frames 60-90 seen").
4. **Concepts** if visual or open: 2 to 4 options, the person picks. Note it in `projects/<game>/concepts/README.md`.
5. **Close the editor and the game** on the build machine.
6. **Restore point:** `tools/restore_point.sh save <version> "<what>"`.
7. **Change behind a slider:** `Tune.T(group, key, desc, default, min, max)`.
8. **Build:** `UNITY=<path-to-unity-editor> PROJECT=<your-unity-project> VERSION=<version> tools/unity_build.sh`.
   - Compile errors: read `build-errors.txt`, search the journal, fix, go to 8.
9. **Checks:** run the player with `-checkshots brain/ops/game-checks/<game>-<version> -timelapse 144`, then
   `tools/timelapse.sh <run-folder> <run-folder>/day.mp4` and `python3 tools/pop_test.py <run-folder> --cyclic`.
10. **Look** at the shots at full size and watch the video. Write `notes.md` (the run report) and `RESULT.txt` in the run folder.
11. **Record:** evidence (`seen` / `reported` / `failed`), scores with next steps, update `projects/<game>/STATE.md` and `PLAN-9.5.md`.
12. **If rejected:** `tools/restore_point.sh revert <previous-version>`, or set the slider back. Log the rejected cause.
