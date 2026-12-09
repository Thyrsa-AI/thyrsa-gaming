# Day/night pops

## Problem

The sky and ambient light jump colour in one frame around sunrise and sunset. In play it is easy to miss; in a time-lapse it is an obvious flash.

The cause was a boolean palette switch:

```csharp
var pal = hour < 12f ? morningPalette : eveningPalette;   // flips in one frame
```

Both palettes were tuned to look right on their own, but where they meet (noon, or wherever the threshold sits) the colours differ, so the switch pops.

## What we ruled out

- **Fog colour.** Turned fog off; the jump was still there.
- **Exposure / tonemapping.** Locked exposure; still there.
- **Frame-rate hitch.** The frame times around the jump were normal.

## Fix

Blend the palettes with a smooth weight instead of choosing one:

```csharp
float w = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(10f, 14f, hour));   // 0 = morning, 1 = evening
Color sky = Color.Lerp(morningPalette.sky, eveningPalette.sky, w);
Color amb = Color.Lerp(morningPalette.ambient, eveningPalette.ambient, w);
```

Put it behind a slider so the old behaviour is one value away:

```csharp
static readonly TuneVar DuskBlend = Tune.T("sky", "duskBlend", "0 = old switch, 1 = smooth blend", 1, 0, 1);
if (DuskBlend.v < 0.5f) w = hour < 12f ? 0f : 1f;
```

## How to prove it

1. Render a time-lapse of a full day: 144 frames, one every 10 game minutes (`-checkshots <folder> -timelapse 144`).
2. Run `python3 tools/pop_test.py <folder> --cyclic`.
3. The test takes mean brightness per frame. A step between two frames is a **pop** if it is more than **2.5% of the day's range** and more than **3 times the larger neighbouring step**. A smooth sunset has big but steady steps; a pop stands out from its neighbours.
4. Before the fix: one pop at the switch. After: exit 0. Watch the video too, and log both as evidence.
