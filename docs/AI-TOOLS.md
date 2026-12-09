<p align="center"><img src="../assets/thyrsa-leaf.png" alt="Thyrsa" width="64"></p>

<h1 align="center">The AI Game Dev Toolkit</h1>

<p align="center"><b>The tools Thyrsa has tested and collected for building games with AI.</b><br>AI models and services, MCP servers, Unity packages, Blender add-ons, and the pipeline tools that hold it together.</p>

<p align="center"><sub>Curated by Thyrsa · open-source entries link to their official repositories · licences as published by each project · check each licence before you ship</sub></p>

---

## Contents

- [AI models and services](#ai-models-and-services)
- [MCP servers for game engines and DCC tools](#mcp-servers-for-game-engines-and-dcc-tools)
- [Blender add-ons](#blender-add-ons)
- [Unity packages](#unity-packages)
- [AI 3D generation](#ai-3d-generation)
- [AI images](#ai-images)
- [MCP servers](#mcp-servers)
- [Texturing](#texturing)
- [Animation & rigging](#animation-rigging)
- [Testing, CI & profiling](#testing-ci-profiling)
- [Pipeline & optimisation](#pipeline-optimisation)
- [Pipeline, storage and operations](#pipeline-storage-and-operations)


## AI models and services

| Tool | Use it for |
|---|---|
| [**Claude**](https://www.anthropic.com/claude) + [**Claude Code**](https://docs.anthropic.com/en/docs/claude-code) | The conductor: planning, code, shaders, reviews, judging screenshots, running the build loop |
| [**Codex**](https://openai.com/codex/) | A second coding agent for scoped build tasks with a clear spec |
| [**OpenRouter**](https://openrouter.ai) | One API to many models; useful for image models and cheap bulk text |
| [**Meshy**](https://www.meshy.ai) | Text- and image-to-3D for props and quick blockouts |
| [**Tripo**](https://www.tripo3d.ai) | Image-to-3D with clean topology; good for hero props |
| [**Hyper3D Rodin**](https://hyper3d.ai) | High-fidelity image-to-3D generation |
| [**Hunyuan3D**](https://github.com/Tencent-Hunyuan/Hunyuan3D-2) | Open image-to-3D model you can run yourself |
| [**ElevenLabs**](https://elevenlabs.io) | Voice, sound effects and music |
| [**Poly Haven**](https://polyhaven.com) | Free CC0 HDRIs, textures and models |
| [**Sketchfab**](https://sketchfab.com) | Huge model library; filter by downloadable licence |
| [**Poly Pizza**](https://poly.pizza) | Low-poly models, many CC0 / CC-BY |

> **Rule of thumb:** generate one object at a time, never a whole scene; check every generated asset at native size; record its source and licence in the journal.

## MCP servers for game engines and DCC tools

| Server | What the AI can do with it |
|---|---|
| [**Unity MCP**](https://github.com/IvanMurzak/Unity-MCP) | Run editor C#, inspect scenes, import assets, drive builds from the AI |
| **Blender MCP servers** | Run Blender Python, import assets, render previews from the AI |
| **Thyrsa journal MCP** ([this repo](../mcp/server.py)) | Search and write the project journal: requests, issues, lessons, evidence, scores |


## Blender add-ons

| Project | Licence | What it does |
|---|---|---|
| [**glTF Blender I/O**](https://github.com/KhronosGroup/glTF-Blender-IO) | Apache-2.0 | Official glTF 2.0 importer and exporter for Blender. |
| [**UVgami**](https://github.com/danielboxer/UVgami) | GPL-3.0 | Automatic UV unwrapping add-on with low distortion. |
| [**BlenderKit**](https://github.com/BlenderKit/Blendkit) | GPL-2.0 | Asset library add-on for models, materials, brushes and HDRIs. |

## Unity packages

| Project | Licence | What it does |
|---|---|---|
| [**WaveFunctionCollapse**](https://github.com/mxgmn/WaveFunctionCollapse) | custom licence (see the repo) | Wave function collapse algorithm for constrained tile layouts. |
| [**UniTask**](https://github.com/Cysharp/UniTask) | MIT | Allocation-free async/await integration for Unity. |
| [**UIEffect**](https://github.com/mob-sakai/UIEffect) | MIT | UI effects such as grayscale, blur and shine for uGUI. |
| [**NaughtyAttributes**](https://github.com/dbrizov/NaughtyAttributes) | MIT | Attribute-driven inspector drawers: buttons, ranges, dropdowns, validation. |
| [**FastNoiseLite**](https://github.com/Auburn/FastNoiseLite) | MIT | Fast, dependency-free noise library with a C# port. |
| [**Unity Graphics**](https://github.com/Unity-Technologies/Graphics) | custom licence (see the repo) | Source of Unity's scriptable render pipelines, including URP. |
| [**Procedural Toolkit**](https://github.com/Syomus/ProceduralToolkit) | MIT | Procedural generation library for meshes, textures and layouts. |
| [**In-game Debug Console**](https://github.com/yasirkula/UnityIngameDebugConsole) | MIT | On-screen console with log filtering, commands and stack traces. |
| [**MyBox**](https://github.com/andrumak/MyBox) | MIT | Attribute, drawer and utility library extending the Unity editor and runtime. |
| [**Runtime Inspector and Hierarchy**](https://github.com/yasirkula/UnityRuntimeInspector) | MIT | Runtime hierarchy and inspector overlay for debugging built games. |
| [**PrimeTween**](https://github.com/KyryloKuzyk/PrimeTween) | custom licence (see the repo) | High-performance, allocation-free tweening for Unity. |
| [**Unity Editor Toolbox**](https://github.com/arimger/Unity-Editor-Toolbox) | MIT | Custom attributes, drawers and editor extensions for everyday Unity work. |
| [**GOAP**](https://github.com/crashkonijn/GOAP) | Apache-2.0 | Multi-threaded goal-oriented action planning for Unity AI. |
| [**Nova Shader**](https://github.com/CyberAgentGameEntertainment/NovaShader) | MIT | Feature-rich particle shader for URP with glow, dissolve and distortion. |
| [**Input System**](https://github.com/Unity-Technologies/InputSystem) | custom licence (see the repo) | Unity's input package: actions, bindings, devices and player handling. |
| [**Simple File Browser**](https://github.com/yasirkula/UnitySimpleFileBrowser) | MIT | Cross-platform in-game file dialog for opening and saving files. |
| [**DotRecast**](https://github.com/ikpil/DotRecast) | Zlib | C# port of Recast and Detour for navmesh building and queries. |
| [**Edgar**](https://github.com/OndrejNepozitek/Edgar-Unity) | MIT | Rule-based procedural dungeon and level generator for Unity. |
| [**Yarn Spinner for Unity**](https://github.com/YarnSpinnerTool/YarnSpinner-Unity) | MIT | Dialogue system with Yarn scripts, commands and UI hooks. |
| [**ink for Unity**](https://github.com/inkle/ink-unity-integration) | custom licence (see the repo) | Unity plugin that runs ink branching stories in game. |

## AI 3D generation

| Project | Licence | What it does |
|---|---|---|
| [**TRELLIS**](https://github.com/microsoft/TRELLIS) | MIT | Structured 3D latent model for image-to-3D asset generation. |
| [**TRELLIS.2**](https://github.com/microsoft/TRELLIS.2) | MIT | Newer TRELLIS release for higher-fidelity image and text to 3D. |

## AI images

| Project | Licence | What it does |
|---|---|---|
| [**Diffusers**](https://github.com/huggingface/diffusers) | Apache-2.0 | Reference library for diffusion inference and training. |
| [**ComfyUI Manager**](https://github.com/Comfy-Org/ComfyUI-Manager) | GPL-3.0 | Installs and updates ComfyUI custom nodes and missing models. |
| [**WanVideo Wrapper**](https://github.com/kijai/ComfyUI-WanVideoWrapper) | Apache-2.0 | Wan video model nodes for ComfyUI with low-VRAM options. |
| [**ControlNet Aux**](https://github.com/Fannovel16/comfyui_controlnet_aux) | Apache-2.0 | ControlNet preprocessors: depth, normal, lineart and more. |
| [**AnimateDiff Evolved**](https://github.com/Kosinkadink/ComfyUI-AnimateDiff-Evolved) | Apache-2.0 | Animated diffusion sampling with context windows in ComfyUI. |
| [**Impact Pack**](https://github.com/ltdrdata/ComfyUI-Impact-Pack) | GPL-3.0 | Detection, segmentation and detailer nodes for ComfyUI. |
| [**VideoHelperSuite**](https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite) | GPL-3.0 | Video and image sequence loading and export nodes for ComfyUI. |
| [**Advanced ControlNet**](https://github.com/Kosinkadink/ComfyUI-Advanced-ControlNet) | GPL-3.0 | Timed and masked ControlNet scheduling nodes for ComfyUI. |

## MCP servers

| Project | Licence | What it does |
|---|---|---|
| [**mcp-unity**](https://github.com/CoderGamester/mcp-unity) | MIT | Unity MCP integration exposing editor commands to LLM clients. |

## Texturing

| Project | Licence | What it does |
|---|---|---|
| [**Upscayl**](https://github.com/upscayl/upscayl) | AGPL-3.0 | Local AI image upscaler with a simple desktop GUI. |
| [**Dream Textures**](https://github.com/carson-katri/dream-textures) | GPL-3.0 | Runs Stable Diffusion inside Blender for textures and images. |
| [**chaiNNer**](https://github.com/chaiNNer-org/chaiNNer) | GPL-3.0 | Node-based image pipeline for AI upscaling and batch processing. |

## Animation & rigging

| Project | Licence | What it does |
|---|---|---|
| [**MediaPipe**](https://github.com/google-ai-edge/mediapipe) | Apache-2.0 | On-device pose, hand and face landmark pipelines. |
| [**EasyMocap**](https://github.com/zju3dv/EasyMocap) | custom licence (see the repo) | Multi-view markerless motion capture toolbox. |
| [**Kimodo**](https://github.com/nv-tlabs/kimodo) | Apache-2.0 | Motion generation model for articulated character animation. |
| [**GVHMR**](https://github.com/zju3dv/GVHMR) | custom licence (see the repo) | World-grounded human motion capture from monocular video. |
| [**anymove**](https://github.com/patch-gg/anymove) | Apache-2.0 | AI mocap for arbitrary creature rigs, exported as fitted GLB. |

## Testing, CI & profiling

| Project | Licence | What it does |
|---|---|---|
| [**Unity Builder**](https://github.com/game-ci/unity-builder) | MIT | GitHub Action that builds Unity projects for multiple platforms. |
| [**GameCI Docker**](https://github.com/game-ci/docker) | MIT | Docker images with Unity editors for reproducible CI jobs. |

## Pipeline & optimisation

| Project | Licence | What it does |
|---|---|---|
| [**Assimp**](https://github.com/assimp/assimp) | custom licence (see the repo) | Multi-format 3D import library with a CLI converter. |
| [**AssetRipper**](https://github.com/AssetRipper/AssetRipper) | GPL-3.0 | Extracts and converts Unity assets into common formats. |
| [**Draco**](https://github.com/google/draco) | Apache-2.0 | Mesh compression library for glTF geometry. |
| [**Basis Universal**](https://github.com/BinomialLLC/basis_universal) | Apache-2.0 | Supercompressed GPU texture formats for every platform. |
| [**DirectXTex**](https://github.com/microsoft/DirectXTex) | MIT | Texture processing and BC compression tools including texconv. |
| [**UnityPy**](https://github.com/K0lb3/UnityPy) | MIT | Python library to read and modify Unity asset bundles. |
| [**KTX-Software**](https://github.com/KhronosGroup/KTX-Software) | custom licence (see the repo) | KTX2 and Basis texture tools, transcoders and libraries. |
| [**ASTC Encoder**](https://github.com/ARM-software/astc-encoder) | Apache-2.0 | ASTC texture compression tooling for mobile and handheld targets. |
| [**glTF Validator**](https://github.com/KhronosGroup/glTF-Validator) | Apache-2.0 | Checks glTF assets for spec compliance and errors. |

## Pipeline, storage and operations

| Tool | Use it for |
|---|---|
| [**Cloudflare R2**](https://www.cloudflare.com/developer-platform/products/r2/) | Object storage for big binaries (models, textures, builds) with no egress fees |
| [**gitleaks**](https://github.com/gitleaks/gitleaks) | Secret scanning on every commit, push and CI run |
| [**FFmpeg**](https://ffmpeg.org) | Turning check-shot frames into time-lapse videos |
| [**Uptime Kuma**](https://github.com/louislam/uptime-kuma) | Self-hosted uptime monitoring for your game backend and tools |
| [**GlitchTip**](https://glitchtip.com) | Open-source crash and error reporting (Sentry-compatible) |
| [**Nakama**](https://github.com/heroiclabs/nakama) | Open-source game server: accounts, saves, leaderboards, multiplayer |
| [**SQLite**](https://sqlite.org) | The journal: one file, full-text search, zero servers |

---

<sub>Missing a tool you rely on? Open an issue with the link, licence and what it does in your pipeline. Product names are trademarks of their owners; listing does not imply endorsement.</sub>
