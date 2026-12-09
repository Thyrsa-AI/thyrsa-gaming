# Roadmap and milestones

Milestones whose progress is **computed**, with each item tied to the build that delivered it.

## Data model

| Table | Fields |
|---|---|
| `milestones` | `id`, `key`, `title`, `summary`, `target_on` (a calendar day), `status` (planned / active / done / dropped), `items` (JSON) |

```json
{ "key": "vertical-slice", "title": "Vertical slice", "target_on": "2030-03-01", "status": "active",
  "items": [ { "key": "canyon-bridge", "text": "Canyon bridge crossable", "done": true, "build": 42, "done_at": "2030-01-15" },
             { "key": "sandstorm", "text": "Sandstorm weather", "done": false } ] }
```

## API contract

```http
POST /v1/studio/roadmap/items
{ "milestone": "vertical-slice", "item": "sandstorm", "done": true, "build": 43 }
```

The build job can tick an item when the build that delivers it passes. An item may be named by its key, by position (`#2`) or by its exact text.

## Rules

- **Progress, lateness and "what is next" are computed, never stored.** Progress = ticked items over all items. There is no percentage field to forget to update.
- **Every item ticked means finished,** even when nobody has set the status to done. A finished milestone is never "late".
- **Late** = past its target day and not finished. **Soon** = within 14 days. Dropped milestones do not count towards overall progress.
- **Item keys are written down the first time an item is saved** and never change, so rewording an item does not break the link to its build.
- Ticking stamps `done_at`; unticking clears it.

## How we proved it

This page is a pattern from our own backend, where the rules above are pure functions with unit tests. It is **not** in this repo's reference code yet.
