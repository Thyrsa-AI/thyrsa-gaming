# URP player builds strip the instancing variant

## Problem

Instanced props (grass, small stones) drawn with `Graphics.RenderMeshInstanced` show in the editor but are invisible in the player build. No error in the player log.

URP's shader stripping ("Instancing Variants: Strip Unused" in Graphics settings) removes the `INSTANCING_ON` shader variant unless a **material asset with GPU instancing enabled** is included in the build. The game created its material at run time and set `enableInstancing = true` in code. That does not count: stripping happens at build time and only looks at material assets in the build.

## What we ruled out

- **Wrong positions.** Logged the matrices in the player; they matched the editor.
- **Wrong bounds / culling.** Drew debug boxes at the batch bounds; they were correct, and the props were missing even with the camera inside the bounds.
- **"Keep All" instancing variants.** It works, but keeps every instancing variant of every shader, which slows every build and grows the player. Not worth it for one material.

## Fix

Keep a tiny "keeper" material **asset** in a `Resources` folder (everything under `Resources` goes into the build), using the same shader as the runtime material, with GPU instancing enabled.

In the Unity package: select the runtime material (or its shader) and use **Thyrsa → Create Instancing Keeper Material**. It writes `Assets/Resources/Thyrsa/InstancingKeeper_<name>.mat` with instancing on. Copying a selected material keeps its keywords, so the kept variant matches what the game draws.

If the runtime material turns on extra keywords (normal map, alpha clip), the keeper needs the same keywords.

## How to prove it

An A/B in the **player build**, not the editor:

1. A check-shot pose with N props drawn instanced, and the same N props drawn one by one with `Graphics.RenderMesh`, side by side.
2. Before the fix: the single half shows props, the instanced half is empty.
3. After the fix: both halves match.

Record both screenshots as evidence (`verdict=seen`) and the lesson in the journal.
