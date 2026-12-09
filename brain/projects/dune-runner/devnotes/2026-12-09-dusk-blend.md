# 2026-12-09: dusk blend

- Blend window 10:00 to 14:00 looked best; 11:00 to 13:00 still showed a faint step in the pop test (step 2.9x neighbours, under the 3x line but visible).
- The pop test range on the full day is about 0.62 of full brightness, so 2.5% is about 0.016.
- `sky/duskBlend` default 1. Setting it to 0 brings back the old flash exactly (checked, frame 072).
- Restore point rp/0.4.2 made before the build.
