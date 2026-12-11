#!/usr/bin/env python3
"""test.py <diavolo binary>: known faults are found, every model renders, bad input is refused."""
import json, os, subprocess, sys, tempfile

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

print("\n".join(fails) if fails else "all tests passed")
sys.exit(1 if fails else 0)
