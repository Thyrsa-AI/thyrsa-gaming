# Changelog

All notable changes to this project are listed here. Versions follow [Semantic Versioning](https://semver.org/).

## [0.3.0] - 2026-12-10

The studio backend: how to organise a game's whole backend so the game plugs its own data in.

### Added
- **Studio backend guide** (`docs/08-studio-backend.md`) and one pattern page per area in `docs/studio/`: shell (the door layout), builds and check runs, assets and world, players, live ops, monitoring, performance, roadmap, playtests, tuning, costs, team. Each has the data model, the API contract with examples, the rules and how it was proved.
- **Pure rules** (`api/studio/`, standard library only): flag and config resolution with ordered overrides and a stable percentage rollout, build-version compare and pins, maintenance, kill switch, announcements, ETag; check-run verdict, speed per view and compare by camera name; build trend, frame-time regression, pipeline freshness, API health, alert rules and a retention plan; game key and session parsing, save size and the revision check; asset versions, duplicates, where-used and map snapshot diff.
- **Reference server** (`api/studio_server.py`, standard library and SQLite): pipeline doors for build rows, check runs, map snapshots, the asset catalogue, monitor and live config with history and revert; player doors for device sign-in, saves with a revision check and the one live-ops config call with ETag.
- **Senders**: `tools/studio_push.py` (adapter + sender for a build row, a check run, a map snapshot and an asset catalogue, with `--dry-run`) and `tools/studio_after_build.sh` (all of them, non-fatally, as the last line of a build job).
- **Unity package 0.3.0**: `LiveConfig` (the config call with ETag and polling), `PlayerClient` (device sign-in, saves with conflict handling), `StudioJson`; `CheckShots` shot plan (core views every build with frame time, focus views of the current piece, retired sets) and `Samples~/check_shots.example.json`.
- **Check-shot tools**: `tools/shot_plan.py`, `tools/shot_sheets.py` (this build beside the last two, one sheet per area), `tools/check_retention.py`.
- **Six lessons**: check shots as core plus focus; an isolation test that finds its own marker; isolation probes that race; migration names must sort after everything applied; JSON key order makes the same value look like a change; a daemon that stalls silently needs a check from outside.
- **Tests**: `tests/test_studio.py` covers every rule and runs the whole pipeline over HTTP against the reference server.

### Changed
- README: a studio backend section, new documentation rows, lessons and roadmap items.
- `CLAUDE.md`: rules for agents working with the studio backend (keys, non-fatal pushes, dry run first).

## [0.2.0] - 2026-12-09

Community and toolkit release.

### Added
- **AI game dev toolkit** (`docs/AI-TOOLS.md`): 72 curated tools across AI models, MCP servers, Unity packages, Blender add-ons, texturing, animation, testing and pipeline, each with its licence.
- **FAQ** (`docs/FAQ.md`): scope, limits, setup and safety.
- **README visuals**: architecture and build-loop diagrams, journal schema, real terminal demo, pop-test chart.
- **Community**: Discussions, `SUPPORT.md` with collaboration contact, lesson-request issue form, issue chooser, good-first-issues and roadmap issues, `CITATION.cff`.
- **Security**: CodeQL scanning and Dependabot for Actions and Python.

## [0.1.0] - 2026-12-09

First public release.

### Added
- **Journal**: SQLite schema with full-text search for requests, builds, issues (with ruled-out causes), lessons, assets, tools, evidence and scores; Python API and `thyrsa-journal` CLI; no delete by design.
- **MCP server** exposing the journal to any MCP client, fenced to add and mark only.
- **HTTP API** (standard library) with bearer-token auth, localhost by default, no DELETE.
- **Brain template**: start-here, state, plan, living handoff, decisions, lessons, runbooks, check-run layout, with a worked *Dune Runner* example.
- **Unity package** `com.thyrsa.gaming`: named sliders, check shots and time-lapse capture, journal client, import rules, instancing keeper, build stamp, build method.
- **Tools**: Unity build template, restore points, time-lapse, pop test, handoff check, leak check, git hooks.
- **Docs**: the method, journal, build loop, MCP and AI, assets, scoring, security, and five production lessons.
- **CI**: gitleaks over full history and the unit tests on every push.
