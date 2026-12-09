# 6. Scoring

"It looks good" does not move a project forward. A score per axis, from what you saw, with the next step written down, does.

## Axes

Pick 5 to 8 axes per kind of piece and keep them fixed. An example set for a world piece (a town, a biome, the sky):

| Axis | Ask |
|---|---|
| Speed / performance | Does it hold the target frame time on the target machine? |
| Visual | Composition, colour, materials. Does it look finished? |
| Animation | Does anything move? Does it move well? |
| Realism | Scale, weathering, light behaving like light |
| Faithfulness | Does it match the brief or the source the person asked for? |
| Story / life | Does it feel lived in? Is there something to notice? |
| Sky + day/night | Dawn, noon, dusk, night, **and the transitions between them** |

## How to score

1. **Score from what you SAW.** Open the shots at full size, watch the time-lapse, play it. A worker's summary or a log is `reported`, and the journal records which it was.
2. **Score each axis out of 10.** Use halves. Do not round up.
3. **Average** the newest score per axis: `thyrsa-journal score <piece>`. `all_seen` must be true before you call a score final.
4. **Write the next step for every axis below 9.5**: the one concrete change that would raise it. "Better lighting" is not a step. "Scale noon sun by 0.72 at high elevation" is.
5. **Target 9.5.** Keep working the lowest axis first.

```bash
thyrsa-journal add scores piece=oasis axis=visual score=8 basis=seen build=0.4.2 \
    next_step="vertex-colour dirt in the palm trunks"
thyrsa-journal add scores piece=oasis axis=sky-day-night score=8.5 basis=seen build=0.4.2 \
    next_step="twilight glow band from -14 to +2 degrees"
thyrsa-journal score oasis
```

Keep the table for the current pieces in `brain/projects/<game>/PLAN-9.5.md`.

## Rules

- **Never make a one-way change to chase a score.** Every raise goes behind a slider or a restore point, so it can be undone if the person disagrees.
- **A score can go down.** If the new build looks worse, score it lower and say why.
- **The person's verdict wins.** If they say 7 and you said 9, record their 7 and learn what you missed.
- **Same conditions each time.** Score from the same check-shot poses and the same time-lapse, so builds are comparable.
