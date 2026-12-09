# Dune Runner: model inventory

Every 3D model: size, LODs, collision and where it is used. Numbers come from each model's `_info.json`.

| Model | Tris (LOD0 / LOD1 / LOD2) | LOD distances (m) | Collision | Material | Instanced | Used in |
|---|---|---|---|---|---|---|
| rock_arch_a | 3820 / 1100 / 260 | 40 / 120 / 400 cull | `_col.fbx`, 64 tris | rock (shared) | no | dune sea x3 |
| palm_01 | 2400 / 700 / billboard | 30 / 90 / 250 | capsule | plant (shared) | yes | oasis x48 |
| stone_small_a | 120 / - / - | 60 cull | none | rock (shared) | yes | everywhere x6000 |

## Rules

- One shared material per kind (rock, plant, building, cloth). Variation in vertex colours.
- Anything placed more than 50 times is drawn instanced; its shader needs a keeper material (lesson `docs/lessons/urp-instancing-stripped.md`).
- Anything bigger than a person and visible past 100 m has LODs.
