# Changelog

## 0.22.0
- Quantized skinned meshes (`KHR_mesh_quantization`, as `gltfpack` writes them) are read: their joints are applied, so `check`, `inspect` and `shot` measure and draw them. (#1)
- `diavolo shot --clip NAME [--at s,s | --frames n]` poses the model by an animation clip (linear, step and cubic spline keys) and draws one row per time. (#2)
- `inspect` gives `tris: null`, not 0, when the geometry cannot be read.

## 0.21.0
- `diavolo assemble LAYOUT.json --models DIR -o scene.glb`: the layout `scene` and `render` read becomes one .glb. Each distinct model is copied once (meshes, materials, textures, accessors, views, one buffer; identical pictures stored once) and each placement is a node on the shared mesh, placed as `render` draws it (x east, y south is glTF z, yaw, h). A missing model is a typed error (exit 1), skinned or compressed models exit 2, bad options exit 80. (diavolo-oyj)
- `diavolo check --apart` skips `detached_parts`, for a scene of separate things.

## 0.20.0
- `diavolo world WORLD_DIR [--profile P]`: checks a terroir world folder with a scene manifest (terroir docs/SCENE.md): `scene.json` is valid `terroir-scene-0`, the lod distances are in order, every model it names (props, trees) is present and passes the profile budget (each model fault is reported under its own code), and every prop stands inside the map. Exit 0 clean, 2 issues, 1 unreadable. (terroir-jxk; river and road clashes are still `diavolo scene`.)

## 0.19.2
- render: a parked vehicle given only `"at"` renders, as the scene format documents (it failed with "a vehicle without from"). Found building a street slice for the neon-rain-spike.

## 0.19.1

- Agent interface (cli-output-spec, cli-guide-spec, 19 of 19 checks): `help-json` lists commands and exit codes; `guide` is JSON (`guide --human`
  or `--help` prints the text); `version` prints `{"ok":true,"tool":"diavolo","version":...}`; an unknown or incomplete command is a typed
  error with exit 80 (it was exit 1). Results and domain errors (exit 0 clean, 2 issues, 1 input unreadable) are unchanged.

## 0.19.0

- `diavolo shrink in.glb -o out.glb [--max-texture 256]`: pictures larger than the limit are cut down by dropping rows and columns
  (nearest) and written back as PNG; picture files next to the model go inside. Pictures with alpha and compressed meshes are left alone
  and listed in `kept`. Texture resizing was the part of `convert` left out in 0.16.

## 0.18.5

- `render` no longer allocates three small slices for every triangle's normal (about 150 bytes a triangle, 750 MB for a 5M-triangle city).

## 0.18.4

- Pictures are cut to the size they are used at while they are unpacked, never held whole: `render --retro` (256 px) and the texture
  sanity check (256 px sample) no longer decode a 512 px picture into an integer array and then shrink it.

## 0.18.3

- `scene`: an object's `yaw` is used. A turned rectangle covers the cells whose centres are inside it (same direction as `render`),
  so rotated lots stop reporting overlaps with the lots beside them. Found on a terroir city layout (163 false hits).

## 0.18.2

- `--retro` fog thinned to a fifth: at city scale the first value hid the whole city.

## 0.18.1

- `render --retro --orbit n` computes the ground once and frees each picture's memory (36 pictures of a 5M-triangle city had taken 22 GB).

## 0.18.0

- `render --retro`: the cheap look of an old game. 640x360 unless `--size` is given, no supersampling, textures cut to 256 pixels by
  dropping rows and columns, light in four steps, distance fog, a dusk sky. `--orbit n` writes n pictures of a full turn
  around the look point (`out_0001.png` ...).

## 0.17.0

- `shot` and `render` draw emissive light: `emissiveFactor`, `KHR_materials_emissive_strength` and the emissive texture are added to the lit
  colour, so lit windows and neon no longer draw dark. Found by drawing a pignon night city.

## 0.16.3

- `weld` matches vertices by a hash of their bytes (then compares them) instead of a hex string key per vertex: a 26 MB, 673k-vertex
  tower took 1.66 GB. The binary chunk is now assembled once instead of by repeated concatenation (also in `convert`).

## 0.16.1

- `weld` embeds picture files into the new .glb (found by welding 150 game assets: 4 had pictures next to the model and lost
  them when the output was written elsewhere). The other 146 welded files matched their originals under `--against`.

## 0.16.0

- A small glTF writer: a JSON tree (`jdom`) and a .glb assembler.
- `diavolo weld in.glb -o out.glb`: merges vertices that are identical in every attribute, drops vertices and accessors
  and buffer views nothing uses, and rewrites the binary chunk. The original is not touched. Draco and meshopt files, sparse
  accessors, morph targets and non-triangle primitives are refused or skipped with a reason.
- `diavolo convert in.gltf -o out.glb`: joins the buffers and embeds picture files; `in.glb -o out.gltf` splits the binary
  chunk into a .bin. No pixels or vertices change. Texture resizing is not included.

## 0.15.0

- Texture sanity in `check`: `texture_missing` (a map points at an image that cannot be read), `texture_blank` (a flat
  normal map, or a fully transparent base colour), `normal_map_suspect` (a "normal map" whose blue channel is low, so it is
  a colour image); solid-colour maps are notes.
- `diavolo gap model.glb a b`: distance or overlap depth between two parts' boxes (`--max-gap`, `--max-overlap`).
- `diavolo density model.glb`: texels per metre of each textured part against the model's; `density_mismatch` when a big
  part is off by more than `--tolerance` (4).
- `diavolo lods lod0.glb lod1.glb ...`: each level has fewer triangles and keeps the first level's size.
- UV notes from 0.14.1 (mirrored faces, islands closer than 4 texels).

## 0.14.1

- (0.14.1 notes, tuned on 2,429 game assets: the mirrored-face note is only for a few turned-over triangles, under a quarter of
  the part, since half is a mirrored model; the islands note only when a quarter or more of the islands are close.)
- `check` notes mirrored faces in the texture (triangles wound the other way round than most of the part) and texture
  islands closer than 4 texels to another island (colour bleeds across).

## 0.14.0

- `diavolo silhouette model.glb [--against other.glb] [-o outlines.png]`: the outline from five fixed views (front, side,
  top, two diagonals): width, height, area, how full its box is, mirror symmetry. With `--against`, how much the two
  outlines overlap in each view (intersection over union, shared frame), `silhouette_changed` under `--min-iou`
  (default 0.95), and a picture of the differences.
- `diavolo mcp`: the commands as Model Context Protocol tools over stdio (`diavolo_check`, `diavolo_inspect`,
  `diavolo_silhouette`, `diavolo_fix`, `diavolo_shot`, `diavolo_diff`). Each call runs the binary with the matching,
  shell-quoted arguments; pictures come back as image content. Add it to an agent with
  `{"mcpServers":{"diavolo":{"command":"diavolo","args":["mcp"]}}}`.

## 0.13.1

- Docs only: README, site and llms.txt state the coverage (18 of 31, 58%, with what is and is not counted) and the speed
  result with its limits; ROADMAP.md added. Version of record for the figures above is 0.13.0.

## 0.13.0

- `diavolo fix in.glb -o out.glb [--origin base|center|none] [--height m | --scale f]`: puts the origin at the base
  (middle of the footprint, lowest point at 0) or the centre and scales to a height, by wrapping the scene's roots in
  one new node. Geometry, textures and everything else stay as they are. The written file is read back and the report
  gives the size before and after.
- Budgets in `check`: `--profile web|mobile|desktop|unreal`, or single limits `--max-tris`, `--max-texture`,
  `--max-texture-mb`, `--max-materials`, `--max-draw-calls`, and `--pow2`. Codes: `budget_tris`, `budget_texture`,
  `budget_memory`, `budget_materials`, `budget_draw_calls`, `texture_not_pow2`.
- Rig checks in `check` for skinned models: `rig_bad_joint`, `rig_disconnected`, `rig_unweighted`,
  `rig_weights_not_normalized`, `rig_over_4_influences`, `rig_no_skin`, `rig_no_weights`; joint counts and joints that
  move no vertex are notes.

## 0.12.1

- `repeated_tris` counts a triangle drawn twice with the same facing; the same corners facing the other way (a
  double-sided card) are fine. `degenerate_tris` is an issue at half a part or more; fewer is a note. Found by running 0.12.0
  on 2,437 game assets (48 `repeated_tris` hits, mostly double-sided cards).

## 0.12.0

- `diavolo inspect model.glb`: what is in the file, read from its JSON: format, generator, extensions, counts, meshes
  (attributes, morph targets and their names), materials (alpha mode, double sided, unlit, factors, which maps),
  images (size, type), skins (joints), animations (length), triangle count and size.
- Mesh health in `check`: `inside_out` (a closed part whose triangles face inward), `degenerate_tris` (a fifth or more
  of a part has no area), `repeated_tris` (5% or more drawn twice). Open edges, edges shared by more than two triangles
  and inconsistent winding are notes; `--closed` makes open edges an issue (`not_watertight`).
- A mirrored node (negative scale) now keeps its triangles facing out, so it draws and measures right.

## 0.11.0

- `check` takes a folder or several files: `diavolo check props/ [--jobs n]` (4 workers by default). One JSON summary
  (`files`, `clean`, `problems`, `unreadable`, `issues` counts by code) and the full report of each file that has a
  problem, in sorted order. Exit 2 if any file has a problem, else 1 if any is unreadable, else 0. Not with `--against`.

## 0.10.1

- `check --no-texture` skips `no_texture`, for models with flat or vertex colours (41% of 2,300 game assets).

## 0.10.0

- `check --no-ground` skips `floating` and `below_ground`, for assets whose origin is not at the base (about half
  of 2,300 game assets tripped `below_ground`). Everything else is still checked.

## 0.9.2

- `uv_degenerate` is an issue only when 95% or more of a part's textured triangles are collapsed to a point; fewer
  is a note. In 2,300 game assets, tree leaves had 59-75% of their triangles on one texel of a colour atlas on purpose.

## 0.9.1

- `uv_missing` no longer fires on a part that mixes an untextured primitive without coordinates (bark) with a textured
  one (leaves): only triangles that wear a texture count. `uv_degenerate` is an issue only when over half of the
  part's triangles are collapsed; a few (caps, flat faces) are a note. Found by running 0.9.0 on 2,433 game assets.

## 0.9.0

- `check` looks at texture coordinates of parts with a base colour texture: `uv_missing`, `uv_degenerate` and
  `uv_stretch` are issues; coordinates outside 0..1 and texture area covered more than once are notes.

## 0.8.0

- `check --against` compares base colour textures: `texture_resized`, `texture_changed` (lossy re-encodes such as
  Angelo's default WebP show up) and `texture_lost`, one finding for parts that share a texture.
  Before, an export with smeared or shrunk textures passed.

## 0.7.1

- Faster loading of embedded textures and Draco meshes: the file bytes now reach the C libraries with one copy
  (`poke_bytes`, machin 0.153.0) instead of a byte-by-byte loop. Needs machin 0.153.0 to build.

## 0.7.0

- **Usage telemetry, on by default, off with one switch.** `check`, `shot`, `render`, `diff` and `scene` send one
  anonymous event (tool, version, install/run/error, verb, os, arch, exit class, time) through `curl`, after the
  result is written. No arguments, file names, paths or ids. A 3-line notice appears once on stderr.
  `DIAVOLO_TELEMETRY=0`, `DO_NOT_TRACK=1`, `diavolo telemetry --off` and CI environments turn it off;
  `diavolo telemetry` shows the exact payload. See the README and `diavolo guide`.

## 0.6.0

- `shot` and `render` are faster: only base colour textures are decoded, and PNG, JPEG and WebP go through
  libpng, libjpeg-turbo and libwebp.
- Progressive JPEG, interlaced and 16-bit PNG are now read.
- Building also needs libpng and libjpeg.

## 0.5.0

- Reads Draco geometry (`KHR_draco_mesh_compression`, through libdraco 1.5.7) and WebP textures (libwebp).
- Building now needs a C++ compiler, libwebp and libdraco. The static binary grows to about 3.9 MB.

## 0.4.0

- Reads meshopt-compressed (`EXT_meshopt_compression`) and quantized (`KHR_mesh_quantization`) geometry, with
  `KHR_texture_transform`. `check`, `shot` and `render` now work on such files.
- A mesh node without a name takes its nearest named ancestor's (gltfpack puts meshes in such children).
- Not yet: Draco geometry and WebP textures.

## 0.3.0

- `check --against original.glb`: what an edit or export changed (parts, triangles, size, place, images).
- README: speed and size compared with Blender and Angelo, with the scripts in `bench/`.

## 0.2.2

- Opaque PNG textures no longer take memory for an alpha table (a regression in 0.2.1).

## 0.2.1

- `render` and `shot` draw glTF alpha: `BLEND` parts are see-through and `MASK` parts are cut out. Before, both were solid.

## 0.2.0

- `render`: a whole scene layout from one camera at screen size, with instances and triangles per model.
- `diff`: which pixels changed between two stills.
- `shot`: a label on each cell, `--px` to judge detail from far, `--flat` for unlit colour, texture sizes, `--help`.

## 0.1.0

First release.

- `check`: size, triangles, textures, part names and placement problems of a glTF model, as JSON.
- `shot`: CPU stills from set angles, several models on one sheet.
- `scene` (experimental): 2D placement problems in a scene layout.

Linux x86-64, one static binary. See the README for what it does not read.
