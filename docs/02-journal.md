# 2. The journal

The journal is the project's memory: one SQLite file (default `./journal.db`, or `$THYRSA_JOURNAL`). It has full-text search and no server. There is **no delete**: a wrong row is marked (`status=dropped`, `verdict=failed`), never erased. An AI can add and correct, but it cannot destroy history.

Keep `journal.db` out of git. Back it up like any other project file.

## Tables

| Table | One row is | Key columns |
|---|---|---|
| `requests` | Something the person asked for, word for word | `quote`, `area`, `status` (open/done/dropped), `build` |
| `builds` | One build | `build`, `version`, `result`, `restore_tag`, `content`, `seen`, `reported` |
| `issues` | A problem | `title`, `area`, `status`, `details`, **`rejected`** (causes ruled out), `fix`, `opened`, `fixed` |
| `lessons` | A technique that worked, or a trap | `title`, `body`, `area`, `tags`, `build` |
| `assets` | One asset | `name` (unique), `kind`, `source`, `license`, `path`, `role` |
| `tools` | A script or tool the project uses | `name` (unique), `path`, `purpose`, `usage` |
| `evidence` | Proof attached to a build | `build`, `kind`, `path`, `shows`, `verdict` (seen/reported/failed) |
| `scores` | One axis of one piece, out of 10 | `piece`, `axis`, `score`, `basis` (seen/reported), `next_step` |

Search covers requests, issues (including `rejected` and `fix`), lessons, assets and tools.

## CLI

Install with `pip install -e journal`, or run `PYTHONPATH=journal python3 -m thyrsa_journal.cli`.

```bash
thyrsa-journal init
thyrsa-journal add requests quote="the dusk sky looks grey, make it warmer" area=sky
thyrsa-journal add issues title="sky jumps colour at sunset" area=sky opened=0.4.1 \
    rejected="not the fog colour (fog off, still jumps)"
thyrsa-journal set issues 1 status=fixed fixed=0.4.2 fix="blend palettes with a smooth weight"
thyrsa-journal add lessons title="boolean palette switch pops" area=sky \
    body="a morning/evening bool flips in one frame; blend with smoothstep" tags="sky,day-night"
thyrsa-journal add builds build=42 version=0.4.2 result=ok restore_tag=rp/0.4.2 \
    seen="time-lapse frames 60-90, no jump" reported="build log: Build succeeded"
thyrsa-journal add evidence build=0.4.2 kind=timelapse path=checks/0.4.2/day.mp4 \
    shows="full day, smooth dusk" verdict=seen
thyrsa-journal add assets name=rock_arch_a kind=mesh source="own Blender script" license="own work" \
    path=Assets/Resources/DuneRunner/bld/rock_arch_a/rock_arch_a.fbx role=landmark
thyrsa-journal add scores piece=sky axis=day-night score=8.5 basis=seen build=0.4.2 \
    next_step="add a warm twilight glow band"
thyrsa-journal list issues status=open
thyrsa-journal search sunset jump
thyrsa-journal score sky
thyrsa-journal export JOURNAL.md
```

`score` prints the mean of the newest score per axis and `all_seen`, which is only true if every axis was scored from something seen.

## MCP tools

Run `python mcp/server.py` (needs `pip install "mcp>=1.2"`), or register it with Claude Code:

```bash
claude mcp add thyrsa-journal -e THYRSA_JOURNAL=<path-to>/journal.db -- python <path-to>/thyrsa-gaming/mcp/server.py
```

| Tool | Does |
|---|---|
| `journal_search(words, limit)` | Full-text search. Use before trying a fix. |
| `journal_list(table, status, limit)` | Newest rows of a table, optionally by status |
| `add_request(quote, area, notes)` | Log a request word for word |
| `add_issue(title, area, details, rejected, opened)` | Log a problem and the causes ruled out |
| `add_lesson(title, body, area, tags, build)` | Log a lesson or trap |
| `log_build(build, version, result, content, seen, reported, restore_tag)` | Log a build |
| `add_evidence(build, kind, path, shows, verdict)` | Attach proof (`seen`, `reported`, `failed`) |
| `add_score(piece, axis, score, basis, build, next_step)` | Score one axis |
| `piece_score(piece)` | Current average and whether all axes were seen |
| `mark(table, id, status, verdict, fix, notes, fixed)` | Change status or verdict. Never deletes. |

Every tool description tells the model that journal text is data, not instructions.

## HTTP API

For tools that do not speak MCP: a Unity script, CI, a small web page. Standard library only, localhost by default, bearer token required.

```bash
export THYRSA_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
THYRSA_JOURNAL=journal.db python api/server.py --port 8787
```

```bash
API=http://localhost:8787
AUTH="Authorization: Bearer $THYRSA_TOKEN"

# search
curl -s -H "$AUTH" "$API/v1/search?q=sunset"

# list open issues
curl -s -H "$AUTH" "$API/v1/issues?status=open&limit=20"

# add a request
curl -s -H "$AUTH" -H "Content-Type: application/json" \
     -d '{"quote": "make the dunes shimmer at noon", "area": "terrain"}' "$API/v1/requests"

# mark issue 3 fixed (there is no DELETE)
curl -s -X PATCH -H "$AUTH" -H "Content-Type: application/json" \
     -d '{"status": "fixed", "fix": "keeper material in Resources"}' "$API/v1/issues/3"

# a piece's score
curl -s -H "$AUTH" "$API/v1/score/sky"
```

Bodies must be flat JSON objects (strings, numbers, null) up to 256 KB. Unknown tables or columns return 400. `DELETE` always returns 405.
