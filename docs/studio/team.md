# Team and access

Who can open the studio, who can act, and which keys exist.

## Data model

| Table | Fields |
|---|---|
| `seats` | `name`, `email`, `role` (owner / manager / staff), `active`, `last_login`, `two_factor` |
| `studio_keys` | `id`, `name`, `prefix`, `key_hash`, `scopes` (read / ingest), `created_at`, `expires_at`, `revoked_at` |
| `game_keys` | the publishable keys of [the player API](players.md) |

## Rules

- **Three kinds of caller, three kinds of credential:** a person (a seat, signed in), a pipeline (a studio key), a game (a publishable game key). Their shapes differ so each parser refuses the others.
- **Scopes are small:** `read` lists, `ingest` sends pipeline data. Changing live config needs an owner-level key. Nothing a key can do deletes.
- **A key is shown once.** Only its hash is stored. The page lists keys by **name and prefix**, with a state computed from its dates: active, expired or revoked.
- **Look is wider than act.** Anyone with a seat may open the players and live-ops pages. Only the owner may ban, delete, flip the kill switch or prune storage, and each of those has a confirm step and an audit row.
- **Destructive confirms are typed words** (`DELETE`, `KILL`, `PRUNE`), not a second click. The undo of a dangerous switch never needs one.
- **Emails are masked on shared screens** (`s***@example.com`).
- **Keys live in the environment of the machine that uses them,** never in the repo, a build log or a screenshot. See [security](../07-security.md).

## How we proved it

The key shapes and the "wrong kind of key is refused" rule are in [`api/studio/players.py`](../../api/studio/players.py) and tested over HTTP in `tests/test_studio.py` (a studio key at a player door is 401; a missing studio key at a pipeline door is 401). Seats, scopes and key listing are a pattern from our own backend and are **not** in the reference code: the reference server has one studio key and one game key, both from the environment.
