# Assets and world

Two contracts that share one idea: the pipeline describes what exists, in bulk, after every build. The **asset catalogue** is everything the game owns. A **map snapshot** is what one map looks like in one build.

Rules: [`api/studio/assets.py`](../../api/studio/assets.py). Folder and import rules for the files themselves: [05 Assets](../05-assets.md).

## Asset catalogue

### Data model

| Field | Meaning |
|---|---|
| `id` | The pipeline's **own stable id** (`env/rock_arch_a`). Sending it again replaces the entry |
| `type` | `model` `texture` `audio` `animation` `concept` `generation` `map` `material` `scene` `data` `doc` `code` `other` |
| `name`, `path` | The card's name; the file's path inside the game's data, the same on every machine |
| `tags`, `collection` | The pipeline's tags; one folder-like group (`Canyon / arches`) |
| `owner_tags` | Tags a person added in the studio. **Stored apart**: a push never touches them |
| `source`, `licence` | Where it came from (own, generation, pack, purchase, scan) and under which licence |
| `sha256`, `size` | Content hash and bytes |
| `tris`, `width`, `height`, `duration_s` | Dimensions when known |
| `versions` | History: `[{version, sha256, size, at}]`, newest last |
| `used_in` | `[{map, place, role, count}]`: where it is placed |

### API contract

```http
POST /v1/studio/assets/catalog
Authorization: Bearer <studio key>

{ "assets": [ {
    "id": "env/rock_arch_a", "type": "model", "name": "Rock arch A",
    "path": "Assets/Resources/DuneRunner/bld/rock_arch_a/rock_arch_a.fbx",
    "tags": ["canyon", "landmark"], "collection": "Canyon / arches",
    "source": "own Blender script", "licence": "own work",
    "sha256": "9f2c...64 hex", "size": 482133, "tris": 3820,
    "used_in": [ { "map": "canyon", "place": "bridge", "role": "landmark", "count": 2 } ] } ] }
```

```json
{ "ok": true, "stored": 1, "new": 0, "new_versions": 1 }
```

```http
GET /v1/studio/assets/catalog?map=canyon&type=model
```

```json
{ "ok": true, "assets": [ { "id": "env/rock_arch_a", "versions": [ { "sha256": "41ab...", "size": 479002, "at": "..." } ], "owner_tags": [] } ],
  "duplicates": [] }
```

### Rules

- **Up to 500 entries a call**, ids unique inside a call. The sender batches.
- **A new hash is a new version.** When the content hash on a known id changes, the stored state joins `versions` (capped at 40). Without hashes, a changed `version` label does the same. Same hash, different label: nothing happened.
- **Duplicates are computed.** Same hash = "same content". No hash but the same name and size = "same name and size" (weaker, shown as such).
- **Where-used is the reverse index.** A map page lists its assets by reading every entry's `used_in`; an unknown map key is kept and resolves when the map arrives.
- **No source and licence, no asset.** The catalogue shows the gap; it does not invent a value.
- **The adapter fills it.** `tools/studio_push.py assets <dir>` hashes every file and reads the sibling `<name>_info.json` for source, licence, triangles, tags and `used_in`.

## Map snapshots

One snapshot per map per build: the places, the check cameras, and which pictures that build took. The World door shows the newest snapshot of each map, so a map page updates itself with every build.

### Data model

All coordinates are in one flat **map frame** chosen by the game: `x` east, `y` north on the plan, `z` height, one unit throughout.

| Part | Fields |
|---|---|
| snapshot | `map_key`, `build`, `bounds {min [x,y], max [x,y]}`, optional `source_ref` (default `<map_key>@<build>`) |
| `places[]` | `key` (stable inside the map: the diff matches on it), `name`, `kind`, `x`, `y`, optional `z`, `shape` (point / circle / rect), `r`, `shot` |
| `cams[]` | `file` (one of the images), `pos`, `fwd`, `up`, `right` (unit vectors in the map frame), `fov`, `w`, `h`, optional `set`, `ms` |
| `images[]` | `name`, `role` (shot / plan / overhead) |
| optional | `outline` (footprint boxes), `density` (a grid of 0..1 for a heat view), `stats` |

### API contract

```http
POST /v1/studio/maps/snapshot

{ "map_key": "canyon", "build": "0.4.2",
  "bounds": { "min": [-500, -500], "max": [500, 500] },
  "places": [ { "key": "bridge", "name": "Rope bridge", "kind": "landmark", "x": 0, "y": 320, "shape": "circle", "r": 30,
                "shot": "f-canyon-bridge-side.png" } ],
  "cams": [ { "file": "c01-overview-approach.png", "pos": [0, -400, 40], "fwd": [0, 0.97, -0.24],
              "up": [0, 0.24, 0.97], "right": [1, 0, 0], "fov": 60, "w": 1920, "h": 1080, "set": "core" } ],
  "images": [ { "name": "c01-overview-approach.png", "role": "shot" } ] }
```

```json
{ "ok": true, "snapshot": "canyon@0.4.2",
  "diff": { "added": [], "moved": ["bridge"], "removed": ["old-camp"], "cams_added": [], "cams_removed": [] } }
```

### Rules

- **Every camera must name a picture the snapshot holds**, and image names are unique. Otherwise the snapshot is refused whole.
- **The diff is by place key.** `moved` = the pin or the radius is off by more than a tolerance (1 unit by default), so float noise is not a change.
- **Because cameras carry their vectors and field of view**, a place can be projected into a camera's picture (a pinhole projection). That is how a map page picks "the picture that shows this place best" without anyone tagging it: the nearest camera that has the place inside its frame.
- **Views are drawn from the one snapshot:** wireframe from `outline`, heat from `density`, cameras from `cams`, diff from the previous snapshot.

## How we proved it

- `tests/test_studio.py` `Catalogue`: a changed hash makes exactly one history entry and a changed label alone makes none; duplicates; owner tags merged for display but never overwritten; the snapshot diff with an added, a moved and a removed place.
- `ReferenceServer.test_2_asset_catalogue_versions`: a folder is pushed, one file's bytes change, it is pushed again; the entry then has one earlier version and is no longer listed as a duplicate of its old copy. A `--dry-run` in between stores nothing.
- In production the asset grid and the map pages were opened signed in after the first full push and looked at: every map showed the picture of its newest snapshot.

**Not in the reference server:** thumbnails, the grid and map pages, the projection helper, object storage.
