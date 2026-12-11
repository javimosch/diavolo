# diavolo

Check and look at a glTF model in under a second: one small program, no Blender,
no GPU. Made for agents that build 3D assets: JSON out, meaningful exit codes.

![four views of sample models](docs/sheet.png)

Sample models: Avocado, Lantern, Box Vertex Colors and Water Bottle from
[glTF-Sample-Assets](https://github.com/KhronosGroup/glTF-Sample-Assets) (CC0).

    diavolo check model.glb [--height m] [--footprint WxD] [--parts a,b] [--tris n]
    diavolo shot model.glb [more.glb] -o sheet.png [--views 34,top,side,front,game] [--size px] [--fit]
    diavolo render layout.json [-o out.png] [--models dir] [--size WxH]
    diavolo diff before.png after.png [-o changes.png]
    diavolo scene layout.json [--models dir]        (experimental)
    diavolo guide                                   everything an agent needs to call it

Exit 0 clean, 2 problems found, 1 input unreadable.

## check

Size, lowest point, triangle count, textures, part names, and problems:
`floating`, `below_ground`, `detached_parts`, `no_texture`, and against what you
expect `height`, `footprint`, `missing_part`, `tris`. Units are metres, y is up.
The ground checks assume the origin is at the base of the model.
Parts count as connected when their boxes touch; triangles are not intersected.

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

## What it reads

glTF 2.0 `.glb` and `.gltf` (external or embedded buffers), triangle lists,
float positions, vertex colours, baseline JPEG and 8-bit PNG textures.

glTF alpha (`BLEND`, `MASK`) is drawn by `render` and `shot`.

Not supported: PBR, shadows, animation (skinned meshes are shown in
bind pose), sparse accessors, quantized meshes, progressive JPEG and WebP
textures. Draco and meshopt files can be checked from their declared boxes but
not drawn. What cannot be read correctly is refused or listed in `notes`.

## Install

Static Linux x86-64 binary on the releases page, or build from source with
[machin](https://github.com/javimosch/machin) 0.152.0 or later: `./build.sh`.

## Test

    python3 tests/test.py ./diavolo
    python3 tests/fuzz.py ./diavolo 500

MIT license.
