# Live ops

What a running game asks its backend: which features are on, what the numbers are, whether it may let players in, whether it should update. One call answers all of it, resolved for the caller's build, environment and player.

Rules: [`api/studio/liveops.py`](../../api/studio/liveops.py). Unity client: [`LiveConfig.cs`](../../unity/com.thyrsa.gaming/Runtime/LiveConfig.cs).

## The one call

```http
GET /player/v1/dune-runner/config?build=1.4.0&env=production&uid=<install id>
X-Game-Key: thp_EXAMPLE_publishable_game_key
If-None-Match: "<etag from the last answer>"
```

```json
{ "ok": true, "game": "dune-runner", "build": "1.4.0", "env": "production",
  "version": { "status": "ok", "min": "1.2.0", "recommended": "1.4.0", "update_url": "https://example.com/dune-runner" },
  "maintenance": { "active": false, "allowed": false, "scheduled": false, "message": "", "starts_at": null, "ends_at": null },
  "kill_switch": { "active": false, "message": "" },
  "flags": { "shop.enabled": true, "night.races": false },
  "config": { "match.max_players": 8, "sandstorm.tint": "warm" },
  "announcements": [ { "id": "a1", "title": "Weekend race", "body": "Double sand dollars.", "severity": "info" } ],
  "poll_seconds": 60 }
```

The answer carries an `ETag`. The client sends it back as `If-None-Match`; when nothing changed the server answers an **empty 304**. A game can poll every minute for the cost of a few hundred bytes.

For the ETag to hold still, the answer must hold **no clock value of its own** (no "server time", no "generated at"). Two calls against the same state must produce byte-identical text.

The game key alone opens this door: a game must be able to ask before anyone signs in. A session, when sent, only personalises the answer (rollouts and the maintenance allow-list then follow the player instead of the install id).

## Data model

| Table | Fields |
|---|---|
| `live_keys` | `key` (`shop.enabled`), `type` (bool / number / string / json), `description`, `value` (the default), `overrides` (ordered list), `rollout` (null or 0..100, bool only), `archived` |
| `live_state` | one row per game: `maintenance_on`, `maintenance_message`, `maintenance_allow` (player ids), `maintenance_starts_at`, `maintenance_ends_at`, `kill_on`, `kill_message`, `min_build`, `recommended_build`, `update_url` |
| `announcements` | `id`, `title`, `body`, `severity` (info / warning / critical), `starts_at`, `ends_at`, `min_build`, `max_build`, `ended_at` |
| `live_changes` | `id`, `area`, `target`, `before` (JSON), `after` (JSON), `by`, `at` |

A key with overrides and a rollout:

```json
{ "key": "shop.enabled", "type": "bool", "value": true, "rollout": 10,
  "overrides": [ { "env": "staging", "value": true },
                 { "max_build": "1.3.9", "value": false } ] }
```

## Rules

### Resolving a value

1. **The first matching override wins**, in the order they are listed. An override matches when every condition it has holds: `env` equal, build at or above `min_build`, build at or below `max_build`. An override with no condition is refused: change the default instead.
2. Otherwise the **default**.
3. A flag that resolved to **true** and has a `rollout` is then true only for the players inside the rollout. A rollout never turns a false flag on.

A build condition **never matches a caller whose build cannot be read**. A typo in the client's version string gets defaults, not a surprise.

### Percentage rollout

```
bucket = avalanche(FNV-1a(key + 0x01 + player)) mod 10000        inside when bucket < percent * 100
```

- **Stable per player:** the same player always lands in the same bucket for a key, on every call and every server.
- **Independent per key:** the key is part of the hash, so the first 10% of one flag are not the first 10% of every flag. Without that, the same unlucky players test everything.
- **Monotonic:** raising 10% to 30% only adds players. Nobody who had the feature loses it.
- A caller with no id is inside nothing but a 100% rollout.
- The avalanche step matters: plain FNV-1a over ids that differ in one trailing digit gives clustered buckets.

### Build versions

`1.20.3`, `512` and `v2.0.1-beta+7` all parse; only the leading numeric parts count; missing parts are 0 (`1.2` equals `1.2.0`).

| Client build | `version.status` |
|---|---|
| below `min_build` | `update_required` |
| below `recommended_build` | `update_recommended` |
| cannot be read | `unknown`: **nobody is locked out by a typo** |
| otherwise | `ok` |

### Maintenance, kill switch

- **Maintenance** is a switch with an optional window. Before the window it is `scheduled` (announce it), inside it `active`, after it `over` even if nobody switched it off. A player on the allow-list gets `active: false, allowed: true`, so testers can play during maintenance.
- Maintenance and version pins are **reported, not enforced**: the game decides what to show.
- The **kill switch is enforced**. While it is on, the doors that *start* a session answer `503 kill_switch`. Refresh and sessions already open keep working, so nobody loses a save in flight; the game reads `kill_switch.active` and stops by itself.
- Turning the kill switch **on** needs a typed word. Turning it **off** never does: the way out is always one step.
- The allow-list and other players' ids are never in the client answer.

### Announcements

Live between `starts_at` and `ends_at`, optionally only for a build range. Most severe first, then newest, at most 20.

### Change history and revert

Every change stores `before` and `after`. Reverting one change puts back its `before`; undoing a change that *created* a key archives the key. A revert is itself a change, so it can be reverted.

Before writing a history row, compare `before` and `after` **without regard to key order**: a database hands JSON back with keys re-ordered, and the same value would otherwise look like a change every time. See [the lesson](../lessons/json-key-order-false-change.md).

### Who may change what

Config and flags may be changed by a pipeline through the API (owner-level keys only). Maintenance, the kill switch, pins and announcements are changed by a person in the studio.

## Pipeline doors

```http
POST /v1/studio/live/config
Authorization: Bearer <studio key>

{ "keys": [ { "key": "match.max_players", "type": "number", "value": 8,
              "overrides": [ { "env": "staging", "value": 16 } ] } ] }
```

```json
{ "ok": true, "changed": ["match.max_players"] }
```

`GET /v1/studio/live/config` lists keys and state as stored. `POST /v1/studio/live/state` sets maintenance, kill switch and pins. `GET /v1/studio/live/history` and `POST /v1/studio/live/revert {"id": 12}` are the trail.

## In the game

```csharp
LiveConfig.Configure("https://studio.example.com", "dune-runner", "thp_EXAMPLE_publishable_game_key");
StartCoroutine(LiveConfig.Poll(Application.version, "production", installId, changed => {
    if (LiveConfig.KillSwitch || LiveConfig.Maintenance) ShowClosedScreen(LiveConfig.Message);
    else if (LiveConfig.VersionStatus == "update_required") ShowUpdateScreen(LiveConfig.UpdateUrl);
    shop.SetActive(LiveConfig.Flag("shop.enabled", false));
    lobby.maxPlayers = (int)LiveConfig.Number("match.max_players", 8);
}));
```

Every getter takes a fallback. If the call fails, the last good answer stays in force: **a backend that is down never breaks a running game.**

## How we proved it

- `tests/test_studio.py` `Versions`, `Flags`, `LiveState`: override order, a build rule against an unreadable build, the rollout over 10,000 ids (about 10% inside, the same set on a second pass, a subset of the 30% set, nearly independent of a second key), maintenance windows and the allow-list, announcements by severity and build range, two answers from the same state giving the same ETag.
- `ReferenceServer.test_4_live_ops_config_etag_kill_and_revert`, over real HTTP: the staging override reaches a staging caller; the second call with `If-None-Match` is a 304 with no body; turning the kill switch on without the typed word is refused; with it on, the same ETag now gets a full 200, device sign-in answers `503 kill_switch` and the monitor raises its alert; reverting the state change reopens the game; reverting a key's creation archives it.
- The same test sends an unchanged key with its fields in another order and asserts that no history row is written.

**Not in the reference server:** announcements storage (the resolver is in `liveops.py` and tested), who-changed-it, the studio page.
