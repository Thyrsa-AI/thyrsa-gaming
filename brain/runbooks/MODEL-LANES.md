# Model lanes

Which AI model or worker does which kind of job, and how much each may spend. The conductor sends work down the cheapest lane that can do it well, and checks the result before it counts.

Fill in your own models and numbers. The example below shows the shape.

| Lane | Who | Good for | Not for | Budget cap |
|---|---|---|---|---|
| Conductor | Your strongest model (e.g. Claude in Claude Code) | Planning, hard code, reviews, judging shots, final reports | Bulk renames, first drafts of boilerplate | <your weekly cap> |
| Worker A | A cheaper coding model or agent | Scoped code tasks with a clear spec and a test | Decisions, anything visual to judge | <cap per day> |
| Worker B | A low-cost text model | Summaries, frame-by-frame notes, tagging assets | Code that ships unreviewed | <cap per day> |
| Images | An image model | Concept sheets, texture ideas | Final assets without review | <cap per month> |
| Scripts | Headless Blender, ffmpeg, Python | Anything repeatable | - | free |

## Rules

- A worker's output is **reported** evidence until the conductor has looked at it.
- One job, one lane. Do not send the same job to two workers "to compare" unless the person asks.
- When a lane is over budget or down, write it in the **Lanes** line of the IN-FLIGHT entry so the next session knows before it starts.
- Move a job to a stronger lane only after the cheaper lane has visibly failed at it.
