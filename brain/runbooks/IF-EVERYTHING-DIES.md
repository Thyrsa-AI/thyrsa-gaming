# If everything dies

Recovery checklist for a lost machine, disk or repo. Work top to bottom. Fill in the placeholders for your setup **now**, while things work.

## Before it happens

- [ ] The game repo is pushed to a private remote: `<your-private-remote>`.
- [ ] `journal.db` is backed up daily outside the machine: `<your-backup-location>`.
- [ ] Big binaries are in object storage with a manifest in git: `<your-bucket>`.
- [ ] Keys are in a password manager, not only in files on one machine.
- [ ] This file and `brain/` are in the repo.
- [ ] You have restored from the backup once, on purpose, and it worked.

## Recovery

1. **Stop.** Do not run builds or scripts that write into a half-restored project.
2. **Keys:** rotate any key that was on the lost machine. Then put fresh keys in files outside the repo on the new machine.
3. **Repo:** clone `<your-private-remote>` into `~/my-game`.
4. **Journal:** copy the newest `journal.db` backup into place; run `thyrsa-journal list builds` and check the last build matches what you remember.
5. **Binaries:** pull assets from object storage using the manifest. Spot-check hashes on three files.
6. **Tools:** install Python 3.9+, the journal (`pip install -e <path-to>/thyrsa-gaming/journal`), the Unity version in `ProjectSettings/ProjectVersion.txt`, Blender, ffmpeg, gitleaks.
7. **Hooks:** `tools/install_hooks.sh`.
8. **Build:** one full run of `tools/unity_build.sh` and the checks. Compare shots with the last good run in `brain/ops/game-checks/`.
9. **Record** what happened in the journal (an issue with what was lost and what was restored) and a new top entry in `brain/context/IN-FLIGHT.md`.

## What you can lose without pain

- `Library/`, `Temp/`, build outputs: Unity regenerates them.
- Old check-shot runs older than the last few builds.
