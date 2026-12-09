# Changelog

All notable changes to this project are listed here. Versions follow [Semantic Versioning](https://semver.org/).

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
