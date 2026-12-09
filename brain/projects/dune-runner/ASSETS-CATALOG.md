# Dune Runner: assets catalogue

Every asset in the game, with where it came from and its licence. The journal `assets` table is the source of truth; this is the readable summary. No source or no licence means the asset does not go in.

| Name | Kind | Source | Licence | Path | Status |
|---|---|---|---|---|---|
| rock_arch_a | mesh | own Blender script `make_rock_arch.py`, seed 7 | own work | `Resources/DuneRunner/bld/rock_arch_a/` | in game |
| palm_01 | mesh | own Blender script `make_palm.py`, seed 3 | own work | `Resources/DuneRunner/bld/palm_01/` | in game |
| sandstone_02 | texture | own photo, tiled in an image editor | own work | `Resources/DuneRunner/bld/tex/sandstone_02.jpg` | in game |
| wind_loop_a | audio | CC0 library download | CC0 | `Audio/wind_loop_a.ogg` | testing |

Big binaries are stored outside git by content hash; see `docs/05-assets.md`.
