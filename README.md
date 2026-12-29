<p align="center"><img src="docs/icon.svg" width="112" alt="diavolo icon: a horned box on a ground grid"></p>

# diavolo

Check and look at a glTF model in under a second: one small program, no Blender,
no GPU. Made for agents that build 3D assets: JSON out, meaningful exit codes.

diavolo is part of [Machin Technologies](https://machin-technologies.intrane.fr/), 3D tools your coding agent can drive.

## Where it fits

diavolo does not model. Make the asset with whatever you like, then point
diavolo at the glTF that came out.

| Tool | What it is | Reach for it to |
|---|---|---|
| [Blender](https://www.blender.org) | full 3D application, scriptable | model, rig, animate, final renders |
| [Angelo](https://github.com/call-me-sensei-app/angelo) | Blender fork for AI agents | the same, with tools and checks for agents |
| [Sculta](https://github.com/wrong-nebula/sculta) | small Rust modeling engine for agents (GPL-3.0) | build geometry from code; it has its own lint and renderer |
| [ossature](https://github.com/javimosch/ossature) | auto-rigging for humanoid characters, for coding agents | rig a character (skeleton, skin weights, humanoid bone names) |
| [elan](https://github.com/javimosch/elan) | animation clips from poses, for coding agents | make and edit animation, face animation included |
| **diavolo** | checker and viewer, not a modeller | check the exported file, and what an export changed |

If the tool that made a model already checks what you care about, that may be
enough. diavolo is for a check that reads the delivered file, whoever made it,
in places where Blender is too heavy (CI, a small container, many files).

diavolo has been tried on exports from Angelo 2.3.0 and 2.5.0, gltfpack and (one small
scene) Sculta 0.4.7.

## How much of Angelo, and how fast

- **Coverage: 27 of 31 (87%).** The 31 are the things in Angelo's release notes that make sense on a model *file* from a
  command line: read it, inspect it, check it, see it, compare it, fix small things, check it against an engine's
  budget. Modeling, sculpting, cloth and other simulation, Cycles, AI media and the chat UI are left out of the 31 on
  purpose (they are authoring in a live scene); against all of Angelo the share is far smaller. Four rows are not done and left out on purpose (see the *why* below): three belong to other tools (animation clips and
  face animation to elan, humanoid rig bone names to ossature) and one is not worth the code (cross-section). The list, the status of
  each row and the next slices are in [docs/ROADMAP.md](docs/ROADMAP.md).
- **Speed.** On 240 small models, one process: diavolo 0.22 s (0.065 s with 4 workers), Blender 5.2.4 1.7 s, Angelo
  2.5.0 1.6 s, each running the same work in one session; about 7 to 25 times faster. On one big plain mesh (653k
  triangles) it is 1.25 s against 3.0 s for the whole process, but a Blender or Angelo that is already running takes
  about as long as diavolo's whole run, with the same memory: there the gain is start-up only. Details, limits and how
  to rerun are in [Compared with Blender and Angelo](#compared-with-blender-and-angelo).

### Why some of Angelo's features are not here

- **Animation, face animation (morph targets) and humanoid bone names.** Angelo has them, and a model checker should not
  grow a second animation tool. They already exist as agent-first command line tools in the same family:
  [elan](https://github.com/javimosch/elan) makes animation clips from poses and
  [ossature](https://github.com/javimosch/ossature) rigs humanoid characters, bone names included. diavolo only reads
  what they write: `inspect` lists clips and their length and morph target names, and the rig checks (weights, joints,
  hierarchy) run on any skinned file, so it can verify what they export.
- **Cross-section.** `silhouette` and `shot` answer the same questions an agent has, for far less code.

Welding vertices and converting `.gltf` and `.glb` were left out at first because they write new files; diavolo now has a small
glTF writer (`weld`, `convert`), so they are in. Texture resizing and compressed (Draco, meshopt) files are not.

The whole family is at [Machin Technologies](https://machin-technologies.intrane.fr/).

## For agents

    curl -fsSL https://github.com/javimosch/diavolo/releases/latest/download/install.sh | sh
    diavolo guide

The installer verifies the checksum and puts the binary in `~/.local/bin`
(`DIAVOLO_DIR` changes that, `DIAVOLO_VERSION=v0.5.0` pins a release). There is
an [agent skill](skills/diavolo/SKILL.md) to copy into your agent's skills
folder, and [llms.txt](https://javimosch.github.io/diavolo/llms.txt).

![four views of sample models](docs/sheet.png)

Sample models: Avocado, Lantern, Box Vertex Colors and Water Bottle from
[glTF-Sample-Assets](https://github.com/KhronosGroup/glTF-Sample-Assets) (CC0).

    diavolo check model.glb [--height m] [--footprint WxD] [--parts a,b] [--tris n] [--profile web|mobile|desktop|unreal] [--apart]
    diavolo check props/ [--jobs n]                 many files: one summary and the files with problems
    diavolo check new.glb --against original.glb
    diavolo inspect model.glb                       what is in the file (materials, images, skins, animations, ...)
    diavolo fix in.glb -o out.glb --origin base --height 3
    diavolo silhouette model.glb [--against other.glb] [-o outlines.png]
    diavolo weld in.glb -o out.glb                  merge identical vertices, drop unused data
    diavolo shrink in.glb -o out.glb --max-texture 256   cut pictures to a size
    diavolo convert in.gltf -o out.glb              .gltf with files to one .glb, or back
    diavolo gap model.glb partA partB [--max-gap m] [--max-overlap m]
    diavolo density model.glb [--tolerance 4]       texels per metre per part
    diavolo lods lod0.glb lod1.glb ...               each level smaller, same size
    diavolo mcp                                     the commands as MCP tools over stdio
    diavolo shot model.glb [more.glb] -o sheet.png [--views 34,top,side,front,game] [--size px] [--fit]
    diavolo render layout.json [-o out.png] [--models dir] [--size WxH] [--retro [--orbit n [--video turn.mp4|turn.gif]]]
    diavolo diff before.png after.png [-o changes.png]
    diavolo scene layout.json [--models dir]        (experimental)
    diavolo assemble layout.json --models dir -o scene.glb   the layout as one .glb: each model copied once, every placement a node on the shared mesh
    diavolo world WORLD_DIR [--profile P]           a terroir world with a scene manifest: models present and within budget, props on the map
    diavolo guide                                   everything an agent needs to call it

Exit 0 clean, 2 problems found, 1 input unreadable.

## Usage telemetry

diavolo sends one anonymous usage event per `check`, `shot`, `render`, `diff` or `scene` run, after the result
is written: tool, version, event (`install` the first time, then `run` or `error`), verb, OS, CPU architecture,
exit class and time. Nothing else: no install id, no arguments, no model, texture or node names, no paths, no
error text, no hostname. `version`, `guide` and unknown commands send nothing.

- It is sent with `curl` in the background (2 second limit, no retry, failures are silent) and never changes
  output or exit code. Without `curl`, nothing is sent. diavolo itself links no TLS.
- The first run prints a 3-line notice on stderr, never on stdout.
- Off with `DIAVOLO_TELEMETRY=0` or `DO_NOT_TRACK=1`, or for good with `diavolo telemetry --off`. It is off
  by itself when `CI`, `GITHUB_ACTIONS`, `GITLAB_CI`, `BUILDKITE` and similar are set.
- `diavolo telemetry` prints the exact next payload, the endpoint and why it is on or off.
- The collector is `https://grange.intrane.fr/t`; `DIAVOLO_TELEMETRY_URL` points it at your own.

Protocol: [cli-telemetry-spec](https://github.com/javimosch/cli-telemetry-spec).

## check

`diavolo mcp` serves the commands as [Model Context Protocol](https://modelcontextprotocol.io) tools over stdio:
`{"mcpServers":{"diavolo":{"command":"diavolo","args":["mcp"]}}}`. `diavolo silhouette a.glb --against b.glb` compares
the outlines of two models from five views.

`diavolo fix in.glb -o out.glb --origin base --height 3` puts the origin at the base and scales to a height (one wrapper
node, nothing else changes). `check --profile web|mobile|desktop|unreal` (or `--max-tris`, `--max-texture`, ...) adds budgets
for triangles, texture size and memory, materials and draw calls; skinned models get rig checks.

`diavolo inspect model.glb` prints what is in a file (counts, meshes and their attributes, materials, images with sizes,
skins, animations, morph targets). `check` also reports mesh health: `inside_out`, `degenerate_tris`, `repeated_tris`, and
with `--closed` `not_watertight`.

`diavolo check props/` (a folder, or several files; `--jobs n`) checks them all in parallel and prints one summary plus the
files that have a problem.

`--no-ground` skips `floating` and `below_ground` when the model's origin is not at its base.
`--no-texture` skips `no_texture` for models that use flat or vertex colours.

Size, lowest point, triangle count, textures, part names, and problems:
`floating`, `below_ground`, `detached_parts`, `no_texture`, texture coordinates
(`uv_missing`: a texture but no coordinates, `uv_degenerate`: nearly all triangles have no area in
the texture, `uv_stretch`: over 10% of a part's surface painted at a scale more than 4
times off from the rest), and against what you
expect `height`, `footprint`, `missing_part`, `tris`. Coordinates outside 0..1 and
texture area used twice are only listed in `notes`: tiled and mirrored textures do both
on purpose. Units are metres, y is up.
The ground checks assume the origin is at the base of the model.
Parts count as connected when their boxes touch; triangles are not intersected.

`check new.glb --against original.glb` answers what an edit or export changed:
`missing_part`, `added_part`, `part_changed` (triangles, size or place of a named
part), `tris`, `size`, `moved`, `textures` (fewer images), and for each part's base
colour texture `texture_resized` (other size), `texture_changed` (mean error over 5/255,
or over 5% of points off by more than 32; a lossy re-encode shows up here) and
`texture_lost`. Exit 0 means none of these. It does not compare other materials, and
the file's own problems (`floating` and so on) are left out. Only the first texture of
each part is compared, on a grid of at most 512 x 512.

## shot

One row per model, one column per view, on a ground grid (its step, 1 m for house-sized models, is in `grid_m`). Rows
share one scale, so before and after compare; `--fit` frames each model alone.

## render and diff

`render` draws a layout (ground, roads, placed models, vehicles) from a camera
given as position, look-at point and vertical angle, and reports instances and
triangles per model. `diavolo guide` has the layout format. No shadows.
`diff` reports the share of changed pixels and their bounding box; exit 2 means
the pictures differ.

`shot` also takes `--flat` (base colour, no light), `--px n` (each cell as if
drawn n pixels wide) and `--no-labels`.

`shot --clip NAME` poses the model by one of its animation clips (name or index) and draws one row per time:
4 frames spread over the clip, or `--frames n`, or the seconds given by `--at 0,0.5,1`.

## What it reads

glTF 2.0 `.glb` and `.gltf` (external or embedded buffers), triangle lists,
vertex colours; PNG, JPEG and WebP textures. Meshopt, Draco and
quantized geometry (`EXT_meshopt_compression`, `KHR_draco_mesh_compression`,
`KHR_mesh_quantization`) and `KHR_texture_transform` are read. Draco and the textures go
through libdraco, libpng, libjpeg-turbo and libwebp.

glTF alpha (`BLEND`, `MASK`) is drawn by `render` and `shot`.

Skinned meshes are shown in bind pose (quantized ones in the pose of their nodes) unless `shot --clip` poses them.
Not supported: PBR, shadows, morph targets, sparse accessors, posing a Draco-compressed skinned mesh, CMYK JPEG and KTX2 textures
(the mesh is drawn untextured, with a note). What cannot be read correctly is
refused or listed in `notes`.

## Compared with Blender and Angelo

The same ten model faults and four sample models, checked by diavolo 0.2.2, by
Blender 5.3.0 running [our script](bench/blender_check.py), and by the
[Angelo](https://github.com/call-me-sensei-app/angelo) 2.3.0 binary (a Blender
fork) running that same script. Measured 2026-12-13 in a container with 6 cores
and 8 GB; median of three runs.

Since then diavolo has gained Draco and WebP decoding, and its download has grown
from 1.4 MB to about 4.5 MB; the table is what was measured with 0.2.2.

| | diavolo | Blender + script | Angelo + script |
|---|---|---|---|
| Fault cases right | 10/10 | 10/10 | 10/10 |
| Median check time | 1 ms | 424 ms | 439 ms |
| Peak memory | 11 MB | 297 MB | 308 MB |
| Download | 1.4 MB | 407 MB | 543 MB |
| Installed | 2 MB | 1.25 GB | 1.85 GB |

On the four sample models diavolo took 1 to 19 ms and the others 410 to 464 ms.

Read it with these limits:

- The Angelo column does **not** test Angelo's own checks (skeleton fit, UV
  inspection, engine export read-back and more), which diavolo does not have.
- We wrote the fault cases to match what `diavolo check` looks for.
- Most of the other tools' time is Blender starting; a Blender that is already
  running does not pay it again.

### Many files, and one big file (diavolo 0.15.0; Blender and Angelo measured on 2026-12-17)

The case that "a Blender that is already running" covers. diavolo was re-measured with 0.15.0 on 2026-12-18 (it got a little slower as checks were added: 0.18 s with 0.11.0). Measured 2026-12-17 in the shared 8-core container the
agents use, under load from other jobs (load average 4 to 11), so read the ratios, not the milliseconds. Blender 5.2.4
and Angelo 2.5.0 each run [one session](bench/blender_batch.py) that does the same work as `diavolo check` (size, lowest
point, triangle count) on every file; start-up is paid once.

| | diavolo, 1 worker | diavolo, 4 workers | Blender 5.2.4 | Angelo 2.5.0 |
|---|---|---|---|---|
| 240 small models (24 test files, ten copies), whole process | 0.22 s | 0.065 s | 1.70 s | 1.60 s |
| the same, time inside the file loop only | | | 1.23 s | 1.12 s |
| one synthetic 653k-triangle file, whole process | 1.25 s | | 3.0 s | 3.0 s |
| the same, import and check inside the session | | | 1.5 s | 1.2 s |
| peak memory on the big file | 365 MB | | 354 MB | 366 MB |

What it says:

- On many small files diavolo is about 7 times faster than a running Blender or Angelo with one worker and about 25
  times with four. Most of Blender's time is per-file import work.
- On one big plain mesh the gain is mostly Blender's start-up (2.5 times in total). Once the program is running, the
  import and check take about as long as diavolo's whole run, and memory is the same. diavolo's win is not there.
- diavolo does more per file here (texture coordinates, texture and parts checks) than the Blender script, which
  does not make the comparison more flattering to Blender.

The big file comes from [bench/make_big.py](bench/make_big.py) (`python3 bench/make_big.py big.glb`), the small ones from
`tests/data` and `tests/make_models.py`. The faults are not realistic assets; they are what the checks look for.

To rerun: make the cases with `blender -b --factory-startup -P
bench/make_fixtures.py -- fx`, then see [bench/run.py](bench/run.py).

## Install

Static Linux x86-64 binary with the installer above or from the releases page, or build from source with
[machin](https://github.com/javimosch/machin) 0.153.0 or later, a C++ compiler and the zlib, libpng, libjpeg, libwebp and libdraco
development packages: `./build.sh`. Releases use libdraco 1.5.7, built by
`tools/build-draco.sh`.

## Test

    python3 tests/test.py ./diavolo
    python3 tests/fuzz.py ./diavolo 500

MIT license.
