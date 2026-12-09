# Tuning

Design-time values and presets that a build or a running editor pulls. This is the studio side of the [`Tune`](../../unity/README.md) sliders in the Unity package.

**Tuning is not live ops.** Tuning values are for the team, change many times a day and ship inside a build. [Live config](live-ops.md) is for players, changes rarely and is served to the released game. Keep the data apart even if the editor control is the same.

## Data model

| Table | Fields |
|---|---|
| `tuning_values` | `key` (`buggy.brake_drag`), `type` (number / bool / string / range), `value`, `min`, `max`, `step`, `label`, `group`, `unit`, `note` |
| `tuning_presets` | `key`, `name`, `overrides` (`{key: value}`), `active` |
| `tuning_history` | `key`, `before`, `after`, `by`, `at` |

## API contract

```http
GET /v1/studio/tuning?preset=active
```

```json
{ "ok": true, "preset": "heavy-buggy",
  "values": { "buggy.brake_drag": 0.35, "buggy.top_speed": 42, "sky.duskBlend": 1 } }
```

A build step writes that object to the game's `tune.json`; `Tune` reads it at start-up.

## Rules

- **One typed shape** for every value: key, type, value, min, max, step. That is everything an editor needs to draw the right control and check what was typed.
- **A range value snaps to its step,** counted from `min` and kept inside `min..max`, and prints without float noise.
- **A preset stores only what it changes.** An override equal to the default changes nothing and is not counted. An override left over from a value that no longer exists is reported, not applied.
- **Exactly one preset is active.** What a build reads is the defaults with the active preset on top.
- **Every change leaves a history row,** so a feel that was lost can be found again.

## How we proved it

A pattern from our own backend (pure functions with unit tests). The slider side ships in this repo as [`Tune.cs`](../../unity/com.thyrsa.gaming/Runtime/Tune.cs); the studio side is **not** in the reference code yet.
