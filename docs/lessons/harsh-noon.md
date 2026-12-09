# Harsh noon

## Problem

At midday the desert looks blown out: white sand, hard black shadows, no colour. Dawn and dusk look fine. Lowering the sun intensity everywhere fixes noon but makes the mornings dull.

## What we ruled out

- **A global intensity cut.** Fixes noon, ruins dawn and dusk.
- **Exposure only.** Darkens the whole frame including the shadows, which were already too dark.
- **Changing the sand texture.** The texture was fine at other hours.

## Fix

Scale the sun intensity and the ambient colours down by a smoothstep of **sun elevation**, so only high sun is affected:

```csharp
static readonly TuneVar NoonSun = Tune.T("sky", "noonSun", "sun multiplier at high sun (1 = off)", 0.72f, 0.4f, 1f);
static readonly TuneVar NoonAmb = Tune.T("sky", "noonAmbient", "ambient multiplier at high sun (1 = off)", 0.8f, 0.4f, 1f);

float k = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(35f, 70f, sunElevationDeg));   // 0 below 35 deg, 1 above 70 deg
sun.intensity       = baseSunIntensity * Mathf.Lerp(1f, NoonSun.v, k);
RenderSettings.ambientSkyColor     = baseSky     * Mathf.Lerp(1f, NoonAmb.v, k);
RenderSettings.ambientEquatorColor = baseEquator * Mathf.Lerp(1f, NoonAmb.v, k);
RenderSettings.ambientGroundColor  = baseGround  * Mathf.Lerp(1f, NoonAmb.v, k);
```

The sun drops more than the ambient (x0.72 against x0.8), so the shadows lift relative to the lit areas.

## How to prove it

- Check shots at the same pose at 07:00, 12:00 and 18:00, before and after. Noon should change; dawn and dusk should be pixel-identical or nearly so.
- Run the pop test on the time-lapse. The smoothstep must not add a pop.
- Score the "sky + day/night" and "visual" axes from the shots.
