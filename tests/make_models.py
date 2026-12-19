#!/usr/bin/env python3
"""make_models.py <outdir>: small glTF models with known faults, standard library only."""
import base64, json, os, struct, sys, zlib


def png(w, h):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    rows = b"".join(b"\0" + b"".join(bytes(((x * 60) % 256, (y * 60) % 256, 160)) for x in range(w)) for y in range(h))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def solid_png(w, h, rgba):
    """a one-colour PNG; with an alpha value it is RGBA"""
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))
    kind = 6 if len(rgba) == 4 else 2
    rows = b"".join(b"\0" + bytes(rgba) * w for _ in range(h))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, kind, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def box(sx, sy, sz):
    """24 vertices, 12 triangles, standing on y=0"""
    pos, uv, idx = [], [], []
    hx, hz = sx / 2, sz / 2
    c = [(-hx, 0, -hz), (hx, 0, -hz), (hx, sy, -hz), (-hx, sy, -hz), (-hx, 0, hz), (hx, 0, hz), (hx, sy, hz), (-hx, sy, hz)]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 4, 7, 3), (1, 2, 6, 5), (3, 7, 6, 2), (0, 1, 5, 4)]:
        n = len(pos)
        pos += [c[i] for i in f]
        uv += [(0, 1), (0, 0), (1, 0), (1, 1)]
        idx += [n, n + 1, n + 2, n, n + 2, n + 3]
    return pos, uv, idx


def model(parts, textured=True, uv_fn=None, flip=False, drop=0, mirror=False, twin=False, tex_size=(4, 4), split=False):
    """parts: (name, size, translation); uv_fn(name, uv) gives the coordinates, or None for no TEXCOORD_0"""
    blob = bytearray()
    g = {"asset": {"version": "2.0"}, "scene": 0, "scenes": [{"nodes": []}], "nodes": [], "meshes": [], "accessors": [], "bufferViews": []}

    def view(data):
        while len(blob) % 4:
            blob.append(0)
        g["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        blob.extend(data)
        return len(g["bufferViews"]) - 1

    def acc(data, kind, count, typ, extra=None):
        a = {"bufferView": view(data), "componentType": kind, "count": count, "type": typ}
        a.update(extra or {})
        g["accessors"].append(a)
        return len(g["accessors"]) - 1

    for name, size, at in parts:
        pos, uv, idx = box(*size)
        if split:
            pos, uv, idx = [pos[i] for i in idx], [uv[i] for i in idx], list(range(len(idx)))
        if flip:
            idx = [idx[k + o] for k in range(0, len(idx), 3) for o in (0, 2, 1)]
        if drop:
            idx = idx[:-3 * drop]
        p = acc(b"".join(struct.pack("<3f", *v) for v in pos), 5126, len(pos), "VEC3",
                {"min": [min(v[i] for v in pos) for i in range(3)], "max": [max(v[i] for v in pos) for i in range(3)]})
        uv = uv_fn(name, uv) if uv_fn else uv
        i_attrs = {"POSITION": p}
        if uv is not None:
            i_attrs["TEXCOORD_0"] = acc(b"".join(struct.pack("<2f", *v) for v in uv), 5126, len(uv), "VEC2")
        i = acc(struct.pack("<%dH" % len(idx), *idx), 5123, len(idx), "SCALAR")
        prim = {"attributes": i_attrs, "indices": i}
        if textured:
            prim["material"] = 0
        prims = [prim]
        if twin:
            # a second primitive on a shifted copy, as bark and leaves share a mesh
            q = acc(b"".join(struct.pack("<3f", v[0] + 0.5, v[1], v[2]) for v in pos), 5126, len(pos), "VEC3",
                    {"min": [min(v[i] for v in pos) + (0.5 if i == 0 else 0) for i in range(3)], "max": [max(v[i] for v in pos) + (0.5 if i == 0 else 0) for i in range(3)]})
            prims.append({"attributes": {"POSITION": q}, "indices": i})
        g["meshes"].append({"primitives": prims})
        g["scenes"][0]["nodes"].append(len(g["nodes"]))
        g["nodes"].append({"name": name, "mesh": len(g["meshes"]) - 1, "translation": list(at)})
        if mirror:
            g["nodes"][-1]["scale"] = [-1, 1, 1]
    if textured:
        g["images"] = [{"mimeType": "image/png", "bufferView": view(png(*tex_size))}]
        g["textures"] = [{"source": 0}]
        g["materials"] = [{"pbrMetallicRoughness": {"baseColorTexture": {"index": 0}}}]
    g["buffers"] = [{"byteLength": len(blob)}]
    return g, bytes(blob)


def pane(mode):
    """a good house with a red, see-through (or cut-out) cube around the camera side"""
    g, blob = model([("walls", (4, 3, 4), (0, 0, 0)), ("glass", (6, 4, 6), (0, 0, 0))], False)
    g["materials"] = [{"pbrMetallicRoughness": {"baseColorFactor": [0, 0, 1, 1]}},
                      {"alphaMode": mode, "pbrMetallicRoughness": {"baseColorFactor": [1, 0, 0, 0.3]}}]
    for i, m in enumerate(g["meshes"]):
        m["primitives"][0]["material"] = i
    return g, blob


def glb(g, blob):
    js = json.dumps(g).encode()
    js += b" " * (-len(js) % 4)
    blob += b"\0" * (-len(blob) % 4)
    return struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(blob)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(blob), 0x004E4942) + blob


def house(lift=0.0, scale=1.0, tex=True, gap=0.0, roof="roof", uv_fn=None, **more):
    s = scale
    return model([("walls", (6 * s, 3 * s, 5 * s), (0, lift, 0)), (roof, (6 * s, 1 * s, 5 * s), (0, lift + 3 * s + gap, 0))], tex, uv_fn, **more)


def mixed():
    """one part, two primitives: leaves with a texture and coordinates, and bark (a shifted copy) with neither"""
    return model([("tree", (1, 3, 1), (0, 0, 0))], twin=True)


def skinned(variant="ok"):
    """a box with two joints: ok, unweighted, loose (weights not adding to 1), over4, disconnected, noweights"""
    g, blob = model([("body", (1, 2, 1), (0, 0, 0))])
    nv = 24

    def view(data):
        while len(blob) % 4:
            blob.append(0)
        g["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        blob.extend(data)
        return len(g["bufferViews"]) - 1

    blob = bytearray(blob)
    weights = {"ok": (0.5, 0.5, 0, 0), "loose": (0.3, 0.3, 0, 0), "over4": (0.5, 0.5, 0, 0)}.get(variant, (0.5, 0.5, 0, 0))
    j = b"".join(struct.pack("<4B", 0, 1, 0, 0) for _ in range(nv))
    w = b"".join(struct.pack("<4f", *(((0, 0, 0, 0) if variant == "unweighted" and k < 12 else weights))) for k in range(nv))
    attrs = g["meshes"][0]["primitives"][0]["attributes"]
    if variant != "noweights":
        g["accessors"].append({"bufferView": view(j), "componentType": 5121, "count": nv, "type": "VEC4"})
        attrs["JOINTS_0"] = len(g["accessors"]) - 1
        g["accessors"].append({"bufferView": view(w), "componentType": 5126, "count": nv, "type": "VEC4"})
        attrs["WEIGHTS_0"] = len(g["accessors"]) - 1
    if variant == "over4":
        g["accessors"].append({"bufferView": view(j), "componentType": 5121, "count": nv, "type": "VEC4"})
        attrs["JOINTS_1"] = len(g["accessors"]) - 1
        g["accessors"].append({"bufferView": view(b"".join(struct.pack("<4f", 0.1, 0, 0, 0) for _ in range(nv))), "componentType": 5126, "count": nv, "type": "VEC4"})
        attrs["WEIGHTS_1"] = len(g["accessors"]) - 1
    ident = struct.pack("<16f", 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1) * 2
    g["accessors"].append({"bufferView": view(ident), "componentType": 5126, "count": 2, "type": "MAT4"})
    base = len(g["nodes"])
    g["nodes"] += [{"name": "hips", "children": [] if variant == "disconnected" else [base + 1]}, {"name": "spine"}]
    g["scenes"][0]["nodes"] += [base] + ([base + 1] if variant == "disconnected" else [])
    g["skins"] = [{"joints": [base, base + 1], "inverseBindMatrices": len(g["accessors"]) - 1}]
    g["nodes"][0]["skin"] = 0
    g["buffers"][0]["byteLength"] = len(blob)
    return g, bytes(blob)


def atlas(gap):
    """each of the six faces in its own cell of a 3 x 2 grid, shrunk by gap on each side"""
    def lay(name, uv):
        out = []
        for k, (u, v) in enumerate(uv):
            face, cx, cy = k // 4, (k // 4) % 3, (k // 4) // 3
            out.append(((cx + gap + u * (1 - 2 * gap)) / 3, (cy + gap + v * (1 - 2 * gap)) / 2))
        return out
    return lay


def textured(role, rgba=None, uri=None):
    """a house whose material has one more map: role normal, or base to replace the base colour texture"""
    g, blob = house()
    blob = bytearray(blob)
    img = {"uri": uri} if uri else {"mimeType": "image/png"}
    if not uri:
        while len(blob) % 4:
            blob.append(0)
        data = solid_png(4, 4, rgba)
        g["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
        blob.extend(data)
        img["bufferView"] = len(g["bufferViews"]) - 1
    g["images"].append(img)
    g["textures"].append({"source": len(g["images"]) - 1})
    mat = g["materials"][0]
    if role == "normal":
        mat["normalTexture"] = {"index": len(g["textures"]) - 1}
    else:
        mat["pbrMetallicRoughness"]["baseColorTexture"] = {"index": len(g["textures"]) - 1}
    g["buffers"][0]["byteLength"] = len(blob)
    return g, bytes(blob)


def glowing(strength):
    """a house in dark paint, giving off red light (KHR_materials_emissive_strength when strength is given)"""
    g, blob = model([("walls", (6, 3, 5), (0, 0, 0)), ("roof", (6, 1, 5), (0, 3, 0))], False)
    mat = {"pbrMetallicRoughness": {"baseColorFactor": [0.05, 0.05, 0.05, 1]}}
    if strength:
        mat["emissiveFactor"] = [1, 0.1, 0.1]
        mat["extensions"] = {"KHR_materials_emissive_strength": {"emissiveStrength": strength}}
        g["extensionsUsed"] = ["KHR_materials_emissive_strength"]
    g["materials"] = [mat]
    for m in g["meshes"]:
        m["primitives"][0]["material"] = 0
    return g, blob


def only_walls(change):
    return lambda name, uv: change(uv) if name == "walls" else uv


# one face painted ten times smaller than the others, all of them on one point, none at all
mirror_face = only_walls(lambda uv: [(1 - u, v) if k < 4 else (u, v) for k, (u, v) in enumerate(uv)])
shrink_roof = lambda name, uv: [(u * 0.05, v * 0.05) for u, v in uv] if name == "roof" else uv
shrunk = only_walls(lambda uv: [(u * 0.1, v * 0.1) if k < 4 else (u, v) for k, (u, v) in enumerate(uv)])
pointed = only_walls(lambda uv: [(0.5, 0.5) for _ in uv])
absent = only_walls(lambda uv: None)


EXPECT = ["--height", "4", "--footprint", "6x5", "--parts", "walls,roof", "--tris", "24"]
CASES = [("good", house(), []), ("floating", house(lift=0.5), ["floating"]), ("sunk", house(lift=-0.4), ["below_ground"]),
         ("too_big", house(scale=1.75), ["footprint", "height"]), ("detached", house(gap=0.8), ["detached_parts", "height"]),
         ("part_missing", house(roof="lid"), ["missing_part"]), ("untextured", house(tex=False), ["no_texture"]),
         ("uv_stretch", house(uv_fn=shrunk), ["uv_stretch"]), ("uv_degenerate", house(uv_fn=pointed), ["uv_degenerate"]),
         ("uv_missing", house(uv_fn=absent), ["uv_missing"]),
         ("inside_out", house(flip=True), ["inside_out", "inside_out"]), ("mirrored", house(mirror=True), []),
         ("npot", house(tex_size=(5, 3)), []),
         ("uv_mirror", house(uv_fn=mirror_face), []), ("uv_tight", house(uv_fn=atlas(0.0005)), []), ("uv_spaced", house(uv_fn=atlas(0.04)), []),
         ("split", house(split=True), []), ("overlap", house(gap=-0.3), []), ("roof_dense", house(uv_fn=shrink_roof), [])]


def main(out):
    os.makedirs(out, exist_ok=True)
    manifest = []
    for name, (g, blob), faults in CASES:
        open(os.path.join(out, name + ".glb"), "wb").write(glb(g, blob))
        manifest.append({"file": name + ".glb", "faults": faults, "args": EXPECT})
    for mode in ("OPAQUE", "BLEND", "MASK"):
        open(os.path.join(out, "pane_%s.glb" % mode.lower()), "wb").write(glb(*pane(mode)))
    g, blob = house()
    open(os.path.join(out, "separate.bin"), "wb").write(blob)
    g["buffers"][0]["uri"] = "separate.bin"
    json.dump(g, open(os.path.join(out, "separate.gltf"), "w"))
    g["buffers"][0]["uri"] = "data:application/octet-stream;base64," + base64.b64encode(blob).decode()
    json.dump(g, open(os.path.join(out, "embedded.gltf"), "w"))
    manifest += [{"file": f, "faults": [], "args": EXPECT} for f in ("separate.gltf", "embedded.gltf")]
    open(os.path.join(out, "mixed.glb"), "wb").write(glb(*mixed()))
    manifest.append({"file": "mixed.glb", "faults": [], "args": []})
    for v, faults in (("ok", []), ("unweighted", ["rig_unweighted"]), ("loose", ["rig_weights_not_normalized"]), ("over4", ["rig_over_4_influences"]),
                      ("disconnected", ["rig_disconnected"]), ("noweights", ["rig_no_weights"])):
        open(os.path.join(out, "rig_%s.glb" % v), "wb").write(glb(*skinned(v)))
        manifest.append({"file": "rig_%s.glb" % v, "faults": faults, "args": []})
    for name, faults, args in (("tex_flat_normal", ["texture_blank"], ()), ("tex_wrong_normal", ["normal_map_suspect"], ()), ("tex_missing", ["texture_missing"], ()),
                               ("tex_clear", ["texture_blank"], ())):
        built = {"tex_flat_normal": textured("normal", (128, 128, 255)), "tex_wrong_normal": textured("normal", (200, 50, 40)),
                 "tex_missing": textured("normal", uri="nope.png"), "tex_clear": textured("base", (10, 200, 10, 0))}[name]
        open(os.path.join(out, name + ".glb"), "wb").write(glb(*built))
        manifest.append({"file": name + ".glb", "faults": faults, "args": []})
    open(os.path.join(out, "big_tex.glb"), "wb").write(glb(*house(tex_size=(64, 48))))
    open(os.path.join(out, "dark.glb"), "wb").write(glb(*glowing(0)))
    open(os.path.join(out, "glow.glb"), "wb").write(glb(*glowing(3)))
    open(os.path.join(out, "open_box.glb"), "wb").write(glb(*house(drop=2)))
    manifest.append({"file": "open_box.glb", "faults": [], "args": []})
    json.dump(manifest, open(os.path.join(out, "manifest.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
