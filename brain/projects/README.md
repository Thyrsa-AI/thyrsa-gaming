# projects/

One folder per game, named in lower case with dashes: `projects/dune-runner/`. Copy `dune-runner/` as the starting skeleton for a new game, then replace its example content.

Each project folder holds the same files, so an AI can find things without searching:

| File | Holds |
|---|---|
| `README.md` | What is in the folder |
| `PROJECT-CHARTER.md` | What the game is; the person's standing decisions |
| `STATE.md` | NOW block for this game |
| `PLAN-9.5.md` | Score table, next step per axis |
| `MAPS.md` | Areas, sizes, how they connect |
| `ASSETS-CATALOG.md` | Every asset: source, licence, status |
| `MODEL-INVENTORY.md` | 3D models: tris, LODs, collision, where used |
| `PERF.md` | Frame-time budgets and measurements |
| `LORE.md` | World facts the game must stay true to |
| `concepts/` | Option sheets, with the pick noted |
| `devnotes/` | Dated working notes |

The active project is named at the top of `../STATE.md`.
