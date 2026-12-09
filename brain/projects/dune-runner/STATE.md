# Dune Runner: state

## NOW

- **Goal:** Day/night cycle at 9.5 on every axis.
- **Current state:** Smooth dawn/dusk palette blend in behind slider `sky/duskBlend`. Pop test clean. Noon slightly harsh; noon fix (lesson `docs/lessons/harsh-noon.md`) is in with `sky/noonSun` = 0.72 but not yet scored.
- **Last build:** 0.4.2 on 2026-12-09. Built OK (REPORTED by the log). Check shots and time-lapse SEEN. Run folder: `brain/ops/game-checks/dune-runner-0.4.2/`.
- **Scores:** sky 8.6 (all seen: yes). Oasis 8.1 (all seen: no, performance reported).
- **Next action:** Twilight glow band behind `sky/glowBand`, restore point 0.4.3, rebuild, re-check.
- **Waiting on the person:** Pick A or B on the dusk colour sheet.

## Sliders added recently

| Slider | Default | Old behaviour | Added in |
|---|---|---|---|
| `sky/duskBlend` | 1 | 0 (boolean switch) | 0.4.2 |
| `sky/noonSun` | 0.72 | 1 | 0.4.2 |
| `sky/noonAmbient` | 0.8 | 1 | 0.4.2 |
