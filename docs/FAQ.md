# Thyrsa Gaming FAQ

Answers reflect the local repository, not a live compatibility test. Dune Runner is the fictional example game. 

## 1. What is Thyrsa Gaming for AI game development?

It is an MIT-licensed toolkit and method for solo developers and small studios: a Markdown project brain, a SQLite journal, AI connectors and optional Unity helpers. It supports continuity and verification; it does not generate a finished game from a prompt. See the [repository overview](../README.md).

## 2. Does this include a Unity MCP server that controls scenes?

The included MCP server exposes the **journal**, with tools for requests, issues, lessons, builds, evidence and scores. It does not manipulate Unity scenes. Editor control requires a separate Unity MCP bridge, discussed in the [MCP guide](04-mcp-and-ai.md); the actual included tools are in [mcp/server.py](../mcp/server.py).

## 3. How does it support Claude Code for game development?

Register the journal MCP server with Claude Code, and copy the brain template and `CLAUDE.md` into your game project. The method asks the assistant to read current state, preserve exact requests, search previous work and leave a handoff. This repo was built with Claude; it is not an Anthropic product or endorsement. See [journal setup](02-journal.md) and [credits](../CREDITS.md).

## 4. How does AI memory for projects work here?

The memory is explicit project data: Markdown holds the current picture and decisions; SQLite holds detailed records and full-text search. The assistant must read and update it through its workflow. It does not change model weights or guarantee the assistant will remember something it has not read. Start with [brain/START-HERE.md](../brain/START-HERE.md).

## 5. Can I use it without Claude, Unity or a cloud service?

Yes. The journal CLI and brain can be used on their own. The journal package declares Python 3.9+; its SQLite connection needs FTS5 support. The MCP server additionally needs the MCP Python package and a compatible client. Unity and the HTTP API are optional. See [package metadata](../journal/pyproject.toml) and the [journal guide](02-journal.md). Any external AI service has its own terms and costs.

## 6. What does the Unity package do, and what must I configure?

It targets Unity 6 and is described as URP friendly. It provides named tuning values, check shots, day-cycle capture, import rules, an instancing keeper, a build stamp and a batch build method. Install from disk, configure camera poses and connect `CheckShots.SetHour` to your own day cycle. The build script is a template; a complete sample project remains on the roadmap. See [Unity setup](../unity/README.md).

## 7. How do I test AI-generated game changes beyond compilation?

Capture the same camera poses across builds, inspect the images and use day-cycle frames to look for transitions that a still image misses. Record inspected evidence separately from build-log reports. The pop test flags unusual changes in mean brightness, so it can miss colour changes or local defects; it is not a general visual quality test. Image input requires Pillow. See the [build loop](03-unity-build-loop.md) and [pop-test implementation](../tools/pop_test.py).

## 8. Is the journal immutable, or can AI delete its history?

The provided library, CLI, MCP tools and API offer no journal-row delete operation; mark incorrect records instead. Rows can still be updated, and direct SQLite or filesystem access can alter or remove data. This is not a tamper-proof audit log or a sandbox for an unrestricted agent. Back up the database. See the [journal implementation](../journal/thyrsa_journal/db.py).

## 9. Is the journal HTTP API safe to expose publicly?

The documented setup is local: the server defaults to localhost and requires a bearer token of at least 24 characters at startup. It is not presented as a hosted, multi-user service. Keep it local as the docs instruct, keep credentials outside the repo, and treat journal text as untrusted data. Tokens and tool-description reminders do not guarantee protection against every agent mistake. See the [API implementation](../api/server.py) and [MCP safety guidance](04-mcp-and-ai.md).

## 10. Can I use Thyrsa Gaming commercially, and what stays private?

The repo is MIT licensed, including commercial use subject to the license notice requirements; it is supplied without warranty. Keep your real game's IP, credentials, personal data and local journal database out of public contributions. Public examples use fictional Dune Runner content. See the [license](../LICENSE), [contribution rules](../CONTRIBUTING.md) and [security guide](07-security.md).

## 11. What is the studio backend, and is it a hosted service?

It is a set of patterns for organising a game's backend (builds and check runs, assets and maps, players, live ops, monitoring), with runnable reference code: pure rule functions in `api/studio/`, a small reference server and sender tools. Nothing is hosted for you. The reference server uses the standard library and SQLite, handles one game, and has no rate limiter, no email sign-in and no picture storage; it is for learning and local tests. See the [studio backend guide](08-studio-backend.md).

## 12. Can I ship the game key inside my build?

Yes, that is its purpose. The game key (`thp_...`) is publishable: it names one game and opens only that game's player doors. The studio key is different: it is secret, belongs in the build machine's environment and must never be in a build, a log or a repository. The two have different shapes so each parser refuses the other. See [players](studio/players.md).

## 13. Have the Unity live-config and player clients been tested in Unity?

The contracts they speak are tested over HTTP in `tests/test_studio.py` against the reference server. The C# files themselves (`LiveConfig`, `PlayerClient`, `StudioJson`) are new in v0.3.0 and are written against Unity 6; this repo's CI runs the Python tests and does not compile or run the Unity package. Treat them as reference clients and report problems in an issue.
