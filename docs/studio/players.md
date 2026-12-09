# Players: the player API pattern

Player accounts, sign-in sessions and cloud saves for one game. Any engine that can send HTTP can use it.

**Players are not studio users.** A player belongs to one game and can reach nothing else: not the pipeline doors, not another game, not another player.

Rules: [`api/studio/players.py`](../../api/studio/players.py). Unity client: [`PlayerClient.cs`](../../unity/com.thyrsa.gaming/Runtime/PlayerClient.cs).

## The two credentials

| Header | What | Notes |
|---|---|---|
| `X-Game-Key: thp_EXAMPLE...` | The **publishable game key**, on every call | Safe inside a build. It names the game. It opens only the player doors below. Shown once when made, stored only as a sha256, revocable |
| `Authorization: Bearer pst_...` | The **player's session**, on every door past sign-in | Valid 1 hour. A refresh token (`prt_...`, 30 days) trades for a new pair; each trade replaces both and the old pair stops working. Stored hashed |

The three kinds of key have **different shapes on purpose** (`thp_`, `pst_`, `prt_`, and whatever your studio keys look like), so each parser rejects the others outright. A studio key pasted into a build by mistake opens no player door, and a game key opens no pipeline door.

## Data model

| Table | Fields |
|---|---|
| `game_keys` | `id`, `game`, `prefix`, `key_hash`, `revoked_at` |
| `players` | `id`, `game`, `display_name`, `created_at`, `last_seen_at`, `banned_at`, `ban_reason` |
| `player_identities` | `player_id`, `kind` (device / email / platform), `value_hash` or `email` + password hash (scrypt) |
| `sessions` | `token_hash`, `refresh_hash`, `player_id`, `expires_at` |
| `saves` | `player_id`, `slot`, `revision`, `version` (your save format), `data` (JSON), `size_bytes`, `updated_at` |
| `player_audit` | who did what to which player, with the reason |

Child rows reference `(game, player_id)` together, so a row cannot point at another game's player even through a bug.

## Doors

Base: `/player/v1/<game>/`. Every answer is `{ "ok": true, ... }` or `{ "ok": false, "code": "...", "error": "..." }`.

| Method + path | Needs | Body and answer |
|---|---|---|
| `POST auth/device` | key | `{device_id, display_name?}` returns `{created, player, session, refresh, expires_in}`. Same device id = same player |
| `POST auth/email/register` | key | `{email, password, display_name?}`. `409 taken` when the email has an account in this game |
| `POST auth/email/login` | key | `{email, password}`. `401 bad_login` |
| `POST auth/refresh` | key | `{refresh}` returns a new session and refresh |
| `POST auth/logout` | session | Ends this session |
| `GET me` | session | The signed-in player |
| `GET me/export` | session | Everything kept about the player: profile, identities, sessions, saves with data |
| `DELETE me` | session | Deletes the account and everything in it. Not reversible |
| `GET saves` | session | `{saves: [{slot, revision, size_bytes, updated_at}], max_slots}` |
| `GET saves/<slot>` | session | `{save: {slot, revision, data, ...}}`; `404 no_save` when empty |
| `PUT saves/<slot>` | session | `{revision, data, version?}` returns the new revision |
| `DELETE saves/<slot>` | session | Deletes one slot |
| `GET config` | key (session optional) | [Live ops](live-ops.md) in one call |

```http
POST /player/v1/dune-runner/auth/device
X-Game-Key: thp_EXAMPLE_publishable_game_key

{ "device_id": "5f0c1e7a9b3d4c2e8a61", "display_name": "Sand Fox" }
```

```json
{ "ok": true, "created": true, "player": { "id": "0b6f...-uuid" },
  "session": "pst_...", "refresh": "prt_...", "expires_in": 3600 }
```

## Saves and the revision check

```http
PUT /player/v1/dune-runner/saves/main
Authorization: Bearer pst_...

{ "revision": 1, "data": { "gold": 30, "checkpoint": "oasis" } }
```

```json
{ "ok": true, "save": { "slot": "main", "revision": 2, "size_bytes": 34 } }
```

A second device that still holds revision 1:

```json
{ "ok": false, "code": "conflict", "current_revision": 2,
  "error": "Someone saved first: read the slot again, merge, and write with its revision." }
```

- `revision` is the revision the game **last read**; `0` for a slot that does not exist yet. A match stores revision + 1. Anything else is `409 conflict` with `current_revision`.
- **There is no force write.** Two devices can never silently overwrite each other. The game reads again, merges (or asks the player), and writes with the new revision.
- The check and the write are **one step** on the server (one transaction, or one conditional update). Two separate statements would let two writers both pass the check.
- `slot`: lower-case letters, digits, `_`, `-`, up to 40 characters. Up to 10 slots a player.
- `data`: a JSON object, at most 256 KB as text (`413 too_big`). Screenshots and replays do not belong in a save.

## Limits and refusals

| Limit | Value |
|---|---|
| Calls per game key | 600 a minute |
| Calls per IP on one key | 120 a minute |
| Sign-in doors per IP on one key | 10 a minute |
| Request body | 300 KB |

Over a limit: `429` with `Retry-After`.

| Status | Code | Meaning |
|---|---|---|
| 401 | `bad_key` `revoked` | the game key is unknown or revoked |
| 401 | `no_session` `bad_session` `bad_login` | sign in (again) |
| 403 | `banned` | the studio banned this account |
| 404 | `not_found` | wrong game for this key, or players are switched off for this game. **The answer never says which** |
| 409 | `conflict` `taken` | stale revision / the email already has an account |
| 413 | `too_big` | the save or the body is over its cap |
| 422 | `invalid` `slots_full` | a field is wrong / all slots are used |
| 503 | `kill_switch` | new sessions are refused right now ([live ops](live-ops.md)) |

## Rules

- **The game comes from the key's own row,** never from the address or the body. The `<game>` in the address is only compared with the key's game; a mismatch is the same 404 a stranger gets.
- **Off by default, per game.** Players are switched on for a named game, never with one studio-wide "yes" that could open a game nobody meant to open.
- **Nothing readable is stored.** Game keys, session tokens and refresh tokens as sha256; passwords as scrypt. Error logs name the door and an error code, never a value: a database message can quote a device id or an email.
- **A device id is a bearer secret.** Whoever holds it is that player, so it must be long and unguessable (16 to 128 characters). Offer email sign-in to players who move between devices.
- **Export and delete are doors, not support tickets.** A player can read everything kept about them and remove it. Both are audited.
- **Studio actions are owner-only and audited:** ban (needs a reason), unban, revoke sessions, export, delete (needs the typed word `DELETE`). Other seats may look.
- **Display names are untrusted text.** Control characters and angle brackets are removed before a name is ever shown in the studio.

## How we proved it

- `tests/test_studio.py` `PlayerRules`: the revision check for a new slot, a match, a stale revision and every malformed value; save size; each token parser rejecting the other kinds; the gate giving the same answer for "wrong game" and "switched off".
- `ReferenceServer.test_3_player_sign_in_and_save_revisions`, over real HTTP: a wrong game key is 401, the right key on another game's address is 404, the studio key is refused at a player door, the same device id returns the same player, a stale revision is 409 with `current_revision`, the retry succeeds, and an oversized save is 413.
- In production the layer went live switched off for every game, and we confirmed every player address answered 404 before any key existed.

**Not in the reference server:** email sign-in, refresh, logout, export and delete (they answer `501 not_in_reference`), the rate limiter, bans, key rotation. **Not in the pattern yet:** email verification, password reset, platform sign-in, leaderboards, friends, real-time multiplayer.
