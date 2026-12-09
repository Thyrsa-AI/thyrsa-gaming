<p align="center">
  <img src="assets/banner.png" alt="Thyrsa Gaming: open-source AI game development backend" width="100%">
</p>

<h1 align="center">Thyrsa Gaming</h1>

<p align="center">
  <b>The open-source AI game development backend.</b><br>
  A self-running project brain, an AI-native journal with an MCP server and API,<br>
  a Unity build loop that proves every change, and a studio backend the game plugs itself into. Built with Claude.
</p>

<p align="center">
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-111111?style=flat-square"></a>
  <a href="../../actions/workflows/leak-check.yml"><img alt="Leak check" src="https://img.shields.io/github/actions/workflow/status/Thyrsa-AI/thyrsa-gaming/leak-check.yml?branch=main&label=leak-check&style=flat-square"></a>
  <a href="../../releases"><img alt="Release" src="https://img.shields.io/github/v/release/Thyrsa-AI/thyrsa-gaming?style=flat-square&color=b08c34"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-111111?style=flat-square&logo=python&logoColor=white">
  <img alt="Unity 6 URP" src="https://img.shields.io/badge/Unity-6%20%C2%B7%20URP-111111?style=flat-square&logo=unity&logoColor=white">
  <img alt="Model Context Protocol" src="https://img.shields.io/badge/MCP-server-111111?style=flat-square&logo=modelcontextprotocol&logoColor=white">
  <a href="../../actions/workflows/codeql.yml"><img alt="CodeQL" src="https://img.shields.io/github/actions/workflow/status/Thyrsa-AI/thyrsa-gaming/codeql.yml?branch=main&label=CodeQL&style=flat-square"></a>
  <a href="../../discussions"><img alt="Discussions" src="https://img.shields.io/github/discussions/Thyrsa-AI/thyrsa-gaming?style=flat-square&color=b08c34&label=discussions"></a>
  <a href="https://donate.stripe.com/14A7sN4G82dv11LdZA4ow00"><img alt="Support" src="https://img.shields.io/badge/support-donate-d97757?style=flat-square&logo=stripe&logoColor=white"></a>
  <a href="../../stargazers"><img alt="Stars" src="https://img.shields.io/github/stars/Thyrsa-AI/thyrsa-gaming?style=flat-square&color=111111"></a>
</p>

<p align="center">
  <a href="#-quickstart"><b>Quickstart</b></a> &nbsp;·&nbsp;
  <a href="#-how-it-works"><b>How it works</b></a> &nbsp;·&nbsp;
  <a href="#-the-method"><b>The method</b></a> &nbsp;·&nbsp;
  <a href="#-the-studio-backend"><b>Studio backend</b></a> &nbsp;·&nbsp;
  <a href="#-documentation"><b>Docs</b></a> &nbsp;·&nbsp;
  <a href="#-faq"><b>FAQ</b></a>
</p>

<br>

<table align="center">
  <tr>
    <td align="center" width="25%"><h3>🧠</h3><b>Project brain</b><br><sub>the AI reads it first,<br>every session</sub></td>
    <td align="center" width="25%"><h3>📓</h3><b>Journal</b><br><sub>every request, fix and<br>lesson, searchable</sub></td>
    <td align="center" width="25%"><h3>🔌</h3><b>MCP + API</b><br><sub>any AI can read and<br>write it, never delete</sub></td>
    <td align="center" width="25%"><h3>🎮</h3><b>Build loop</b><br><sub>no change counts<br>until it is seen</sub></td>
  </tr>
</table>


---

## ✦ Why Thyrsa Gaming

AI can now write game code, shaders and tools. **What it cannot do on its own is remember, verify and stay on course.** Sessions forget last week's decisions. Fixes that already failed get tried again. A green build gets called "done" without anyone looking at the screen.

Thyrsa Gaming is the operating structure around the AI that fixes this. It is the same system Thyrsa uses in its own game production, released with every private detail removed.

<table>
  <tr><th align="left" width="34%">Without it</th><th align="left">With Thyrsa Gaming</th></tr>
  <tr><td>The AI starts every session cold</td><td>It reads <b>the brain</b> first: state, plan, decisions, and a handoff from the last session</td></tr>
  <tr><td>Requests get paraphrased and drift</td><td>Every request is logged <b>word for word</b> and the work is judged against it</td></tr>
  <tr><td>The same broken fix is tried three times</td><td>Issues store <b>causes already ruled out</b>, searchable before any new attempt</td></tr>
  <tr><td>"The build passed" means "done"</td><td>Every report separates what was <b>seen</b> from what was only <b>reported</b></td></tr>
  <tr><td>One bad change and there is no way back</td><td><b>Restore points</b> before every build, new behaviour behind <b>named sliders</b></td></tr>
  <tr><td>Quality is a feeling</td><td>Pieces are <b>scored on clear axes</b> and raised until they reach 9.5/10</td></tr>
</table>

## ✦ How it works

<p align="center"><img src="assets/architecture.png" alt="Thyrsa Gaming architecture: person, AI conductor, project brain, journal with MCP and API, workers, Unity and Blender, build machine, evidence" width="100%"></p>

**The person directs and judges. The AI conducts.** It reads the brain, logs to the journal, hands bulk work to cheaper workers and scripts, drives Unity and Blender through MCP, and sends every build through the loop below. Evidence flows back into the journal, so the project gets smarter every week instead of rediscovering the same fixes.

<p align="center"><img src="assets/build-loop.png" alt="The build loop: lock, compile gate, build, check shots, time-lapse with pop test, journal and evidence" width="100%"></p>

<details>
<summary><b>Text version of the architecture</b></summary>

```mermaid
flowchart LR
    P([Person]) -->|requests, picks| C[AI conductor]
    C <-->|reads, hands off| B[(brain/)]
    C <-->|MCP| M[journal MCP] --> J[(journal.db)]
    A[journal API] --> J
    C -->|bulk jobs| W[workers + scripts]
    C -->|MCP| U[Unity + Blender] --> BM[build machine]
    BM -->|evidence| J
```
</details>

## ✦ What's inside

| Component | What it does | Where |
|---|---|---|
| **Project brain** | Markdown template the AI reads first: `START-HERE`, `STATE` (the NOW block), `PLAN-9.5`, decisions, runbooks, a living `IN-FLIGHT` handoff, check-run layout | [`brain/`](brain/START-HERE.md) |
| **Journal** | One SQLite file with full-text search: requests, builds, issues with ruled-out causes, lessons, assets, evidence, scores. No delete, by design | [`journal/`](docs/02-journal.md) |
| **MCP server** | Lets Claude Code, Claude Desktop, Cursor or any MCP client search and write the journal, fenced to add-and-mark only | [`mcp/`](mcp/server.py) |
| **HTTP API** | Token-protected JSON API for editor scripts and CI; localhost by default, no DELETE route | [`api/`](api/server.py) |
| **Studio backend** | How to organise a game's whole backend so the game plugs its own data in: builds and check runs, assets and maps, players and saves, live ops, monitoring. Patterns, pure rules, a reference server and senders | [`docs/08`](docs/08-studio-backend.md) · [`api/studio/`](api/studio/__init__.py) |
| **Unity package** | `com.thyrsa.gaming`: named tuning sliders, check shots with a shot plan and day-cycle time-lapse, journal client, live-config and player clients, import rules, instancing keeper, build stamp, build method | [`unity/`](unity/README.md) |
| **Build tools** | Unity build template, restore points, shot plan and sheets, time-lapse, pop test, check retention, studio push, handoff check | [`tools/`](docs/03-unity-build-loop.md) |
| **Leak guard** | gitleaks + a private denylist kept outside the repo + file-type limits, on every commit, push and CI run | [`tools/leak_check.sh`](tools/leak_check.sh) |
| **Lessons** | Real production problems: what was ruled out, the fix, and how it was proven | [`docs/lessons/`](docs/lessons/) |

<p align="center"><img src="assets/journal-schema.png" alt="Journal schema: requests, issues, lessons, builds, evidence, scores, assets and tools tables in one SQLite file with full-text search and no delete" width="100%"></p>

<p align="center"><img src="assets/terminal-demo.png" alt="Real terminal output of thyrsa-journal: logging a request, an issue with ruled-out causes, a lesson, a search and a piece score" width="100%"></p>

## ✦ The method

> Six rules carry most of the weight. The tools exist to make them effortless.

1. **Log the request word for word** before starting. *The quote is what the work is judged against.*
2. **Search the journal first,** including ruled-out causes. *Never retry a failed fix.*
3. **Concepts first.** Show 2 to 4 options, build only the pick. *No hours lost on the wrong direction.*
4. **Done means proven.** Separate what was seen from what was reported. *A green build is not "it works".*
5. **Every change is reversible.** Restore point before each build, new behaviour behind a named slider.
6. **Score honestly and keep raising to 9.5.** *Write down the next step that raises each axis.*

The full workflow, including how AI sessions hand off to each other: [`docs/01-method.md`](docs/01-method.md).

<p align="center"><img src="assets/pop-test.png" alt="Pop test chart: a day cycle with a one-frame palette jump flagged (exit 1) and the smooth fixed curve passing (exit 0)" width="100%"></p>

<p align="center"><sub>Stills hide transitions. The pop test reads a whole day cycle and fails the build on any sudden jump: <code>python3 tools/pop_test.py frames/</code></sub></p>

## ✦ The studio backend

> New in v0.3.0. The journal remembers the work. The studio backend holds everything the game **produces** and everything a running game **asks for**.

The rule that shapes it: **data arrives from the pipeline, never by a hand step.** The last line of every build job sends four things, each as one non-fatal line, so a backend that is down can never fail a build:

```
build  ->  build row  ->  check run  ->  map snapshot  ->  asset catalogue
```

<table>
  <tr><th align="left" width="26%">Area</th><th align="left">The pattern</th></tr>
  <tr><td><a href="docs/studio/builds-and-checks.md"><b>Builds &amp; check runs</b></a></td><td>One check run per build: views by camera name, frame time per view, sheets, errors. Any two builds <b>side by side</b></td></tr>
  <tr><td><a href="docs/studio/assets-and-world.md"><b>Assets &amp; world</b></a></td><td>A catalogue pushed in bulk: licence and source, content hash, versions, <b>where used</b>, duplicates. One map snapshot per build</td></tr>
  <tr><td><a href="docs/studio/players.md"><b>Players</b></a></td><td>A publishable game key, device sign-in, sessions, and saves with a <b>revision check</b> so two devices cannot overwrite each other</td></tr>
  <tr><td><a href="docs/studio/live-ops.md"><b>Live ops</b></a></td><td>Flags and config with overrides and <b>percentage rollout</b>, maintenance, kill switch, version pins, announcements: <b>one call</b>, cached by ETag, every change revertible</td></tr>
  <tr><td><a href="docs/studio/monitoring.md"><b>Monitoring</b></a></td><td>Alerts computed from data that <b>already arrives</b>: failing builds, slower frames, a pipeline gone quiet, API errors. Old pictures go to trash, not delete</td></tr>
  <tr><td><a href="docs/studio/shell.md"><b>Shell and the rest</b></a></td><td>One door layout for every game, plus <a href="docs/studio/performance.md">performance</a>, <a href="docs/studio/roadmap.md">roadmap</a>, <a href="docs/studio/playtests.md">playtests</a>, <a href="docs/studio/tuning.md">tuning</a>, <a href="docs/studio/costs.md">costs</a> and <a href="docs/studio/team.md">team</a></td></tr>
</table>

Every rule is a small pure function you can read, run and port: [`api/studio/`](api/studio/__init__.py). A reference server and the senders make it runnable end to end:

```bash
export THYRSA_STUDIO_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
export THYRSA_GAME_KEY="thp_$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
python3 api/studio_server.py --game dune-runner &          # reference server on http://localhost:8788
export THYRSA_STUDIO_URL=http://localhost:8788
tools/studio_after_build.sh 0.4.2 checks/0.4.2             # build row, check run, snapshots: one line each
curl -s -H "X-Game-Key: $THYRSA_GAME_KEY" "$THYRSA_STUDIO_URL/player/v1/dune-runner/config?build=0.4.2"
```

<details>
<summary><b>How the pieces connect</b></summary>

```mermaid
flowchart LR
    PIPE[build pipeline] -->|build row, check run, map snapshot, asset catalogue| ST[(studio backend)]
    G([running game]) -->|one config call with ETag, sign-in, saves| ST
    ST --> D[studio doors: overview, builds, world, assets, players, live ops]
    P([Person]) --> D
    AI[AI conductor] <-->|brain + journal| D
```
</details>

Start here: [**the studio backend guide**](docs/08-studio-backend.md).

## ✦ Quickstart

```bash
git clone https://github.com/Thyrsa-AI/thyrsa-gaming.git && cd thyrsa-gaming
pip install -e journal                       # installs the thyrsa-journal command
```

**1 · Start a journal for your game**
```bash
export THYRSA_JOURNAL=~/my-game/journal.db
thyrsa-journal init
thyrsa-journal add requests quote="make the sunset warmer" area=sky
thyrsa-journal search sunset
```

**2 · Connect your AI** (Claude Code shown; any MCP client works)
```bash
pip install "mcp>=1.2"
claude mcp add thyrsa-journal -- python "$PWD/mcp/server.py"
```

**3 · Give your project a brain**
```bash
cp -r brain CLAUDE.md ~/my-game/            # the AI reads brain/START-HERE.md first
```

**4 · Optional: the HTTP API and the Unity package**
```bash
export THYRSA_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
python api/server.py                         # http://localhost:8787
```
Unity: *Package Manager → Add package from disk →* `unity/com.thyrsa.gaming/package.json` ([guide](unity/README.md)).

## ✦ Documentation

| | Guide | You will learn |
|:-:|---|---|
| 01 | [**The method**](docs/01-method.md) | How a person and an AI build a game together without losing the thread |
| 02 | [**The journal**](docs/02-journal.md) | Tables, CLI, MCP tools and API calls |
| 03 | [**The Unity build loop**](docs/03-unity-build-loop.md) | One build script, gates, check shots, time-lapse, pop test |
| 04 | [**MCP and AI**](docs/04-mcp-and-ai.md) | Editor bridges, headless Blender, fencing AI writes, prompt injection |
| 05 | [**Assets**](docs/05-assets.md) | Folder rules, import rules, shared materials, GPU instancing, LODs, big files |
| 06 | [**Scoring to 9.5**](docs/06-scoring.md) | Axes, evidence, averages and the road to 9.5 |
| 07 | [**Security**](docs/07-security.md) | What never goes public and how this repo enforces it |
| 08 | [**The studio backend**](docs/08-studio-backend.md) | Builds and check runs, assets and maps, players, live ops, monitoring: how a game plugs its own data in |
| ★ | [**AI game dev toolkit**](docs/AI-TOOLS.md) | 72 curated tools: AI models, MCP servers, Unity packages, Blender add-ons |
| ? | [**FAQ**](docs/FAQ.md) | Scope, limits, setup and safety, answered plainly |

**Production lessons** &nbsp;→&nbsp; [URP strips GPU instancing in player builds](docs/lessons/urp-instancing-stripped.md) · [Day/night palette pops](docs/lessons/day-night-pops.md) · [Taming a harsh noon](docs/lessons/harsh-noon.md) · [Blender bevel scrambles int layers](docs/lessons/blender-bevel-int-layers.md) · [Twilight that feels real](docs/lessons/real-twilight.md) · [Check shots: core plus focus](docs/lessons/check-shots-core-focus.md) · [An isolation test that finds its own marker](docs/lessons/isolation-probe-echoed-marker.md) · [Isolation probes that race](docs/lessons/isolation-probe-parallel-counts.md) · [Migration names must sort last](docs/lessons/migration-names-sort-order.md) · [JSON key order is not a change](docs/lessons/json-key-order-false-change.md) · [A silent stall needs an outside check](docs/lessons/silent-stall-outside-in-check.md)

## ✦ FAQ

<details>
<summary><b>What is Thyrsa Gaming?</b></summary>
An open-source backend and method for AI-assisted game development: a project brain the AI reads first, a journal that remembers everything (with an MCP server and HTTP API), a Unity package and a build loop that turns every change into evidence.
</details>

<details>
<summary><b>Does it work with AI tools other than Claude?</b></summary>
Yes. The journal speaks the open Model Context Protocol, so any MCP client can use it (Claude Code, Claude Desktop, Cursor and others), and anything that can send HTTP can use the API. The brain is plain Markdown.
</details>

<details>
<summary><b>Do I need Unity?</b></summary>
No. The brain, journal, MCP server and API are engine-agnostic. The Unity package and build loop are an optional layer; the same ideas carry over to Godot or Unreal.
</details>

<details>
<summary><b>Is my project data sent anywhere?</b></summary>
No. Everything runs on your machines. The journal is a local SQLite file and the API listens on localhost by default. Only your AI provider sees what you send it.
</details>

<details>
<summary><b>Can the AI delete or rewrite my history?</b></summary>
No. There is no delete in the journal, the MCP tools or the API. Rows are marked (dropped, failed), never erased, and journal text is treated as data, never as instructions.
</details>

<details>
<summary><b>Is the studio backend a hosted service?</b></summary>
No. It is a set of patterns with runnable reference code: pure rule functions, a small reference server (standard library and SQLite) and sender tools. You run it, or you copy the rules into your own stack. The reference server is for learning and local tests, not for production traffic.
</details>

<details>
<summary><b>Who is it for?</b></summary>
Solo developers and small studios who build with AI every day and want the AI to remember, verify and improve, without paying for seats or renting servers.
</details>

More answers, including limits and what to configure: [**full FAQ**](docs/FAQ.md).

## ✦ The AI game dev toolkit

**[72 tools we have tested and collected →](docs/AI-TOOLS.md)** AI models and 3D generators, MCP servers for Unity and Blender, Unity packages, Blender add-ons, texturing, animation, testing and pipeline tools, each with its licence and what it is good for.

## ✦ Built with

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

Designed and written with **[Claude](https://www.anthropic.com/claude)** by Anthropic in **Claude Code**. Large binary assets live in Cloudflare R2 in our own setup; any object storage works. Full credits in [`CREDITS.md`](CREDITS.md).

<sub>Product names and logos are trademarks of their respective owners, shown only to identify the tools this project uses. No endorsement or partnership is implied.</sub>

## ✦ Roadmap

This project evolves in the open. Each item below is a tracked issue: follow it, comment on it, or pick it up.

- [x] Journal with full-text search, CLI, MCP server, HTTP API
- [x] Brain template, handoff check, leak guard, CI
- [x] Unity package: sliders, check shots, import rules, build stamp, instancing keeper
- [x] AI game dev toolkit (72 tools) and FAQ
- [x] Shot plan for check shots (core + focus), sheets against the last two builds, check retention
- [x] Studio backend: patterns, pure rules, reference server, senders, Unity live-config and player clients
- [ ] `thyrsa init`: one command that gives any game project a self-running brain
- [ ] Claude Code hooks and commands: the brain loads, logs and hands off on its own
- [ ] Five-minute journal walkthrough with expected output
- [ ] Runnable pop-test example with fixtures
- [ ] Blender add-on that files assets into the journal
- [ ] Web dashboard for the journal and the studio doors
- [ ] Reference server: email sign-in, refresh, export and delete, announcements, rate limiter
- [ ] Sample project wired end to end

New lessons land as we hit and solve real production problems. Watch the repo (**Watch → Custom → Releases**) to get them.

## ✦ Community

<table>
<tr>
<td width="33%" valign="top">

**💬 Discussions**<br>
Questions, ideas, and *Show and tell* for what you built with the kit.<br>
[Join the conversation →](../../discussions)

</td>
<td width="33%" valign="top">

**🧩 Contribute**<br>
Start with a [`good first issue`](../../issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22), or write up a lesson from your own production.<br>
[How to contribute →](CONTRIBUTING.md)

</td>
<td width="33%" valign="top">

**🤝 Collaborate**<br>
Studios, tool makers, educators, creators and AI companies: integrations, joint write-ups, partnerships.<br>
[Get in touch →](../../discussions/12)

</td>
</tr>
</table>

<p align="center">
  <a href="https://donate.stripe.com/14A7sN4G82dv11LdZA4ow00"><img alt="Support Thyrsa Gaming" src="https://img.shields.io/badge/%E2%99%A5%20Support%20Thyrsa%20Gaming-donate-d97757?style=for-the-badge&logo=stripe&logoColor=white"></a><br>
  <sub>Pay what you want. It keeps the lessons, tools and releases coming.</sub>
</p>

<p align="center">
  <a href="../../graphs/contributors"><img src="https://contrib.rocks/image?repo=Thyrsa-AI/thyrsa-gaming" alt="Contributors"></a>
</p>

## ✦ Security · Contributing · License

- **Security:** every commit, push and CI run is leak-checked. Report issues privately: [`SECURITY.md`](SECURITY.md).
- **Contributing:** issues and pull requests welcome; tests and a clean leak check required: [`CONTRIBUTING.md`](CONTRIBUTING.md).
- **Support:** help, collaborations and ways to support the project: [`SUPPORT.md`](SUPPORT.md), or [donate](https://donate.stripe.com/14A7sN4G82dv11LdZA4ow00).
- **Citing:** use the *Cite this repository* button (from [`CITATION.cff`](CITATION.cff)).
- **License:** [MIT](LICENSE) © 2026 Thyrsa.

<br>

<p align="center">
  <img src="assets/thyrsa-leaf.png" alt="Thyrsa" width="56"><br>
  <sub><b>THYRSA</b> · tools for people who build with AI</sub><br>
  <sub>If this helped you, a ⭐ helps others find it.</sub>
</p>

<!-- keywords: AI game development, game dev AI agent, Unity MCP server, Claude Code game development, Model Context Protocol, AI project memory, LLM game development workflow, indie game dev tools, Unity build pipeline, AI pair programming for games, agentic game development, game development knowledge base -->
