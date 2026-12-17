# make_big.py <out.glb> [parts] [grid]: a big synthetic glTF (parts x 2*grid*grid triangles), uncompressed, no textures.
# Default 8 x 2*202*202 = 652,864 triangles. For benchmarks; nothing here comes from a real asset.
import json, math, struct, sys
from array import array

out = sys.argv[1]
parts = int(sys.argv[2]) if len(sys.argv) > 2 else 8
n = int(sys.argv[3]) if len(sys.argv) > 3 else 202
pos, idx = array("f"), array("I")
for k in range(parts):
    for j in range(n + 1):
        for i in range(n + 1):
            x, z = i / n * 2 - 1, j / n * 2 - 1
            pos.extend((x + k * 2.2, 0.15 * math.sin(6 * x + k) * math.cos(6 * z), z))
    base = 0
    for j in range(n):
        for i in range(n):
            a = base + j * (n + 1) + i
            idx.extend((a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1))
nv = (n + 1) * (n + 1)
meshes, nodes, accs, views = [], [], [], []
pb, ib = pos.tobytes(), idx.tobytes()
for k in range(parts):
    po, io = k * nv * 12, k * n * n * 6 * 4
    views += [{"buffer": 0, "byteOffset": po, "byteLength": nv * 12, "target": 34962},
              {"buffer": 0, "byteOffset": len(pb) + io, "byteLength": n * n * 24, "target": 34963}]
    xs = [pos[3 * (k * nv + v)] for v in range(nv)]
    accs += [{"bufferView": 2 * k, "componentType": 5126, "count": nv, "type": "VEC3",
              "min": [min(xs), -0.15, -1.0], "max": [max(xs), 0.15, 1.0]},
             {"bufferView": 2 * k + 1, "componentType": 5125, "count": n * n * 6, "type": "SCALAR"}]
    meshes.append({"name": "part%d" % k, "primitives": [{"attributes": {"POSITION": 2 * k}, "indices": 2 * k + 1}]})
    nodes.append({"name": "part%d" % k, "mesh": k})
doc = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": list(range(parts))}], "nodes": nodes, "meshes": meshes,
       "accessors": accs, "bufferViews": views, "buffers": [{"byteLength": len(pb) + len(ib)}]}
j = json.dumps(doc).encode()
j += b" " * (-len(j) % 4)
body = pb + ib
body += b"\0" * (-len(body) % 4)
total = 12 + 8 + len(j) + 8 + len(body)
open(out, "wb").write(struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(body), b"BIN\0") + body)
