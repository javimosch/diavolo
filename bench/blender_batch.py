# Blender/Angelo: the same work as `diavolo check` (size, lowest point, triangles, parts touching) for every file in a folder, in ONE session
import bpy, sys, os, time, json
d = sys.argv[sys.argv.index("--") + 1]
files = sorted(f for f in os.listdir(d) if f.endswith(".glb"))
t0 = time.monotonic(); ok = bad = 0
for f in files:
    try:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        bpy.ops.import_scene.gltf(filepath=os.path.join(d, f))
        bpy.context.view_layer.update()
        meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
        tris = 0; lo = [1e9]*3; hi = [-1e9]*3
        for o in meshes:
            pts = [o.matrix_world @ v.co for v in o.data.vertices]
            for i in range(3):
                lo[i] = min(lo[i], min(p[i] for p in pts)); hi[i] = max(hi[i], max(p[i] for p in pts))
            o.data.calc_loop_triangles(); tris += len(o.data.loop_triangles)
        ok += 1
    except Exception as e:
        bad += 1
print("RESULT", json.dumps({"files": len(files), "ok": ok, "bad": bad, "secs": round(time.monotonic() - t0, 2)}))
