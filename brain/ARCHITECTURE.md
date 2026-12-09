# Architecture

How the pieces fit together. Everything runs on your own machines; nothing needs a cloud service except the AI model itself and (optionally) object storage for big files.

```
                         +-----------------------+
                         |       the person      |
                         |  directs and judges   |
                         +-----------+-----------+
                                     |  requests, picks, verdicts
                                     v
+-------------+  reads first  +-------------------+   MCP (stdio)   +------------------+
|   brain/    | <-----------> |   AI conductor    | <-------------> |  journal MCP     |
|  Markdown   |   writes      |  (Claude Code)    |                 |  mcp/server.py   |
|  state,     |   handoffs    +----+---------+----+                 +--------+---------+
|  decisions  |                    |         |                               |
+-------------+                    |         | MCP                           v
                                   |         v                      +------------------+
                     hands off     |   +--------------+             |   journal.db     |
                     bulk jobs     |   | Unity editor |             |  SQLite + FTS5   |
                                   |   | MCP bridge   |             |  no delete       |
                                   v   +--------------+             +--------+---------+
                         +------------------+                                ^
                         | cheaper workers  |                                | HTTP + token
                         | (scripts, drafts,|                       +--------+---------+
                         |  frame review)   |                       |  journal API     |
                         +--------+---------+                       |  api/server.py   |
                                  |                                 +--------+---------+
                                  v                                          ^
          +-------------------------------+     +----------------------------+-----+
          | headless Blender              |     | build machine (one at a time)    |
          | blender -b -P script.py       |---->| tools/unity_build.sh             |
          | -> bld/<name>/<name>.fbx      |     |  lock -> compile gate -> build   |
          |    + _info.json               |     |  -> check shots -> time-lapse    |
          +-------------------------------+     |  -> pop test -> journal row      |
                                                +-----------------+----------------+
                                                                  |
                                                                  v
                                                  brain/ops/game-checks/<run>/
                                                  shots, report, RESULT.txt, day.mp4
```

## The pieces

| Piece | What it does | Where |
|---|---|---|
| **Brain** | Current picture, standing decisions, handoffs. Read first every session. | `brain/` |
| **Journal** | Detailed history: requests, builds, issues + rejected causes, lessons, assets, tools, evidence, scores. No delete. | `journal.db` via `journal/` |
| **Journal MCP** | Lets the AI search and add to the journal. | `mcp/server.py` |
| **Journal API** | Same journal over HTTP for Unity, CI and scripts. Localhost, bearer token. | `api/server.py` |
| **Unity package** | Named sliders, check shots, journal client, import rules, instancing keeper, build stamp. | `unity/com.thyrsa.gaming/` |
| **Unity editor bridge** | An MCP that runs editor C# for inspection and batch edits. | third-party, localhost only |
| **Headless Blender** | Repeatable asset scripts that write meshes and info files. | your `tools/blender/` |
| **Build machine** | Runs the one build script, holds the lock, renders checks. | `tools/unity_build.sh` |
| **Checks** | Shots, time-lapse, pop test, RESULT.txt per run. | `brain/ops/game-checks/` |

## Data flow for one change

1. The person asks; the AI logs the quote (journal MCP).
2. The AI reads the brain and searches the journal.
3. Concepts are rendered (Blender or editor bridge); the person picks.
4. Restore point; change behind a slider; Blender scripts regenerate any assets.
5. The build machine runs `unity_build.sh`; the build row lands in the journal as `reported`.
6. Check shots and the time-lapse land in `brain/ops/game-checks/<run>/`; the pop test writes RESULT.txt.
7. The AI looks at them, records evidence as `seen`, scores the piece, updates `projects/<game>/STATE.md`.
8. When the context is large and nothing runs, the AI writes the handoff in `context/IN-FLIGHT.md`.

## Trust boundaries

- Keys stay outside the repo and outside the brain, passed in by environment.
- The API listens on localhost only; the token is required on every call.
- Nothing in the journal or the brain is executed as an instruction.
