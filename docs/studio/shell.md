# Studio shell: the door layout

One layout for every game, so a person (or an AI) who has seen one game's backend can find anything in the next one.

## The pattern

A **door** is a top-level page with a number, a name and one sentence saying what it answers. A door has **sections**. A section is a filter or a group of cards inside its door, never a new door. Thirteen doors cover a whole game:

| # | Door | Answers | Sections |
|---|---|---|---|
| 01 | **Overview** | Where is the game right now? | status line, now, waiting on you, roadmap, monitor |
| 02 | **Design** | What is the game? | vision and pillars, stories, chapters and missions, art direction, audio, mechanics |
| 03 | **Cast** | Everyone and everything that moves | characters, vehicles or creatures, enemies, loadouts |
| 04 | **World** | The places | regions and maps, places inside them, the newest snapshot of each map |
| 05 | **Brain** | Everything this game knows | state, plan, requests, issues with ruled-out causes, lessons, decisions |
| 06 | **Builds** | Every build with its proof | list, check shots, sheets, speed, errors, compare, restore points |
| 6b | **Dev videos** | The game's dev channel | episodes cut from build footage |
| 07 | **Tuning** | How it feels | values, presets, controls |
| 08 | **Assets** | Everything the game owns | one grid, tags, collections, where used, duplicates |
| 09 | **Code & tools** | The code's modules and the pipeline | modules, tools, data tables |
| 10 | **Connections** | What the studio talks to | editor bridges, storage, API keys |
| 11 | **AI** | The assistant, reading this game's brain first | chat, tasks |
| 12 | **Settings** | Seats, players, live ops, costs, storage | team, players, live ops, costs |

## Data model

The layout is data, not markup. One list drives the navigation, the breadcrumbs, the mobile dock and the tests:

```json
{ "n": "06", "key": "builds", "label": "Builds", "href": "/studio/builds",
  "blurb": "Every build with its checks, shots, speed and restore point.",
  "sections": [ { "name": "Check shots" }, { "name": "Compare", "href": "/studio/builds/compare" } ] }
```

A small function maps any path to its door (`/studio/builds/compare` lights **Builds**), so a page added later never needs its own navigation code.

## Rules

- **A door never moves.** Numbers and names are stable; people navigate by them. New things become sections.
- **Old links keep working.** When a page is folded into a door, its address stays and it lights the parent door.
- **Every door has a true empty state.** An empty door says what will fill it and which push sends that data. It never shows sample rows.
- **Four doors on a phone.** A bottom dock holds the four that get opened most (Overview, Brain, Builds, Assets); the rest sit behind one "more" button.
- **One game per wall.** Every row belongs to one game, and every query starts from the caller's game, never from an id in the address.

## How we proved it

- Unit tests cover the door list and the function that maps a path to its door.
- Signed-in screenshots of every door at a desktop width and a phone width, looked at one by one. A door that renders is not a door that reads well.
- An isolation probe signs in as one game's owner and asks for another game's rows through every door. See the lessons on probes that [search for a marker the page echoes](../lessons/isolation-probe-echoed-marker.md) and probes that [race each other](../lessons/isolation-probe-parallel-counts.md): both produced false alarms before they produced trust.

**The reference server has no web pages.** It serves the same data as JSON (`GET /v1/studio/monitor`, `GET /v1/studio/assets/catalog`, `GET /v1/studio/builds/compare`), so you can put your own pages on top.
