# Roadmap: what diavolo covers of Angelo

Source of the list: Angelo's own release notes (up to 2.5.0), read as a list of what it can do. No Angelo code was read.
diavolo stays a command line tool made for agents: one static binary, JSON out, exit codes, reads files (glTF/GLB), never opens a window.

## How the score works

Angelo is Blender plus an agent: modeling, sculpting, rigging, hair, cloth and soft-body simulation, Cycles, AI image and
video, animation tools, a chat UI. Most of that is **authoring in a live scene** and is not something a file-reading command
line tool should copy (use Blender, Angelo or Sculta for it). So the list has two parts:

- **In scope** (T): what an agent can ask of a model *file* from a command line: read it, inspect it, check it, see it, compare
  it, fix small things in it, hand it to an engine. Each item is one Angelo feature that has a file-level, headless version.
- **Out of scope** (O): listed at the bottom with the reason. Not counted in the score, and not hidden either.

Score = done items / (in-scope items - skipped items). Skipping rows raises it, so the share of all 31 is shown too. Against the whole of Angelo the share is far smaller (see "Out of scope").

Status: `done` (with the version), `next`, `later`, or `skipped` (with the reason; skipped rows leave the score).

## In scope

| # | Capability (Angelo has it as ...) | diavolo | Status |
|---|---|---|---|
| 1 | Read glTF/GLB, meshopt, quantized, Draco, PNG/JPEG/WebP | `check`, `shot`, `render` | done 0.5 |
| 2 | Inventory of a file: nodes, meshes, materials, textures, skins, animations, morph targets, extensions | `inspect` | done 0.12 |
| 3 | Size, height, footprint, ground contact | `check` | done 0.1 |
| 4 | Expected parts by name, triangle budget | `check --parts --tris` | done 0.1 |
| 5 | Detached parts | `check` | done 0.1 |
| 6 | Many files at once, fast on big scenes | `check folder/`, `--jobs` | done 0.11 |
| 7 | Contact sheet from several views, headless | `shot` | done 0.1 |
| 8 | Compare two renders | `diff` | done 0.3 |
| 9 | Compare an edit or export against its original (parts, size, textures) | `check --against` | done 0.4, 0.8 |
| 10 | UV inspection: missing, degenerate, stretch, outside tile, overlap | `check` | done 0.9 |
| 11 | UV inspection: islands too close for the padding, mirrored faces | `check` | done 0.15 |
| 12 | Texture budgets: size, power of two, format, memory | `check --profile` | done 0.13 |
| 13 | Texture sanity: blank or flat maps, a normal map that is flat, missing maps | `check` | done 0.15 |
| 14 | Material read-out: alpha mode, double sided, unlit, PBR values | `inspect`, `check` | done 0.12 |
| 15 | Volume checks: watertight, holes, flipped normals, inside-out (negative scale) | `check` | done 0.12 |
| 16 | Degenerate and duplicate geometry, loose vertices, non-finite numbers | `check` | done 0.12 |
| 17 | Gap or overlap between two parts | `check --parts-gap` | done 0.15 |
| 18 | Cross-section through a mesh | `section` | skipped: not worth the code: `silhouette` and `shot` cover it |
| 19 | Silhouette audit across views, and against a reference | `silhouette` | done 0.14 |
| 20 | Rig check: joints, hierarchy, weights add to 1, at most 4 influences, unweighted vertices | `check` | done 0.13 |
| 21 | Humanoid rig bone names mapped to a standard skeleton | `check --rig humanoid` | skipped: ossature does humanoid rigging |
| 22 | Animation read: clips, length, channels, bad keys, loop pop | `inspect`, `check` | skipped: elan does animation clips; `inspect` lists clips and lengths |
| 23 | Morph targets: count, names, the 52 ARKit face shapes | `check --morphs arkit` | skipped: face animation, elan's side; `inspect` lists morph target names |
| 24 | Engine export read-back with budgets: web, Godot, Unity, Unreal profiles | `check --profile` | done 0.13 |
| 25 | Fix origin and scale: put the origin at the base or centre, scale to a height | `fix` | done 0.13 |
| 26 | Weld duplicate vertices, drop unused data | `fix` | skipped: needs a geometry writer (welding rewrites the buffers) |
| 27 | Convert: .gltf to .glb and back, resize textures | `convert` | skipped: needs a GLB writer and image encoders for little gain |
| 28 | LOD set check: each level smaller, same footprint | `check --lods` | done 0.15 |
| 29 | Layout scenes from a JSON description and draw them | `scene` | done 0.4 (experimental) |
| 30 | Agent tool surface: the tools callable directly by an external agent (Angelo: MCP and CLI) | `diavolo mcp` | done 0.14 |
| 31 | Texel density report per part and across parts | `check` | done 0.15 |

Rows that only describe diavolo (light install, guide, exit codes, JSON reports) are not in the list: they are not Angelo
capabilities, and counting them would pad the score.

## Out of scope

Not counted. Each is authoring in a live scene, a service, or needs a GPU renderer.

- Modeling, sculpting, retopology, hair sculpting, anime/cel shading, scatter, decals, arrays, volumes (Blender/Angelo/Sculta).
- Rigging authoring (Rig from Markers, Transfer Rig, Flesh, Hand Grab, face capture), animation authoring, motion from words.
- Cloth, soft-body and other simulations; Cycles/EEVEE rendering; baking maps from high-poly sources.
- AI image, video and 3D generation (Media Studio), asset stores (Fab), the chat/viewport UI, lessons, shelves.

## Score

Updated with each release.

| Version | Done | In scope | Share |
|---|---|---|---|
| 0.11.0 | 10 | 31 | 32% |
| 0.12.0 | 14 | 31 | 45% |
| 0.13.0 | 18 | 31 | 58% |
| 0.14.0 | 20 | 31 | 65% |
| 0.14.0, 5 rows skipped (see the table) | 20 | 26 | 77% |
| 0.15.0, 6 rows skipped | 25 | 25 | 100% of the counted rows, 81% of the 31 |
