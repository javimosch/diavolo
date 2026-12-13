# blender -b --factory-startup -P make_fixtures.py -- <outdir>
# Writes small models with one known fault each, plus manifest.json (expected answers).
import bpy, json, sys, os

out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(out, exist_ok=True)
cases = []


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)


def box(name, sx, sy, sz, at=(0, 0, 0)):
    # Blender is z-up; the exporter turns it into glTF's y-up
    bpy.ops.mesh.primitive_cube_add(size=1, location=(at[0], at[1], at[2] + sz / 2))
    o = bpy.context.object
    o.name = name
    o.scale = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return o


def texture(o):
    img = bpy.data.images.new("t", 4, 4)
    img.pack()
    m = bpy.data.materials.new("m")
    m.use_nodes = True
    nodes = m.node_tree.nodes
    t = nodes.new("ShaderNodeTexImage")
    t.image = img
    bsdf = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
    m.node_tree.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    o.data.materials.append(m)


def house(lift=0.0, scale=1.0, tex=True, gap=0.0, roof_name="roof"):
    clear()
    parts = [box("walls", 6 * scale, 5 * scale, 3 * scale, (0, 0, lift)),
             box(roof_name, 6 * scale, 5 * scale, 1 * scale, (0, 0, lift + 3 * scale + gap))]
    if tex:
        for p in parts:
            texture(p)


def save(case, faults, args, **kw):
    path = os.path.join(out, case + ".glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", **kw)
    cases.append({"file": case + ".glb", "faults": faults, "args": args})


expect = ["--height", "4", "--footprint", "6x5", "--parts", "walls,roof", "--tris", "24"]
house(); save("good", [], expect)
house(lift=0.5); save("floating", ["floating"], expect)
house(lift=-0.4); save("sunk", ["below_ground"], expect)
house(scale=1.75); save("too_big", ["height", "footprint"], expect)
house(gap=0.8); save("roof_detached", ["detached_parts", "height"], expect)
house(roof_name="lid"); save("part_missing", ["missing_part"], expect)
house(tex=False); save("untextured", ["no_texture"], expect)
house()
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=0.3, location=(0, 0, 3.5))
texture(bpy.context.object)
save("over_budget", ["tris"], expect)
# the same good house in forms a stranger may send
house(); save("good_draco", [], expect, export_draco_mesh_compression_enable=True)
house()
bpy.ops.export_scene.gltf(filepath=os.path.join(out, "good_separate.gltf"), export_format="GLTF_SEPARATE")
cases.append({"file": "good_separate.gltf", "faults": [], "args": expect})
json.dump(cases, open(os.path.join(out, "manifest.json"), "w"), indent=1)
