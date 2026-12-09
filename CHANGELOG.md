# Changelog

All notable changes to this project are listed here. Versions follow [Semantic Versioning](https://semver.org/).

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
