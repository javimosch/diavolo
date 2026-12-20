---
name: diavolo
description: Check and look at glTF/GLB 3D models without Blender or a GPU - size, triangle count, floating or missing parts, mesh health, rig, engine budgets, an inventory of the file, fixing origin and scale, what an export or edit changed, contact-sheet renders and image diffs. Use after generating, editing or exporting a 3D asset, before reporting it as done.
---

# diavolo

One static binary (Linux x86-64). One JSON line per run.
Exit 0 clean, 2 problems found, 1 input unreadable.

## Install

    curl -fsSL https://github.com/javimosch/diavolo/releases/latest/download/install.sh | sh

Then run `diavolo guide`: it is the full reference for the installed version.

## Use

    diavolo check model.glb --height 3 --parts walls,roof --tris 5000
    diavolo check exported.glb --against original.glb
    # a clean check also looks at texture coordinates: uv_missing, uv_degenerate, uv_stretch.
    # origin not at the base, or flat/vertex colours? skip those issues: --no-ground, --no-texture
    diavolo check prop.glb --no-ground --no-texture
    diavolo silhouette a.glb --against b.glb -o outlines.png   # outlines from five views; overlap per view
    diavolo weld in.glb -o out.glb              # merge identical vertices, drop unused data (not for Draco/meshopt files)
    diavolo convert in.gltf -o out.glb          # one .glb, pictures embedded; or .glb to .gltf + .bin
    diavolo shrink m.glb -o small.glb --max-texture 256   # pictures cut to 256 px for a cheap viewer
    diavolo gap m.glb wheel body --max-gap 0.05   # parts apart or sunk into each other; also: density, lods
    diavolo mcp                                              # the commands as MCP tools over stdio
    diavolo fix in.glb -o out.glb --origin base --height 3   # origin at the base, scaled to 3 m
    diavolo check model.glb --profile web                    # budgets: web, mobile, desktop, unreal; rig checks on skinned models
    diavolo inspect model.glb         # what is in the file: materials, images, skins, animations, morph targets
    diavolo check props/ --jobs 4     # a whole folder: one summary + the files with problems
    # uv outside 0..1 and reused texture area are notes, not faults (tiling and mirroring do both)
    diavolo shot original.glb exported.glb -o sheet.png     # then look at the PNG
    diavolo diff before.png after.png -o changes.png
    diavolo render layout.json --models dir --retro --size 1200x896 -o shot.png   # a whole layout from one camera
    # layout: objects (at + size or cells, optional model/yaw/h) and vehicles (at for parked, from/to/t for moving)

## Read before trusting a result

- Exit 0 from `--against` means parts, triangles, size, place, image count and each part's base colour
  texture (size and pixels, first texture only) match. Other materials are not compared; render both
  with `shot` and `diff` them to see the picture.
- An export that merges objects loses their names, so parts show as `missing_part`.
  Export without merging if anything looks parts up by name.
- Read `notes[]`: it lists what was not read as is (for example a KTX2 texture).
- No PBR or shadows in renders, no animation, no sparse accessors.
- `render` is for blocking out a composition fast (seconds per still): flat sun, no rain, glow halos,
  reflections or fog colour beyond `--retro`'s dusk. Judge layout and silhouettes with it, then move to
  the engine for mood. It paints its own flat ground under the scene.
