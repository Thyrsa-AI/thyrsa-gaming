# 5. Assets

Simple rules, set by code, so every asset arrives the same way and nobody has to remember import settings.

## Folder convention

```
Assets/Resources/<Game>/bld/<name>/<name>.fbx         the visual mesh
Assets/Resources/<Game>/bld/<name>/<name>_col.fbx     a simple collision mesh (optional)
Assets/Resources/<Game>/bld/<name>/<name>_info.json   source, licence, polycount, bounds, LOD distances
Assets/Resources/<Game>/bld/tex/<id>.jpg              colour texture
Assets/Resources/<Game>/bld/tex/<id>_n.jpg            matching normal map
```

Example for Dune Runner:

```
Assets/Resources/DuneRunner/bld/rock_arch_a/rock_arch_a.fbx
Assets/Resources/DuneRunner/bld/rock_arch_a/rock_arch_a_col.fbx
Assets/Resources/DuneRunner/bld/rock_arch_a/rock_arch_a_info.json
Assets/Resources/DuneRunner/bld/tex/sandstone_02.jpg
Assets/Resources/DuneRunner/bld/tex/sandstone_02_n.jpg
```

Load at run time with `Resources.Load<GameObject>("DuneRunner/bld/rock_arch_a/rock_arch_a")`.

A minimal `_info.json`:

```json
{ "name": "rock_arch_a", "source": "own Blender script make_rock_arch.py seed 7", "license": "own work",
  "tris": 3820, "bounds": [12.0, 9.5, 4.2], "lod": [40, 120] }
```

## Import rules per folder

An `AssetPostprocessor` sets import settings for everything under `Resources/*/bld/` (see `unity/com.thyrsa.gaming/Editor/ImportRules.cs`):

- Meshes: readable (needed for mesh colliders and runtime tricks), no animation, no rig, no cameras or lights, import normals from the file, Mikk tangents.
- Textures: repeat wrap, mipmaps, anisotropic level 8, max size 2048. Files ending `_n` import as normal maps.

Change the rules in one place and bump the version number; Unity reimports the folder.

## One shared material per kind

Do not give every rock its own material. Give all rocks **one** material and put the variation in **vertex colours**, multiplied in the shader:

- Fewer materials means fewer draw calls and fewer SRP batches.
- A sandstone arch and a dark basalt boulder share the same "rock" material; their vertex colours make them different.
- Blender scripts bake the variation (dirt in creases, sun-bleach on top) into vertex colours.

## GPU instancing

For things you place many times (grass clumps, small stones, cacti), draw them instanced: `Graphics.RenderMeshInstanced` with a material that has GPU instancing enabled.

In URP player builds, check that instancing survives shader stripping. See [the instancing lesson](lessons/urp-instancing-stripped.md) and the `Thyrsa/Create Instancing Keeper Material` menu item.

## LODs

Anything larger than a person and seen from far away gets an `LODGroup`: full mesh near, a simplified mesh further out, culled (or a billboard) at the end. Put the distances in `_info.json` so a script can set them up.

## Every asset in the journal

```bash
thyrsa-journal add assets name=rock_arch_a kind=mesh source="own Blender script, seed 7" \
    license="own work" path=Assets/Resources/DuneRunner/bld/rock_arch_a/rock_arch_a.fbx role=landmark
```

If you cannot fill in `source` and `license`, the asset does not go in the game.

For the whole catalogue in one push (content hash, versions, where each asset is used, duplicates), see [assets and world](studio/assets-and-world.md): `python3 tools/studio_push.py assets Assets/Resources/DuneRunner/bld --dry-run`. An `_info.json` may also carry `tags` and `used_in`.

## Big binaries out of git

Git is for text. Large binaries (models, textures, audio, `.blend` files, builds) go to object storage:

- **Dedupe by content hash.** Store each file under its SHA-256. The same texture used in three places is stored once.
- **Version history.** Keep a small manifest in git (path to hash). Changing an asset changes one line; the old version is still in storage.
- **Short retention for build outputs.** Keep the last few builds, not all of them.

The leak check refuses `.fbx`, `.blend`, `.obj`, `.glb`, archives and databases in this kit's repo. In your own private game repo you choose, but keep the same idea.
