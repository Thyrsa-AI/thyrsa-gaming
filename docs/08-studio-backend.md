# 8. The studio backend

The journal remembers what was asked, tried and learned. The **studio backend** is the next layer out: one place that holds everything a game produces and everything a running game asks for, organised so the game **plugs its own data in**. Nobody types a build into a form. Nobody uploads a screenshot by hand.

This guide is a set of patterns you can copy into your own stack. Each page gives the data model, the API contract with request and response examples, the rules, and how we proved it. The rules themselves are runnable: [`api/studio/`](../api/studio/__init__.py) holds them as pure Python functions (no database, no network), [`api/studio_server.py`](../api/studio_server.py) is a small reference server built on them, and [`tests/test_studio.py`](../tests/test_studio.py) runs the whole pipeline against it.

The example game throughout is the fictional **Dune Runner**.

## The shape

```mermaid
flowchart LR
    subgraph PIPE[Build pipeline]
      B[build] --> CS[check shots] --> SH[sheets]
    end
    PIPE -->|build row| ST[(studio backend)]
    PIPE -->|check run| ST
    PIPE -->|map snapshot| ST
    PIPE -->|asset catalogue| ST
    G([running game]) -->|config call, ETag| ST
    G -->|sign-in, saves| ST
    ST --> D[studio doors]
    D --> O[Overview + Monitor]
    D --> BU[Builds]
    D --> W[World + Assets]
    D --> PL[Players + Live ops]
    P([Person]) --> D
    AI[AI conductor] <-->|brain, journal| D
```

Two kinds of caller, two kinds of key, and they never mix:

| Caller | Sends | Key | Can reach |
|---|---|---|---|
| The **build pipeline** (a build script, CI, an editor tool) | build rows, check runs, map snapshots, the asset catalogue, config changes | a **studio key**: secret, lives in the build machine's environment | the pipeline doors |
| The **running game** on a player's machine | one config call, sign-in, saves | a **game key**: publishable, ships inside the build | only the player doors of that one game |

## Everything plugs in by itself

The rule that shapes the rest: **data arrives from the pipeline, never by a hand step.** At the end of every build, the build job sends four things, in this order:

```
build  ->  build row  ->  check run  ->  map snapshot(s)  ->  asset catalogue
```

```bash
# the last line of your build job
tools/studio_after_build.sh 0.4.2 checks/0.4.2 Assets/Resources/DuneRunner/bld
```

```
[studio] studio_push: build-row sent: build 0.4.2 ({"build": "0.4.2"})
[studio] studio_push: checks sent: 26 shots, 5 sheets, 0 errors (...)
[studio] studio_push: snapshot sent: map canyon, 9 places, 26 cameras (...)
[studio] studio_push: assets sent: 212 assets in 1 call(s) (...)
```

Three properties make this safe to leave on forever:

1. **Non-fatal.** Every push is one printed line. A refusal, a timeout or a studio that is down never fails the build. The build is the product; the studio is a view of it.
2. **Idempotent.** Every row carries the sender's own stable id. Sending the same id again replaces the same row, so a retry or a re-run cannot make doubles.
3. **Watched.** Because the pushes cannot fail the build, something else must notice when they stop arriving. The [monitor](studio/monitoring.md) flags a newest build that has no check run or no map snapshot after a grace period.

Each sender has two halves ([`tools/studio_push.py`](../tools/studio_push.py)): an **adapter** that turns one game's files into the contract JSON, and a generic **sender** that checks and posts it. A new game writes a new adapter and reuses the sender. `--dry-run` builds and checks everything and sends nothing.

## The pages

| Area | What it answers | Page |
|---|---|---|
| **Studio shell** | Where does each thing live? One layout of doors for every game | [studio/shell.md](studio/shell.md) |
| **Brain** | What does this game know? State, plan, decisions, handoffs | [brain/](../brain/START-HERE.md) and [the journal](02-journal.md) |
| **Builds & check runs** | What did this build look like, how fast was it, what changed since the last one? | [studio/builds-and-checks.md](studio/builds-and-checks.md) |
| **Assets & world** | What does the game own, where is it used, what does each map look like after this build? | [studio/assets-and-world.md](studio/assets-and-world.md) |
| **Players** | Accounts, sessions and cloud saves that two devices cannot corrupt | [studio/players.md](studio/players.md) |
| **Live ops** | Flags, config, maintenance, kill switch, version pins, announcements, in one cheap call | [studio/live-ops.md](studio/live-ops.md) |
| **Monitoring** | Is anything wrong right now? Computed from data that already arrives | [studio/monitoring.md](studio/monitoring.md) |
| **Performance** | Which view got slower, and in which build? | [studio/performance.md](studio/performance.md) |
| **Roadmap** | Milestones whose progress is computed, each item tied to the build that delivered it | [studio/roadmap.md](studio/roadmap.md) |
| **Playtests** | Feedback per build: tagged, rated, summarised | [studio/playtests.md](studio/playtests.md) |
| **Tuning** | Design-time values and presets a build pulls | [studio/tuning.md](studio/tuning.md) |
| **Costs** | Only what is really metered; "not metered" is not "zero" | [studio/costs.md](studio/costs.md) |
| **Team** | Seats, keys by name, who may act and who may only look | [studio/team.md](studio/team.md) |

## Try it in two minutes

```bash
export THYRSA_STUDIO_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
export THYRSA_GAME_KEY="thp_$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
python3 api/studio_server.py --game dune-runner &            # http://localhost:8788, data in ./studio.db

export THYRSA_STUDIO_URL=http://localhost:8788
python3 tools/studio_push.py build-row --build 0.4.2 --result "walk PASS"
python3 tools/studio_push.py checks checks/0.4.2 --build 0.4.2 --dry-run     # see what would be sent
curl -s -H "Authorization: Bearer $THYRSA_STUDIO_KEY" $THYRSA_STUDIO_URL/v1/studio/monitor
curl -si -H "X-Game-Key: $THYRSA_GAME_KEY" "$THYRSA_STUDIO_URL/player/v1/dune-runner/config?build=0.4.2"
```

The reference server is for learning and local tests: one game, no rate limiter, no picture storage, no web pages. What a production version adds is listed at the end of each page.

## Rules that hold across every area

- **Pure rules, thin server.** Every decision (which override wins, is this save a conflict, is the pipeline stale) is a function of plain values with tests. The server only loads rows, calls the function and stores the result. That is what lets one rule set serve a web page, an API and a test.
- **The sender names the row.** Ids come from the pipeline (`0.4.2`, `canyon@0.4.2`, `env/rock_arch_a`), never from the database. That is what makes every push repeatable.
- **Pictures by reference.** A check run or snapshot names its pictures; the files travel separately (a shared folder on one machine, object storage otherwise). A stored path never reaches a browser: a media route checks who is asking, then streams the file.
- **Computed, not stored.** Pass rate, progress, lateness, alerts, duplicates and "what changed" are worked out when a page loads. There is no second copy to go stale.
- **No delete where history matters.** Config changes are kept and can be reverted. Old check pictures move to a trash folder. Journal rows are marked, not erased.
- **Same answer for "no" and "not yours".** A key that asks for another game gets the same 404 a stranger gets.
