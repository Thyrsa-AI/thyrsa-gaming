# Dune Runner: project charter

## What the game is

A calm, third-person desert exploration game. The player crosses a dune sea between an oasis town and a canyon, finds old way-markers, and watches a full day pass in about 24 real minutes. No combat. The light is the main character.

- Engine: Unity 6, URP.
- Target: a mid-range laptop GPU at 60 fps, 1080p.
- Team: one developer (the person) directing; an AI conductor; cheaper workers for bulk jobs.

## Standing decisions

These hold until the person changes them. Each links to its decision file.

| Date | Decision | File |
|---|---|---|
| 2026-12-01 | Desert only: no snow, no jungle, no water beyond the oasis pool | `../../decisions/2026-12-01-desert-only.md` |
| 2026-12-01 | The day cycle runs 24 real minutes; no skipping time | same file |
| 2026-12-03 | Painted-realistic look: real light, hand-tuned colour; not photoreal, not cartoon | (example) |

## Out of scope

- Multiplayer.
- Combat or health bars.
- Publishing to a store until the person says so.

## How work is judged

- Every piece is scored on the seven axes in `PLAN-9.5.md`, from what was seen.
- Target 9.5 on every axis. The person's verdict overrides.
