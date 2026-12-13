# The checks of `diavolo check`, written for Blender:
#   blender -b --factory-startup -P blender_check.py -- <file> [--height m] [--footprint WxD] [--parts a,b] [--tris n]
import bpy, json, sys

args = sys.argv[sys.argv.index("--") + 1:]
path, opts = args[0], dict(zip(args[1::2], args[2::2]))
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=path)
bpy.context.view_layer.update()
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
boxes, tris = {}, 0
for o in meshes:
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    boxes[o.name] = ([min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)])
    o.data.calc_loop_triangles()
    tris += len(o.data.loop_triangles)
lo = [min(b[0][i] for b in boxes.values()) for i in range(3)]
hi = [max(b[1][i] for b in boxes.values()) for i in range(3)]
issues = []
if lo[2] > 0.05:
    issues.append("floating")
if lo[2] < -0.05:
    issues.append("below_ground")


def touch(a, b):
    return all(a[0][i] <= b[1][i] + 0.05 and b[0][i] <= a[1][i] + 0.05 for i in range(3))


seen = {meshes[0].name}
queue = [meshes[0].name]
while queue:
    n = queue.pop()
    for m in boxes:
        if m not in seen and touch(boxes[n], boxes[m]):
            seen.add(m)
            queue.append(m)
if len(seen) < len(boxes):
    issues.append("detached_parts")
if not any(n.type == "TEX_IMAGE" for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes):
    issues.append("no_texture")


def off(got, want, tol):
    return got > want * (1 + tol) or got < want * (1 - tol)


if "--height" in opts and off(hi[2], float(opts["--height"]), 0.15):
    issues.append("height")
if "--footprint" in opts:
    w, d = map(float, opts["--footprint"].split("x"))
    sw, sd = hi[0] - lo[0], hi[1] - lo[1]
    if sw > w + 0.25 or sw < w * 0.6 or sd > d + 0.25 or sd < d * 0.6:
        issues.append("footprint")
if "--parts" in opts and any(p not in bpy.data.objects for p in opts["--parts"].split(",")):
    issues.append("missing_part")
if "--tris" in opts and off(tris, int(opts["--tris"]), 0.1):
    issues.append("tris")
print("RESULT " + json.dumps(issues), flush=True)
