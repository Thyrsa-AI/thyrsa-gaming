# Day/night pops (summary)

Journal: lesson "boolean palette switch pops". Full write-up: `docs/lessons/day-night-pops.md`.

- **Problem:** A morning/evening palette chosen by a boolean flips in one frame.
- **Ruled out:** fog colour, exposure, frame hitches.
- **Fix:** blend the palettes with a smoothstep weight, behind a slider.
- **Prove it:** 144-frame time-lapse + `tools/pop_test.py --cyclic` exits 0.
