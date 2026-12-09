# In flight

The living handoff between AI sessions. **Newest entry on top.** Read only the top entry at the start of a session.

Every entry needs all seven fields. `Paths` lists files relative to the project root in backticks; each must exist. `Proof` says what was SEEN and what was only REPORTED. Check with `python3 tools/handoff_check.py` (exit 0 = good).

Copy this block for a new entry and put it above the newest one:

```
## YYYY-MM-DD HH:MM - <game>: <short title>
**Goal:** <what this push is for, in one sentence>
**State:** <what is done and what is not>
**Next:** <the single next action>
**Paths:** `<file>`, `<file>`
**Proof:** SEEN: <what you looked at yourself>. REPORTED: <what a log, exit code or worker said>.
**Lanes:** <which worker does what next; anything blocked or over budget>
**Open items:** <loose ends, risks, the restore point to fall back to>
```

---

## 2026-12-09 14:20 - Dune Runner: smooth dusk, build 0.4.2
**Goal:** Dawn and dusk blend smoothly with no one-frame colour jump; raise the sky piece towards 9.5.
**State:** Palette blend is in behind slider `sky/duskBlend` (default 1, 0 = old switch). Build 0.4.2 passed the compile gate and built. Check shots and the 144-frame time-lapse rendered; the pop test is clean. Noon is still a little harsh.
**Next:** Add the twilight glow band (docs/lessons/real-twilight.md) behind slider `sky/glowBand`, make restore point 0.4.3, rebuild, re-run time-lapse and pop test.
**Paths:** `brain/projects/dune-runner/STATE.md`, `brain/projects/dune-runner/PLAN-9.5.md`, `brain/ops/game-checks/dune-runner-0.4.2/RESULT.txt`, `docs/lessons/day-night-pops.md`, `tools/pop_test.py`
**Proof:** SEEN: time-lapse frames 060-090 at full size, no jump; shots 00-05 compared side by side with 0.4.1; pop_test exit 0 on 144 frames. REPORTED: build log says "Build succeeded"; not yet played on the second machine.
**Lanes:** Frame review of the next time-lapse to a cheaper worker model; Blender scripts headless on the build machine; nothing blocked.
**Open items:** Dusk colour pick (A or B) waiting on the person. Restore point rp/0.4.1 is the fallback if the blend is rejected.

## 2026-12-07 18:05 - Dune Runner: day/night pop found, build 0.4.1
**Goal:** Find why the sky flashes at sunset.
**State:** Cause found: a boolean morning/evening palette switch. Fog and exposure ruled out (logged on issue #12 as rejected causes).
**Next:** Replace the switch with a smoothstep blend behind a slider.
**Paths:** `docs/lessons/day-night-pops.md`, `tools/pop_test.py`
**Proof:** SEEN: the flash in the time-lapse at frame 072; pop_test flagged step 071->072. REPORTED: none.
**Lanes:** Conductor only; no workers needed.
**Open items:** Restore point rp/0.4.1.
