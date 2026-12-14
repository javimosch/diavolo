#!/usr/bin/env python3
"""test.py <diavolo binary>: known faults are found, every model renders, bad input is refused."""
import json, os, struct, subprocess, sys, tempfile, zlib

exe = os.path.abspath(sys.argv[1])
here = os.path.dirname(os.path.abspath(__file__))
fails = []


def run(*args):
    return subprocess.run([exe, *args], capture_output=True, text=True, timeout=20)


def expect(label, ok, detail=""):
    if not ok:
        fails.append(label + " " + detail)


with tempfile.TemporaryDirectory() as d:
    subprocess.run([sys.executable, os.path.join(here, "make_models.py"), d], check=True)
    for c in json.load(open(os.path.join(d, "manifest.json"))):
        path = os.path.join(d, c["file"])
        p = run("check", path, *c["args"])
        r = json.loads(p.stdout)
        got = sorted(i["code"] for i in r.get("issues", []))
        expect("check " + c["file"], "error" not in r and got == sorted(c["faults"]), p.stdout)
        expect("exit " + c["file"], p.returncode == (2 if c["faults"] else 0), str(p.returncode))
        out = os.path.join(d, "o.png")
        p = run("shot", path, "-o", out, "--size", "96")
        expect("shot " + c["file"], p.returncode == 0 and open(out, "rb").read(4) == b"\x89PNG", p.stdout)
    good = os.path.join(d, "good.glb")
    for name, codes in (("good.glb", []), ("separate.gltf", []), ("part_missing.glb", ["added_part", "missing_part"]),
                        ("floating.glb", ["moved", "part_changed"]), ("too_big.glb", ["moved", "part_changed", "size"]),
                        ("untextured.glb", ["textures"])):
        p = run("check", os.path.join(d, name), "--against", good)
        r = json.loads(p.stdout)
        got = sorted(set(i["code"] for i in r.get("issues", [])))
        expect("against " + name, "error" not in r and got == codes and p.returncode == (2 if codes else 0), p.stdout)
    p = run("check", good, "--against", os.path.join(d, "absent.glb"))
    expect("against absent", p.returncode == 1 and "error" in p.stdout, p.stdout)
    junk = os.path.join(d, "junk.glb")
    open(junk, "wb").write(b"not a model at all")
    for args in (["check", junk], ["shot", junk], ["check", os.path.join(d, "absent.glb")], ["check", junk, "--nope", "1"], ["nonsense"]):
        p = run(*args)
        expect("refuse " + " ".join(args), p.returncode == 1 and "error" in p.stdout, p.stdout)
    expect("version", run("version").stdout.startswith("diavolo "))
    scene = os.path.join(d, "s.json")
    json.dump({"size": [20, 20], "objects": [{"id": "a", "at": [1, 1], "size": [3, 3]}, {"id": "b", "at": [2, 2], "size": [3, 3]}]}, open(scene, "w"))
    p = run("scene", scene)
    expect("scene overlap", p.returncode == 2 and "object_overlap" in p.stdout, p.stdout)
    good = os.path.join(d, "good.glb")
    p = run("shot", good, "-o", os.path.join(d, "o.png"), "--size", "128", "--flat", "--px", "32")
    expect("shot flat px", p.returncode == 0 and json.loads(p.stdout)["textures"] == [["4x4"]], p.stdout)
    p = run("shot", "--help")
    expect("help", p.returncode == 0 and "diavolo shot" in p.stdout, p.stdout)

    # alpha: the blue box shows through BLEND and a MASK under the cutoff, not through OPAQUE
    def centre(name):
        out = os.path.join(d, name + ".png")
        run("shot", os.path.join(d, name + ".glb"), "-o", out, "--size", "96", "--views", "front", "--flat", "--no-labels")
        b = open(out, "rb").read()
        data, at = b"", 8
        while at < len(b):
            n = struct.unpack(">I", b[at:at+4])[0]
            if b[at+4:at+8] == b"IDAT":
                data += b[at+8:at+8+n]
            at += 12 + n
        w = struct.unpack(">I", b[16:20])[0]
        raw = zlib.decompress(data)
        i = 55 * (w * 3 + 1) + 1 + 48 * 3
        return tuple(raw[i:i+3])

    red, mixed, cut = centre("pane_opaque"), centre("pane_blend"), centre("pane_mask")
    expect("alpha opaque", red[0] > 200 and red[2] < 40, str(red))
    expect("alpha blend", mixed[0] > 30 and mixed[2] > 100, str(mixed))
    expect("alpha mask", cut[0] < 40 and cut[2] > 200, str(cut))

    # render: a model and an unmodelled object seen from above, then diff
    layout = os.path.join(d, "r.json")
    json.dump({"size": [40, 40], "ground": [{"rect": [0, 18, 40, 4], "kind": "road"}], "camera": {"at": [20, 45, 25], "look": [20, 20, 0], "fov": 40},
               "objects": [{"id": "h", "at": [14, 10], "size": [6, 5], "model": "good.glb"}, {"id": "b", "at": [24, 10], "size": [3, 3]}]}, open(layout, "w"))
    one, two = os.path.join(d, "r1.png"), os.path.join(d, "r2.png")
    p = run("render", layout, "-o", one, "--size", "160x90")
    r = json.loads(p.stdout)
    expect("render", p.returncode == 0 and r.get("tris_in_view") == 24 + 9 * 10 and not r.get("missing"), p.stdout)
    p = run("diff", one, one)
    expect("diff same", p.returncode == 0 and json.loads(p.stdout)["changed_pixels"] == 0, p.stdout)
    run("render", layout, "-o", two, "--size", "160x90", "--camera", "22,45,25,22,20,0,40")
    p = run("diff", one, two, "-o", os.path.join(d, "c.png"))
    expect("diff changed", p.returncode == 2 and json.loads(p.stdout)["changed_pct"] > 0, p.stdout)

# compressed geometry, as Angelo's web export (meshopt) and gltfpack -cc (quantized too) write it
data = os.path.join(here, "data")
original = os.path.join(data, "original.glb")
with tempfile.TemporaryDirectory() as d:
    ref = os.path.join(d, "ref.png")
    run("shot", original, "-o", ref, "--size", "256", "--no-labels")
    # *_apart keeps Angelo's default WebP textures, the others keep the PNG
    for name in ("angelo_meshopt", "gltfpack_cc", "angelo_apart", "angelo_draco"):
        path = os.path.join(data, name + ".glb")
        p = run("check", path, "--against", original)
        expect("against " + name, p.returncode == 0 and json.loads(p.stdout)["issues"] == [], p.stdout)
        out = os.path.join(d, name + ".png")
        p = run("shot", path, "-o", out, "--size", "256", "--no-labels")
        expect("shot " + name, p.returncode == 0 and "not decoded" not in p.stdout, p.stdout)
        changed = json.loads(run("diff", ref, out).stdout)["changed_pct"]
        # the WebP export is lossy: its texture really is softer than the PNG (8% of pixels move)
        expect("same picture " + name, changed < (12 if name == "angelo_apart" else 1), str(changed))
    p = run("check", os.path.join(data, "angelo_default.glb"), "--against", original)
    codes = sorted(set(i["code"] for i in json.loads(p.stdout)["issues"]))
    expect("merged export", codes == ["added_part", "missing_part"], p.stdout)

# image formats: the same picture whichever way it is stored
def pic(name):
    return os.path.join(data, "img_" + name)


with tempfile.TemporaryDirectory() as d:
    for a, b in (("rgb.png", "palette.png"), ("rgb.png", "interlaced.png"), ("rgb.png", "deep.png"), ("base.jpg", "progressive.jpg")):
        p = run("diff", pic(a), pic(b))
        expect("same pixels " + b, p.returncode == 0, p.stdout)
    p = run("shot", os.path.join(data, "jpeg.glb"), "-o", os.path.join(d, "j.png"), "--size", "64")
    expect("shot jpeg", p.returncode == 0 and "not decoded" not in p.stdout and '"64x64"' in p.stdout, p.stdout)
    for bad in ("cmyk.jpg", "cut.png", "huge.png"):
        p = run("diff", pic(bad), pic(bad))
        expect("refuse " + bad, p.returncode == 1 and "error" in p.stdout, str(p.returncode) + p.stdout)

print("\n".join(fails) if fails else "all tests passed")
sys.exit(1 if fails else 0)
