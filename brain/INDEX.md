# Brain index

A map of every folder and what lives in it.

```
brain/
  START-HERE.md          read order and rules (read first)
  INDEX.md               this map
  ARCHITECTURE.md        how brain, journal, MCP, API, Unity, Blender and the build machine fit together
  STATE.md               which project is active + its NOW block
  PLAN-9.5.md            score table template (copy into each project)

  context/               session-to-session memory
    IN-FLIGHT.md         living handoff, newest entry on top
    RESUME.md            one paragraph a new session needs to restart
    archive/             old IN-FLIGHT entries, moved here, never deleted

  projects/<game>/       one folder per game (example: dune-runner/)
    README.md            what is in this folder
    PROJECT-CHARTER.md   what the game is; the person's standing decisions
    STATE.md             NOW block for this game
    PLAN-9.5.md          score table, next step per axis
    MAPS.md              areas, sizes, how they connect
    ASSETS-CATALOG.md    every asset: source, licence, status
    MODEL-INVENTORY.md   3D models: tris, LODs, collision, where used
    PERF.md              frame-time budgets and measurements
    LORE.md              world facts the game must stay true to
    concepts/            option sheets; the pick noted
    devnotes/            dated working notes

  decisions/             one file per decision: date, the person's words, what it settles
  lessons/               cross-project lessons (details live in the journal)
  runbooks/              how to do recurring jobs
    BUILD-WORKFLOW.md    the build loop, step by step
    IF-EVERYTHING-DIES.md recovery checklist
    MODEL-LANES.md       which AI or worker does which job, and budget caps
  ops/game-checks/       one folder per build run: shots, report, RESULT.txt, time-lapse
  security/              what never goes in git; key handling
  inbox/                 raw notes and feedback waiting to be sorted
  queue/                 sorted work waiting its turn
```

## Where does a new thing go?

| You have | Put it in |
|---|---|
| Something the person asked for | The journal (`requests`), word for word |
| A decision the person made | `decisions/<date>-<topic>.md` |
| A bug and the causes ruled out | The journal (`issues`) |
| A technique that worked | The journal (`lessons`); a summary in `lessons/` if it applies to more than one game |
| A loose note or screenshot from the person | `inbox/` |
| A task ready to be done later | `queue/` |
| The end of a session | A new top entry in `context/IN-FLIGHT.md` |
