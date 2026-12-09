<p align="center">
  <img src="assets/banner.png" alt="Thyrsa Gaming" width="100%">
</p>

<h3 align="center">The open game-dev backend behind Thyrsa.<br>A project brain, an AI-native journal, and a build loop that proves every change.</h3>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-111111?style=flat-square"></a>
  <a href="../../actions/workflows/leak-check.yml"><img alt="leak-check" src="https://img.shields.io/github/actions/workflow/status/Thyrsa-AI/thyrsa-gaming/leak-check.yml?branch=main&label=leak-check&style=flat-square"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-111111?style=flat-square&logo=python&logoColor=white">
  <img alt="Unity 6" src="https://img.shields.io/badge/Unity-6%20%C2%B7%20URP-111111?style=flat-square&logo=unity&logoColor=white">
  <img alt="MCP" src="https://img.shields.io/badge/MCP-server-111111?style=flat-square&logo=modelcontextprotocol&logoColor=white">
  <img alt="Status" src="https://img.shields.io/badge/status-v0.1-b08c34?style=flat-square">
</p>

<p align="center">
  <a href="#quickstart">Quickstart</a> ·
  <a href="#the-system">The system</a> ·
  <a href="#the-method">The method</a> ·
  <a href="docs/01-method.md">Docs</a> ·
  <a href="brain/START-HERE.md">Brain template</a> ·
  <a href="SECURITY.md">Security</a>
</p>

---

## Why this exists

Small teams now build games with AI in the loop. The models are good. What breaks is everything around them: the AI forgets what was decided last week, retries fixes that already failed, calls a green build "done" without looking, and leaves no trail anyone can audit.

**Thyrsa Gaming is the structure that fixes that.** It is the same system Thyrsa uses to run its own game production, with the private parts removed: a brain the AI reads first, a journal it writes to as it works, a connector any AI can use, and a build loop that turns every change into evidence.

> **Built by a solo developer, for solo developers and small studios.** No cloud lock-in, no seat fees, no server to rent. Everything runs on your own machines.

## What you get

<table>
<tr>
<td width="50%" valign="top">

### 🧠 A project brain
Plain Markdown your AI reads at the start of every session: the current state, the plan, decisions in the person's own words, and a living handoff so one session picks up exactly where the last one stopped.

[`brain/`](brain/START-HERE.md)

</td>
<td width="50%" valign="top">

### 📓 The journal
One SQLite file that remembers every request (word for word), build, issue, lesson, asset and piece of evidence. Full-text search. Issues keep the **causes already ruled out**, so nobody retries them. There is **no delete**, by design.

[`journal/`](docs/02-journal.md)

</td>
</tr>
<tr>
<td valign="top">

### 🔌 An AI connector (MCP + API)
An MCP server so Claude Code, Claude Desktop, Cursor or any MCP client can search and write the journal, plus a token-protected HTTP API for editor scripts and CI. AI can add and mark; it cannot destroy.

[`mcp/`](mcp/server.py) · [`api/`](api/server.py)

</td>
<td valign="top">

### 🎮 A Unity build loop
A compile gate that refuses broken code, a guard against stale editor errors, scripted check shots, a full day-cycle time-lapse, and an automatic test that catches sudden visual pops between frames.

[`unity/`](unity/README.md) · [`tools/`](docs/03-unity-build-loop.md)

</td>
</tr>
<tr>
<td valign="top">

### 📦 Asset rules that scale
One folder convention, import rules per folder, shared materials with vertex-colour variation, GPU instancing done right, LODs, and every asset tracked with its source and licence.

[`docs/05-assets.md`](docs/05-assets.md)

</td>
<td valign="top">

### 🏆 Scoring to 9.5
Every piece is scored on clear axes from what was actually **seen**, with the next step that raises it written down. Work continues until it reaches 9.5, and every raise stays reversible.

[`docs/06-scoring.md`](docs/06-scoring.md)

</td>
</tr>
</table>

## The system

```mermaid
flowchart LR
    P([The person<br/>directs and judges]) -->|requests, picks, verdicts| C

    subgraph AI["AI layer"]
      C[AI conductor<br/>Claude Code] -->|bulk jobs| W[Cheaper workers<br/>scripts · drafts · review]
    end

    C <-->|reads first, writes handoffs| B[(brain/<br/>Markdown)]
    C <-->|MCP| M[journal MCP]
    M --> J[(journal.db<br/>SQLite + FTS5<br/>no delete)]
    A[journal API<br/>HTTP + token] --> J

    C -->|MCP| U[Unity editor bridge]
    W --> BL[Headless Blender<br/>repeatable assets]
    BL --> BM
    U --> BM[Build machine<br/>lock → compile gate → build<br/>→ check shots → time-lapse → pop test]
    BM -->|evidence| J
    BM --> G[brain/ops/game-checks/]
```

Full walkthrough: [`brain/ARCHITECTURE.md`](brain/ARCHITECTURE.md).

## The method

Six rules carry most of the weight. The tools exist to make them easy to follow.

| | Rule | What it prevents |
|---|---|---|
| 1 | **Log the request word for word** before starting | Building what the AI *thinks* was asked |
| 2 | **Search the journal first**, including ruled-out causes | Retrying fixes that already failed |
| 3 | **Concepts first**: show 2 to 4 options, build only the pick | Hours spent on the wrong direction |
| 4 | **Done means proven**: separate what was *seen* from what was *reported* | "The build passed" standing in for "it works" |
| 5 | **Every change is reversible**: restore point before each build, new behaviour behind a named slider | One bad change you cannot undo |
| 6 | **Score honestly, keep raising to 9.5** | Shipping a 7 because nobody looked again |

Read the whole method: [`docs/01-method.md`](docs/01-method.md).

## Quickstart

```bash
git clone https://github.com/Thyrsa-AI/thyrsa-gaming.git
cd thyrsa-gaming
pip install -e journal            # the thyrsa-journal command

# 1. a journal for your project
export THYRSA_JOURNAL=~/my-game/journal.db
thyrsa-journal init
thyrsa-journal add requests quote="make the sunset warmer" area=sky
thyrsa-journal search sunset

# 2. connect your AI (Claude Code shown; any MCP client works)
pip install "mcp>=1.2"
claude mcp add thyrsa-journal -- python "$PWD/mcp/server.py"

# 3. optional: the HTTP API for editor scripts and CI
export THYRSA_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python api/server.py              # http://localhost:8787
```

Then copy [`brain/`](brain/START-HERE.md) and [`CLAUDE.md`](CLAUDE.md) into your game project, and add the Unity package from disk: [`unity/README.md`](unity/README.md).

## Repository map

```
thyrsa-gaming/
├── brain/            the project brain template (state, plan, decisions, handoffs, runbooks)
├── journal/          thyrsa_journal: SQLite schema, Python API, CLI
├── mcp/              MCP server for any AI client
├── api/              token-protected HTTP API (standard library only)
├── unity/            Unity package com.thyrsa.gaming (sliders, check shots, import rules, build stamp)
├── tools/            build loop, restore points, time-lapse, pop test, handoff check, leak check
├── docs/             the method, the journal, the build loop, MCP + AI, assets, scoring, security
│   └── lessons/      real production lessons: problem, what was ruled out, fix, proof
└── tests/            unit tests (run in CI)
```

## Documentation

| Guide | |
|---|---|
| [The method](docs/01-method.md) | How a person and an AI build a game together without losing the thread |
| [The journal](docs/02-journal.md) | Tables, CLI, MCP tools and API calls |
| [The Unity build loop](docs/03-unity-build-loop.md) | One build script, gates, check shots, time-lapse, pop test |
| [MCP and AI](docs/04-mcp-and-ai.md) | Editor bridges, headless Blender, fencing AI writes, prompt injection |
| [Assets](docs/05-assets.md) | Folder rules, import rules, materials, instancing, LODs, big files |
| [Scoring](docs/06-scoring.md) | Axes, evidence, averages and the road to 9.5 |
| [Security](docs/07-security.md) | What never goes public and how the repo enforces it |

**Production lessons:** [URP instancing stripped in player builds](docs/lessons/urp-instancing-stripped.md) · [Day/night pops](docs/lessons/day-night-pops.md) · [Harsh noon](docs/lessons/harsh-noon.md) · [Blender bevel and int layers](docs/lessons/blender-bevel-int-layers.md) · [Twilight that feels real](docs/lessons/real-twilight.md)

## Built with

<p>
  <img alt="Claude" src="https://img.shields.io/badge/Claude-D97757?style=for-the-badge&logo=claude&logoColor=white">
  <img alt="Anthropic" src="https://img.shields.io/badge/Anthropic-191919?style=for-the-badge&logo=anthropic&logoColor=white">
  <img alt="Model Context Protocol" src="https://img.shields.io/badge/MCP-111111?style=for-the-badge&logo=modelcontextprotocol&logoColor=white">
  <img alt="Unity" src="https://img.shields.io/badge/Unity-000000?style=for-the-badge&logo=unity&logoColor=white">
  <img alt="Blender" src="https://img.shields.io/badge/Blender-E87D0D?style=for-the-badge&logo=blender&logoColor=white">
  <img alt="Cloudflare" src="https://img.shields.io/badge/Cloudflare-F38020?style=for-the-badge&logo=cloudflare&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="SQLite" src="https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white">
  <img alt="GitHub Actions" src="https://img.shields.io/badge/GitHub%20Actions-2088FF?style=for-the-badge&logo=githubactions&logoColor=white">
</p>

This project was designed and written with **[Claude](https://www.anthropic.com/claude)** by Anthropic, working in **Claude Code**. Cloudflare R2 is what we use for large binary assets; any object storage works. Full credits: [`CREDITS.md`](CREDITS.md).

<sub>Product names and logos are trademarks of their respective owners and are shown only to identify the tools this project uses. Their use does not imply endorsement or partnership.</sub>

## Security

This repository is public, so it is guarded. Every commit and push runs [`tools/leak_check.sh`](tools/leak_check.sh) (secret scanning with gitleaks, a private denylist kept outside the repo, and file-type limits), and CI scans the full history on every push. Found something? See [`SECURITY.md`](SECURITY.md).

## Contributing

Issues and pull requests are welcome. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) first; every change needs a passing test run and a clean leak check.

## Roadmap

- [x] Journal (SQLite + FTS5), CLI, MCP server, HTTP API
- [x] Brain template, handoff check, leak check, CI
- [x] Unity package: sliders, check shots, import rules, build stamp, instancing keeper
- [ ] Blender add-on that files assets into the journal
- [ ] Web dashboard for the journal
- [ ] Sample project wired end to end

## License

[MIT](LICENSE) © 2026 Thyrsa

<p align="center"><sub>Made by <b>Thyrsa</b> · built with Claude</sub></p>
