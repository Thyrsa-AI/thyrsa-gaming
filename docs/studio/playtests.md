# Playtests

Feedback per build: who played, what they said, how it rated.

## Data model

| Table | Fields |
|---|---|
| `playtests` | `id`, `title`, `build` (the build that was played), `held_at`, `testers` (names), `minutes` |
| `feedback` | `id`, `playtest_id`, `tag` (bug / feel / idea / praise), `rating` (1 to 5), `text`, `by_name`, `area` (where in the game), `status`, optional clip or picture reference |

## API contract

```http
POST /v1/studio/playtests/feedback
{ "playtest": "friday-0.4.2", "build": "0.4.2", "tag": "feel", "rating": 3,
  "text": "The buggy slides too long after braking on the dune crest.", "by": "tester-2", "area": "desert/dune-sea" }
```

An in-game feedback key can post straight to this door with the build stamp and the player's position attached, so a note arrives already tied to a build and a place.

## Rules

- **Four tags, on purpose:** bug (something is broken), feel (how it plays or reads), idea (a suggestion), praise (something that works). Praise is data: it says what not to break.
- **The tester's words stay word for word.** Same rule as [requests in the journal](../01-method.md).
- **The summary per build is computed:** notes by tag, average rating, open notes. Comparing two builds' summaries is the quickest read on whether a change helped.
- **Every note names its build.** Feedback without a build cannot be acted on: nobody knows whether it is already fixed.
- Tester names are untrusted text; a note may be anonymous.

## How we proved it

A pattern from our own backend (pure summary functions with unit tests). **Not** in this repo's reference code yet.
