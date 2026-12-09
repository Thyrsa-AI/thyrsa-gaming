# Twilight that feels real

## Problem

Night arrived the moment the sun touched the horizon: bright, then dark, in a few game minutes. Real twilight lasts much longer, and the sky glows warm low down after sunset.

The night weight was tied to sun elevation 0 degrees, so everything happened at once.

## What we ruled out

- **Slowing the whole day clock.** Longer dusk, but also a longer, boring afternoon.
- **More bloom.** Brightened the sun disc; did nothing for the sky after sunset.

## Fix

1. **Extend the night threshold below the horizon.** Fade from day to night over roughly **-14 to +2 degrees** of sun elevation, not at 0:

   ```csharp
   float night = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-14f, 2f, sunElevationDeg));
   ```

2. **Add a short glow band.** A bump in elevation, strongest just around and after sunset, tinting the horizon from warm orange to rose to violet as the sun sinks:

   ```csharp
   static readonly TuneVar Glow = Tune.T("sky", "glowBand", "twilight glow strength (0 = off)", 0.6f, 0f, 1.5f);

   float e = sunElevationDeg;
   float band = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(-10f, -3f, e))
              * (1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(2f, 8f, e)));
   Color warm = new Color(1.00f, 0.55f, 0.25f), rose = new Color(0.95f, 0.45f, 0.55f), violet = new Color(0.45f, 0.35f, 0.70f);
   float t = Mathf.InverseLerp(4f, -8f, e);                       // 0 near the horizon, 1 deep below
   Color glow = t < 0.5f ? Color.Lerp(warm, rose, t * 2f) : Color.Lerp(rose, violet, (t - 0.5f) * 2f);
   horizonColor += glow * band * Glow.v;
   ```

Both values are sliders, so the old behaviour is `glowBand = 0` and the old threshold is one change away.

## How to prove it

- Time-lapse of the full day; watch the 20 frames around sunset and sunrise at full size.
- Pop test must stay clean (`tools/pop_test.py --cyclic`). A glow band that switches on suddenly is itself a pop.
- Score the "sky + day/night" axis from what you saw, and note the next step.
