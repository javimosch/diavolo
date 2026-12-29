#!/usr/bin/env python3
"""test.py <diavolo binary>: known faults are found, every model renders, bad input is refused."""
import http.server, json, os, struct, subprocess, sys, tempfile, threading, time, zlib

exe = os.path.abspath(sys.argv[1])
here = os.path.dirname(os.path.abspath(__file__))
EXPECT_ARGS = ["--height", "4", "--footprint", "6x5", "--parts", "walls,roof", "--tris", "24"]
fails = []
checks = [0]
# ordinary runs send nothing; the telemetry section below sets its own environment
os.environ["DIAVOLO_TELEMETRY"] = "0"


def run(*args):
    return subprocess.run([exe, *args], capture_output=True, text=True, timeout=20)


def expect(label, ok, detail=""):
    checks[0] += 1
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
        if c["file"].startswith(("floating", "sunk")):
            q = json.loads(run("check", path, "--no-ground", *c["args"]).stdout)
            expect("no-ground " + c["file"], not [i for i in q["issues"] if i["code"] in ("floating", "below_ground")], str(q))
        if c["file"].startswith("good"):
            q = json.loads(run("check", path, "--no-texture", *c["args"]).stdout)
            expect("no-texture " + c["file"], not [i for i in q["issues"] if i["code"] == "no_texture"], str(q))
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
    for args in (["check", junk], ["shot", junk], ["check", os.path.join(d, "absent.glb")], ["check", junk, "--nope", "1"]):
        p = run(*args)
        expect("refuse " + " ".join(args), p.returncode == 1 and "error" in p.stdout, p.stdout)
    expect("version", '"version":"' in run("version").stdout and json.loads(run("version").stdout)["ok"])
    p = run("nonsense")
    expect("unknown command is a typed usage error", p.returncode == 80 and json.loads(p.stdout)["error"]["type"] == "invalid_arguments", p.stdout)
    # mesh health: open edges are a note, an issue only when the caller wants closed parts
    ob = os.path.join(d, "open_box.glb")
    po = run("check", ob)
    r = json.loads(po.stdout)
    expect("open edges are a note", any("open edges" in n for n in r.get("notes", [])), po.stdout[:600] + po.stderr[:300])
    pq = run("check", ob, "--closed")
    q = json.loads(pq.stdout)
    expect("--closed makes them an issue", [i["code"] for i in q.get("issues", [])].count("not_watertight") == 2, pq.stdout[:600] + pq.stderr[:300])
    pg = run("check", os.path.join(d, "mirrored.glb"), "--closed")
    expect("a closed part is not accused", "not_watertight" not in [i["code"] for i in json.loads(pg.stdout).get("issues", [])] and "issues" in json.loads(pg.stdout), pg.stdout[:600] + pg.stderr[:300])
    # fix: origin and scale, by wrapping the roots in one node
    fx = os.path.join(d, "fixed.glb")
    p = run("fix", os.path.join(d, "sunk.glb"), "-o", fx)
    r = json.loads(p.stdout)
    expect("fix base origin", p.returncode == 0 and abs(r["after"]["min_y"]) < 0.002 and abs(r["after"]["center_xz"][0]) < 0.002 and abs(r["after"]["center_xz"][1]) < 0.002, p.stdout)
    expect("fixed file is clean", run("check", fx, "--parts", "walls,roof").returncode == 0, run("check", fx).stdout[:400])
    p = run("fix", os.path.join(d, "too_big.glb"), "-o", fx, "--height", "4")
    r = json.loads(p.stdout)
    expect("fix to a height", p.returncode == 0 and abs(r["after"]["size"][1] - 4.0) < 0.01, p.stdout)
    p = run("check", fx, *EXPECT_ARGS)
    expect("scaled house passes its expectations", p.returncode == 0, p.stdout[:500])
    q = json.loads(run("inspect", fx).stdout)
    expect("fix keeps textures and meshes", q["counts"]["images"] == 1 and q["counts"]["meshes"] == 2 and q["counts"]["nodes"] == 3, str(q["counts"]))
    p = run("fix", os.path.join(d, "good.glb"), "-o", fx, "--origin", "center")
    r = json.loads(p.stdout)
    expect("fix centre origin", p.returncode == 0 and abs(r["after"]["center_xz"][0]) < 0.002 and abs(r["after"]["size"][1] - 4.0) < 0.01, p.stdout)
    for args in (["fix", os.path.join(d, "good.glb")], ["fix", os.path.join(d, "good.glb"), "-o", fx, "--height", "2", "--scale", "2"],
                 ["fix", os.path.join(d, "good.glb"), "-o", fx + ".gltf"], ["fix", os.path.join(d, "good.glb"), "-o", fx, "--origin", "left"]):
        p = run(*args)
        expect("fix refuses " + " ".join(args[2:]), p.returncode == 1 and "error" in p.stdout, p.stdout)
    # silhouette: five outlines, and how much two models' outlines overlap
    gl = os.path.join(d, "good.glb")
    p = run("silhouette", gl)
    r = json.loads(p.stdout)
    front = r["views"][0]
    expect("silhouette views", p.returncode == 0 and [v["view"] for v in r["views"]] == ["front", "side", "top", "iso_a", "iso_b"], p.stdout[:400])
    expect("silhouette front size", abs(front["width"] - 6.0) < 0.2 and abs(front["height"] - 4.0) < 0.2 and front["fill"] > 0.95 and front["symmetry"] > 0.95, p.stdout[:400])
    p = run("silhouette", gl, "--against", gl)
    expect("silhouette against itself", p.returncode == 0 and all(v["iou"] > 0.999 for v in json.loads(p.stdout)["views"]), p.stdout[:400])
    for other in ("too_big", "floating"):
        p = run("silhouette", gl, "--against", os.path.join(d, other + ".glb"))
        expect("silhouette differs from " + other, p.returncode == 2 and "silhouette_changed" in [i["code"] for i in json.loads(p.stdout)["issues"]], p.stdout[:400])
    sp = os.path.join(d, "sil.png")
    run("silhouette", gl, "--against", os.path.join(d, "floating.glb"), "-o", sp)
    expect("silhouette picture", open(sp, "rb").read(8) == b"\x89PNG\r\n\x1a\n", "no png")
    p = run("silhouette", os.path.join(d, "absent.glb"))
    expect("silhouette refuses a missing file", p.returncode == 1 and "error" in p.stdout, p.stdout)
    # mcp: the same commands as tools over stdio
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "diavolo_inspect", "arguments": {"path": os.path.join(d, "good.glb")}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "diavolo_check", "arguments": {"path": os.path.join(d, "sunk.glb"), "no_ground": True, "tris": 24}}},
            {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "diavolo_check", "arguments": {"path": os.path.join(d, "sunk.glb")}}},
            {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "diavolo_nope", "arguments": {}}},
            {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "diavolo_check", "arguments": {"path": "x'; touch /tmp/diavolo_pwned #"}}},
            {"jsonrpc": "2.0", "id": 8, "method": "ping"}, {"jsonrpc": "2.0", "id": 9, "method": "nonsense"}]
    pm = subprocess.run([exe, "mcp"], input="\n".join(json.dumps(m) for m in msgs) + "\n", capture_output=True, text=True, timeout=30)
    rs = {json.loads(l)["id"]: json.loads(l) for l in pm.stdout.splitlines() if l.strip()}
    expect("mcp answers every request and no notification", sorted(rs) == [1, 2, 3, 4, 5, 6, 7, 8, 9], str(sorted(rs)) + pm.stderr[:200])
    expect("mcp initialize", rs[1]["result"]["serverInfo"]["name"] == "diavolo" and "tools" in rs[1]["result"]["capabilities"], str(rs[1])[:300])
    expect("mcp tools", sorted(t["name"] for t in rs[2]["result"]["tools"]) == ["diavolo_check", "diavolo_diff", "diavolo_fix", "diavolo_inspect", "diavolo_shot", "diavolo_silhouette"], str(rs[2])[:300])
    expect("mcp inspect", json.loads(rs[3]["result"]["content"][0]["text"])["counts"]["meshes"] == 2 and not rs[3]["result"]["isError"], str(rs[3])[:300])
    expect("mcp check with a switch and a number", "below_ground" not in rs[4]["result"]["content"][0]["text"] and not rs[4]["result"]["isError"], str(rs[4])[:300])
    expect("mcp check finds the fault", "below_ground" in rs[5]["result"]["content"][0]["text"] and not rs[5]["result"]["isError"], str(rs[5])[:300])
    expect("mcp unknown tool", rs[6]["result"]["isError"] is True, str(rs[6])[:300])
    expect("mcp quotes what it is given", rs[7]["result"]["isError"] is True and not os.path.exists("/tmp/diavolo_pwned"), str(rs[7])[:300])
    expect("mcp unknown method", rs[9]["error"]["code"] == -32601, str(rs[9])[:300])
    # texture islands: mirrored faces and islands too close to each other are notes
    def notes_of(name):
        return json.loads(run("check", os.path.join(d, name + ".glb")).stdout)["notes"]
    expect("a mirrored face is noted", any("mirrored in the texture" in n for n in notes_of("uv_mirror")), str(notes_of("uv_mirror")))
    expect("no mirror note on a plain model", not any("mirrored in the texture" in n for n in notes_of("good")), str(notes_of("good")))
    expect("tight islands are noted", any("closer than 4 texels" in n for n in notes_of("uv_tight")), str(notes_of("uv_tight")))
    expect("spaced islands are not", not any("closer than 4 texels" in n for n in notes_of("uv_spaced")), str(notes_of("uv_spaced")))
    # across parts and files: gap, density, lods
    def j(*args):
        pr = run(*args)
        return pr.returncode, json.loads(pr.stdout)
    rc, r = j("gap", os.path.join(d, "good.glb"), "walls", "roof", "--max-gap", "0.1", "--max-overlap", "0.1")
    expect("parts that touch", rc == 0 and r["gap"] == 0 and r["overlap"] == 0, str(r))
    rc, r = j("gap", os.path.join(d, "detached.glb"), "walls", "roof", "--max-gap", "0.1")
    expect("parts that are apart", rc == 2 and abs(r["gap"] - 0.8) < 0.01 and r["issues"][0]["code"] == "gap_too_large", str(r))
    rc, r = j("gap", os.path.join(d, "overlap.glb"), "walls", "roof", "--max-overlap", "0.1")
    expect("parts that overlap", rc == 2 and abs(r["overlap"] - 0.3) < 0.01 and r["axis"] == "y" and r["issues"][0]["code"] == "overlap_too_deep", str(r))
    rc, r = j("gap", os.path.join(d, "good.glb"), "walls", "nothing")
    expect("gap refuses an unknown part", rc == 1 and "error" in r, str(r))
    rc, r = j("density", os.path.join(d, "good.glb"))
    expect("density of a plain model", rc == 0 and len(r["parts"]) == 2, str(r))
    rc, r = j("density", os.path.join(d, "roof_dense.glb"))
    expect("a part far off the model's density", rc == 2 and [i["code"] for i in r["issues"]] == ["density_mismatch"] and "roof" in r["issues"][0]["detail"], str(r))
    rc, r = j("lods", os.path.join(d, "good.glb"), os.path.join(d, "open_box.glb"))
    expect("a smaller level is fine", rc == 0 and [v["tris"] for v in r["levels"]] == [24, 20], str(r))
    rc, r = j("lods", os.path.join(d, "open_box.glb"), os.path.join(d, "good.glb"))
    expect("a bigger level is not", rc == 2 and r["issues"][0]["code"] == "lod_not_smaller", str(r))
    rc, r = j("lods", os.path.join(d, "good.glb"), os.path.join(d, "too_big.glb"))
    expect("a level of another size", rc == 2 and "lod_size_changed" in [i["code"] for i in r["issues"]], str(r))
    # writing files: weld and convert
    sys.path.insert(0, here)
    import make_models
    sp, wl = os.path.join(d, "split.glb"), os.path.join(d, "welded.glb")
    p = run("weld", sp, "-o", wl)
    r = json.loads(p.stdout)
    expect("weld merges identical vertices", p.returncode == 0 and r["vertices_before"] == 72 and r["vertices_after"] == 40 and r["primitives_changed"] == 2, p.stdout[:400])
    expect("weld makes the file smaller", r["bytes_after"] < r["bytes_before"], p.stdout[:400])
    q = run("check", wl, "--against", sp)
    expect("a welded model is the same model", q.returncode == 0, q.stdout[:500])
    expect("a welded model still renders", run("shot", wl, "-o", os.path.join(d, "w.png"), "--size", "128").returncode == 0, "shot")
    qi = json.loads(run("inspect", wl).stdout)
    expect("weld keeps materials and images", qi["counts"]["materials"] == 1 and qi["counts"]["images"] == 1 and qi["tris"] == 24, str(qi["counts"]))
    p2 = run("weld", wl, "-o", os.path.join(d, "welded2.glb"))
    expect("welding again changes nothing", json.loads(p2.stdout)["primitives_changed"] == 0, p2.stdout[:300])
    expect("weld keeps a skinned model readable", run("check", os.path.join(d, "rig_ok.glb")).returncode == 0 and run("weld", os.path.join(d, "rig_ok.glb"), "-o", os.path.join(d, "rig_w.glb")).returncode == 0 and run("check", os.path.join(d, "rig_w.glb")).returncode == 0, "rig")
    for bad in ("tests/data/angelo_draco.glb", "tests/data/angelo_meshopt.glb"):
        pb = run("weld", os.path.join(os.path.dirname(here), bad), "-o", os.path.join(d, "no.glb"))
        expect("weld refuses compressed " + bad, pb.returncode == 1 and "error" in pb.stdout, pb.stdout[:200])
    # convert: a .gltf with a separate .bin and a separate picture becomes one .glb, and back
    g = json.load(open(os.path.join(d, "separate.gltf")))
    g["images"] = [{"uri": "tex.png"}]
    g["bufferViews"] = [v for v in g["bufferViews"]]
    open(os.path.join(d, "tex.png"), "wb").write(make_models.png(4, 4))
    json.dump(g, open(os.path.join(d, "outside.gltf"), "w"))
    gl = os.path.join(d, "outside.glb")
    p = run("convert", os.path.join(d, "outside.gltf"), "-o", gl)
    r = json.loads(p.stdout)
    expect("convert to glb", p.returncode == 0 and r["images_embedded"] == 1 and r["buffers_joined"] == 1, p.stdout[:300])
    qi = json.loads(run("inspect", gl).stdout)
    expect("the picture is inside the glb", qi["images"][0]["size"] == "4x4" and qi["images"][0]["mime"] == "\"image/png\"" or qi["images"][0]["mime"] == "image/png", str(qi["images"]))
    expect("converted model is the same model", run("check", gl, "--against", os.path.join(d, "good.glb")).returncode == 0, run("check", gl, "--against", os.path.join(d, "good.glb")).stdout[:300])
    back = os.path.join(d, "back.gltf")
    p = run("convert", gl, "-o", back)
    expect("convert to gltf", p.returncode == 0 and os.path.exists(os.path.join(d, "back.bin")), p.stdout[:300])
    expect("and back is readable", run("check", back, "--against", os.path.join(d, "good.glb")).returncode == 0, run("check", back, "--against", os.path.join(d, "good.glb")).stdout[:300])
    pw = run("weld", os.path.join(d, "outside.gltf"), "-o", os.path.join(d, "outside_w.glb"))
    expect("weld embeds picture files", pw.returncode == 0 and json.loads(pw.stdout)["images_embedded"] == 1 and json.loads(run("inspect", os.path.join(d, "outside_w.glb")).stdout)["images"][0]["size"] == "4x4", pw.stdout[:300])
    expect("convert refuses the same kind", run("convert", gl, "-o", os.path.join(d, "x.glb")).returncode == 1, "same")
    # emissive: a surface that gives off light is drawn brighter than the same one that does not
    for verb in ("shot", "render"):
        pass
    a, b = os.path.join(d, "dark.png"), os.path.join(d, "glow.png")
    run("shot", os.path.join(d, "dark.glb"), "-o", a, "--size", "128", "--views", "34", "--no-labels")
    run("shot", os.path.join(d, "glow.glb"), "-o", b, "--size", "128", "--views", "34", "--no-labels")
    pd = run("diff", a, b)
    expect("emissive light shows in shot", pd.returncode == 2 and json.loads(pd.stdout)["changed_pct"] > 5, pd.stdout)
    # a turned object covers the cells it covers, not its box
    def overlaps(objs):
        pj = os.path.join(d, "yaw.json")
        json.dump({"size": [40, 40], "objects": objs}, open(pj, "w"))
        pr = run("scene", pj)
        return [i["code"] for i in json.loads(pr.stdout)["issues"]] if "issues" in json.loads(pr.stdout) else json.loads(pr.stdout)
    bar = {"id": "bar", "at": [10, 10], "size": [10, 2]}
    other = {"id": "c", "at": [10, 10], "size": [3, 3]}
    expect("a flat bar overlaps the cube", "object_overlap" in overlaps([bar, other]), str(overlaps([bar, other])))
    expect("the same bar turned 90 degrees does not", "object_overlap" not in overlaps([dict(bar, yaw=90), other]), str(overlaps([dict(bar, yaw=90), other])))
    expect("turned objects still collide with what they cross", "object_overlap" in overlaps([dict(bar, yaw=90), {"id": "d", "at": [13, 8], "size": [4, 4]}]), "cross")
    # assemble: a layout becomes one glb, each model once, each placement a node on the shared mesh
    def glb_json(path):
        b = open(path, "rb").read()
        n = struct.unpack("<I", b[12:16])[0]
        return json.loads(b[20:20 + n])
    asm_dir = os.path.join(d, "asm")
    os.makedirs(asm_dir)
    subprocess.run([sys.executable, os.path.join(here, "make_models.py"), asm_dir], check=True)
    mesh_nodes = {}
    for m in ("good.glb", "split.glb", "separate.gltf"):
        g = glb_json(os.path.join(asm_dir, m)) if m.endswith(".glb") else json.load(open(os.path.join(asm_dir, m)))
        mesh_nodes[m] = (len(g["meshes"]), sum(1 for n in g["nodes"] if "mesh" in n))
    lay = os.path.join(d, "asm.json")
    objs = [{"id": "a", "at": [2, 2], "size": [6, 5], "model": "good.glb"},
            {"id": "b", "at": [12, 2], "size": [6, 5], "model": "good.glb", "yaw": 90},
            {"id": "c", "at": [22, 2], "size": [6, 5], "model": "split.glb", "yaw": 30, "h": 1},
            {"id": "e", "at": [2, 12], "size": [6, 5], "model": "separate.gltf"},
            {"id": "blk", "at": [30, 30], "size": [2, 2]}]
    json.dump({"size": [40, 40], "objects": objs, "vehicles": [{"id": "v", "at": [10, 30], "yaw": 45, "model": "good.glb"}]}, open(lay, "w"))
    outg = os.path.join(d, "asm.glb")
    p = run("assemble", lay, "--models", asm_dir, "-o", outg)
    r = json.loads(p.stdout)
    want_meshes = sum(mesh_nodes[m][0] for m in mesh_nodes)
    want_nodes = 3 * mesh_nodes["good.glb"][1] + mesh_nodes["split.glb"][1] + mesh_nodes["separate.gltf"][1]
    g = glb_json(outg)
    expect("assemble runs", p.returncode == 0 and r["ok"] and r["placements"] == 5 and r["skipped_no_model"] == 1, p.stdout)
    expect("assemble: one mesh set per distinct model", len(g["meshes"]) == want_meshes and r["models"] == 3, "%d vs %d" % (len(g["meshes"]), want_meshes))
    expect("assemble: one node per placement and mesh node", len(g["nodes"]) == want_nodes, "%d vs %d" % (len(g["nodes"]), want_nodes))
    expect("assemble: the same picture is stored once", len(g["images"]) == 1 and r["images_deduped"] >= 1, str(len(g.get("images", []))))
    pc = run("check", outg, "--apart")
    expect("assemble: output passes check", pc.returncode == 0 and json.loads(pc.stdout)["issues"] == [], pc.stdout[:400])
    ins = {n["name"]: n for n in g["nodes"]}
    expect("assemble: translation x east, z south, at the centre", ins["a"]["translation"] == [5.0, 0.0, 4.5] and ins["c"]["translation"][1] == 1.0, str(ins["a"]))
    expect("assemble: yaw 90 is a turn about up", abs(ins["b"]["rotation"][1] - 0.707107) < 1e-5 and abs(ins["b"]["rotation"][3] - 0.707107) < 1e-5, str(ins["b"]))
    ps = run("shot", outg, "-o", os.path.join(d, "asm_s.png"), "--size", "96")
    expect("assemble: shot of the output", ps.returncode == 0 and open(os.path.join(d, "asm_s.png"), "rb").read(4) == b"\x89PNG", ps.stdout[:200])
    lay2 = os.path.join(d, "asm_r.json")
    json.dump({"size": [40, 40], "camera": {"at": [20, 45, 25], "look": [20, 20, 0], "fov": 40}, "objects": [{"id": "all", "at": [0, 0], "size": [1, 1], "model": "asm.glb"}]}, open(lay2, "w"))
    pr = run("render", lay2, "-o", os.path.join(d, "asm_r.png"), "--size", "160x90", "--models", d)
    rj = json.loads(pr.stdout)
    expect("assemble: render of a layout that places the output", pr.returncode == 0 and rj["tris_in_view"] > 0 and not rj["missing"], pr.stdout[:300])
    # errors are typed
    miss = os.path.join(d, "asm_miss.json")
    json.dump({"size": [10, 10], "objects": [{"id": "x", "at": [1, 1], "size": [2, 2], "model": "absent.glb"}]}, open(miss, "w"))
    p = run("assemble", miss, "--models", asm_dir, "-o", os.path.join(d, "never.glb"))
    e = json.loads(p.stdout)["error"]
    expect("assemble: missing model is a typed error, exit 1", p.returncode == 1 and e["type"] == "model_unreadable" and not os.path.exists(os.path.join(d, "never.glb")), p.stdout)
    p = run("assemble", lay, "--models", asm_dir)
    expect("assemble: no -o is a usage error, exit 80", p.returncode == 80 and json.loads(p.stdout)["error"]["type"] == "invalid_arguments", p.stdout)
    p = run("assemble", os.path.join(d, "nofile.json"), "-o", os.path.join(d, "never.glb"))
    expect("assemble: unreadable layout exit 1", p.returncode == 1 and json.loads(p.stdout)["error"]["type"] == "input_unreadable", p.stdout)
    json.dump({"size": [10, 10], "objects": [{"id": "x", "at": [1, 1], "size": [2, 2]}]}, open(miss, "w"))
    p = run("assemble", miss, "--models", asm_dir, "-o", os.path.join(d, "never.glb"))
    expect("assemble: nothing to place exit 2", p.returncode == 2 and json.loads(p.stdout)["error"]["type"] == "no_placements", p.stdout)
    # stress: a few hundred placements of two models stay fast and valid
    big = os.path.join(d, "asm_big.json")
    many = [{"id": "p%d" % k, "at": [(k % 30) * 8, (k // 30) * 8], "size": [6, 5], "model": ("good.glb", "split.glb")[k % 2], "yaw": (k * 37) % 360} for k in range(300)]
    json.dump({"size": [300, 100], "objects": many}, open(big, "w"))
    t0 = time.time()
    p = run("assemble", big, "--models", asm_dir, "-o", os.path.join(d, "big.glb"))
    t_asm = time.time() - t0
    rb = json.loads(p.stdout)
    gb = glb_json(os.path.join(d, "big.glb"))
    expect("assemble stress: 300 placements, meshes shared", p.returncode == 0 and rb["placements"] == 300 and len(gb["meshes"]) == mesh_nodes["good.glb"][0] + mesh_nodes["split.glb"][0] and len(gb["nodes"]) == 150 * mesh_nodes["good.glb"][1] + 150 * mesh_nodes["split.glb"][1], p.stdout[:300])
    t0 = time.time()
    pc = run("check", os.path.join(d, "big.glb"), "--apart")
    pi = run("inspect", os.path.join(d, "big.glb"))
    t_chk = time.time() - t0
    expect("assemble stress: check and inspect", pc.returncode == 0 and pi.returncode == 0 and json.loads(pi.stdout)["counts"]["nodes"] == len(gb["nodes"]), pc.stdout[:300])
    expect("assemble stress is fast", t_asm < 5 and t_chk < 10, "%.2fs %.2fs" % (t_asm, t_chk))
    print("assemble 300 placements: %.2fs, check+inspect %.2fs, %d bytes" % (t_asm, t_chk, os.path.getsize(os.path.join(d, "big.glb"))))
    # shrink: pictures cut to a size
    bt, sm = os.path.join(d, "big_tex.glb"), os.path.join(d, "small_tex.glb")
    p = run("shrink", bt, "-o", sm, "--max-texture", "16")
    r = json.loads(p.stdout)
    expect("shrink cuts the picture", p.returncode == 0 and r["shrunk"] == 1, p.stdout[:300])
    q = json.loads(run("inspect", sm).stdout)
    expect("the picture is 16 wide, 12 high", q["images"][0]["size"] == "16x12" and q["counts"]["meshes"] == 2, str(q["images"]))
    expect("a shrunk model still checks and draws", run("check", sm, "--parts", "walls,roof").returncode == 0 and run("shot", sm, "-o", os.path.join(d, "sm.png"), "--size", "96", "--views", "34").returncode == 0, "check")
    p = run("shrink", sm, "-o", os.path.join(d, "again.glb"), "--max-texture", "16")
    expect("nothing to cut the second time", json.loads(p.stdout)["shrunk"] == 0, p.stdout[:300])
    expect("shrink refuses a bad limit", run("shrink", bt, "-o", sm, "--max-texture", "2").returncode == 1, "limit")
    # budgets
    good = os.path.join(d, "good.glb")
    for prof in ("web", "mobile", "desktop", "unreal"):
        p = run("check", good, "--profile", prof)
        expect("profile " + prof + " accepts a small model", p.returncode == 0, p.stdout[:400])
    for flag, val, code in (("--max-tris", "10", "budget_tris"), ("--max-texture", "2", "budget_texture"), ("--max-draw-calls", "1", "budget_draw_calls")):
        p = run("check", good, flag, val)
        expect(flag + " " + code, code in [i["code"] for i in json.loads(p.stdout)["issues"]] and p.returncode == 2, p.stdout[:400])
    p = run("check", os.path.join(d, "npot.glb"), "--pow2")
    expect("pow2 finds a 5x3 texture", "texture_not_pow2" in [i["code"] for i in json.loads(p.stdout)["issues"]], p.stdout[:400])
    p = run("check", os.path.join(d, "npot.glb"), "--profile", "unreal")
    expect("unreal wants power-of-two textures", "texture_not_pow2" in [i["code"] for i in json.loads(p.stdout)["issues"]], p.stdout[:400])
    p = run("check", os.path.join(d, "npot.glb"), "--profile", "web")
    expect("web does not", "texture_not_pow2" not in [i["code"] for i in json.loads(p.stdout)["issues"]], p.stdout[:400])
    p = run("check", good, "--profile", "nope")
    expect("unknown profile", p.returncode == 1 and "unknown profile" in p.stdout, p.stdout[:300])
    scene = os.path.join(d, "s.json")
    json.dump({"size": [20, 20], "objects": [{"id": "a", "at": [1, 1], "size": [3, 3]}, {"id": "b", "at": [2, 2], "size": [3, 3]}]}, open(scene, "w"))
    p = run("scene", scene)
    expect("scene overlap", p.returncode == 2 and "object_overlap" in p.stdout, p.stdout)

    # a terroir world folder with a scene manifest: models present and in budget, props on the map
    import shutil
    wd = os.path.join(d, "world")
    os.makedirs(os.path.join(wd, "props"), exist_ok=True)
    shutil.copy(good, os.path.join(wd, "props", "good.glb"))
    json.dump({"size_m": 1000}, open(os.path.join(wd, "world.json"), "w"))
    json.dump({"format": "terroir-scene-0", "props": {"file": "props.json", "models": "props"}, "lod": {"near_m": 500, "mid_m": 5000, "far_m": 30000}}, open(os.path.join(wd, "scene.json"), "w"))
    json.dump({"models": "props", "places": [{"name": "good", "x": 100, "y": 100, "yaw": 0}]}, open(os.path.join(wd, "props.json"), "w"))
    p = run("world", wd)
    r = json.loads(p.stdout)
    expect("world clean", p.returncode == 0 and r["problems"] == 0 and r["models"] == 1 and r["props"] == 1, p.stdout)
    json.dump({"models": "props", "places": [{"name": "good", "x": 100, "y": 100, "yaw": 0}, {"name": "absent", "x": 200, "y": 200, "yaw": 0}, {"name": "good", "x": 5000, "y": 10, "yaw": 0}]}, open(os.path.join(wd, "props.json"), "w"))
    p = run("world", wd)
    codes = sorted(i["code"] for i in json.loads(p.stdout)["issues"])
    expect("world finds a missing model and a prop off the map", p.returncode == 2 and codes == ["model_missing", "prop_off_map"], p.stdout)
    json.dump({"format": "terroir-scene-9", "lod": {"near_m": 900, "mid_m": 100, "far_m": 30000}, "props": {"models": "props"}}, open(os.path.join(wd, "scene.json"), "w"))
    json.dump({"models": "props", "places": [{"name": "good", "x": 1, "y": 1, "yaw": 0}]}, open(os.path.join(wd, "props.json"), "w"))
    p = run("world", wd)
    codes = sorted(i["code"] for i in json.loads(p.stdout)["issues"])
    expect("world checks the manifest format and the lod order", codes == ["lod_order", "scene_format"], p.stdout)
    p = run("world", wd, "--profile", "mobile")
    expect("world takes a profile, and a model over its budget is reported", json.loads(p.stdout)["profile"] == "mobile", p.stdout)
    shutil.copy(os.path.join(d, "floating.glb"), os.path.join(wd, "props", "good.glb"))
    p = run("world", wd)
    codes = sorted(i["code"] for i in json.loads(p.stdout)["issues"])
    expect("world reports a model's own faults by code", "model_floating" in codes and p.returncode == 2, p.stdout)
    expect("world: a bad profile and a missing folder", run("world", wd, "--profile", "nope").returncode == 80 and run("world", os.path.join(d, "nothing")).returncode == 1)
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
    # a parked vehicle given only "at" (the scene format) renders: render used to demand "from"
    parked = os.path.join(d, "parked.json")
    json.dump({"size": [40, 40], "camera": {"at": [20, 45, 25], "look": [20, 20, 0], "fov": 40},
               "vehicles": [{"id": "p", "at": [18, 20], "yaw": 0, "model": "good.glb"}]}, open(parked, "w"))
    p = run("render", parked, "-o", os.path.join(d, "parked.png"), "--size", "160x90", "--models", d)
    expect("render parked vehicle (at only)", p.returncode == 0 and json.loads(p.stdout).get("tris_in_view", 0) > 0, p.stdout[:300])
    # retro look: small, fogged, textures capped, and a turn around the scene
    rl = os.path.join(d, "retro.png")
    p = run("render", os.path.join(d, "r.json"), "--retro", "-o", rl, "--models", d)
    r = json.loads(p.stdout)
    expect("retro render", p.returncode == 0 and r["width"] == 640 and r["height"] == 360 and os.path.getsize(rl) > 500, p.stdout[:300])
    p = run("render", os.path.join(d, "r.json"), "--retro", "--orbit", "3", "-o", os.path.join(d, "turn.png"), "--size", "96x54", "--models", d)
    frames = [os.path.join(d, "turn_%04d.png" % k) for k in (1, 2, 3)]
    expect("orbit writes one picture per step", p.returncode == 0 and all(os.path.exists(f) for f in frames) and not os.path.exists(os.path.join(d, "turn_0004.png")), p.stdout[:300])
    pd = run("diff", frames[0], frames[1])
    expect("orbit frames differ", pd.returncode == 2, pd.stdout)
    # --video: the frames become one video when ffmpeg is there, a typed error when it is not
    vid = os.path.join(d, "spin.mp4")
    gif = os.path.join(d, "spin.gif")
    have_ffmpeg = subprocess.run("command -v ffmpeg", shell=True, capture_output=True).returncode == 0
    if have_ffmpeg:
        t0 = time.time()
        p = run("render", os.path.join(d, "r.json"), "--retro", "--orbit", "4", "--video", vid, "-o", os.path.join(d, "v.png"), "--size", "96x54", "--models", d)
        rv = json.loads(p.stdout)
        expect("orbit to mp4", p.returncode == 0 and os.path.getsize(vid) > 500 and rv["video"]["frames"] == 4 and not os.path.exists(os.path.join(d, "v_0001.png")), p.stdout[:300] + p.stderr[:200])
        p = run("render", os.path.join(d, "r.json"), "--retro", "--orbit", "4", "--gif", gif, "--keep-frames", "-o", os.path.join(d, "g.png"), "--size", "96x54", "--models", d)
        expect("orbit to gif, frames kept", p.returncode == 0 and open(gif, "rb").read(3) == b"GIF" and os.path.exists(os.path.join(d, "g_0004.png")), p.stdout[:300] + p.stderr[:200])
        print("orbit 4 frames to mp4 and gif: %.2fs, mp4 %d bytes, gif %d bytes" % (time.time() - t0, os.path.getsize(vid), os.path.getsize(gif)))
    # without ffmpeg on the PATH the error is typed and nothing is drawn
    bare = os.path.join(d, "nobin")
    os.makedirs(bare)
    ln = subprocess.run([exe, "render", os.path.join(d, "r.json"), "--retro", "--orbit", "3", "--video", os.path.join(d, "no.mp4"), "-o", os.path.join(d, "n.png"), "--models", d],
                        capture_output=True, text=True, timeout=20, env=dict(os.environ, PATH=bare))
    en = json.loads(ln.stdout)["error"] if ln.stdout.startswith("{\"ok\":false") else {}
    expect("video without ffmpeg is a typed error", ln.returncode == 80 and en.get("type") == "missing_dependency" and en.get("suggestions") and not os.path.exists(os.path.join(d, "n_0001.png")), ln.stdout[:300])
    expect("video needs an orbit", run("render", os.path.join(d, "r.json"), "--retro", "--video", vid, "--models", d).returncode == 80, "video orbit")
    expect("--orbit needs --retro", run("render", os.path.join(d, "r.json"), "--orbit", "3", "--models", d).returncode == 1, "orbit")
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
        codes = [i["code"] for i in json.loads(p.stdout)["issues"]]
        # the lossy WebP texture is measurably different from the PNG, and says so
        expect("against " + name, codes == (["texture_changed"] if name == "angelo_apart" else []) and p.returncode == (2 if codes else 0), p.stdout)
        out = os.path.join(d, name + ".png")
        p = run("shot", path, "-o", out, "--size", "256", "--no-labels")
        expect("shot " + name, p.returncode == 0 and "not decoded" not in p.stdout, p.stdout)
        changed = json.loads(run("diff", ref, out).stdout)["changed_pct"]
        # the WebP export is lossy: its texture really is softer than the PNG (8% of pixels move)
        expect("same picture " + name, changed < (12 if name == "angelo_apart" else 1), str(changed))
    # the same model with only its texture changed: halved, JPEG at quality 15, inverted
    for name, codes in (("half", ["texture_resized"]), ("jpeg", ["texture_changed"]), ("invert", ["texture_changed"])):
        p = run("check", os.path.join(data, "tex_" + name + ".glb"), "--against", original)
        got = sorted(set(i["code"] for i in json.loads(p.stdout)["issues"]))
        expect("texture " + name, got == codes and p.returncode == 2, p.stdout)
        if name == "invert":
            expect("texture shared by parts is one finding", len(json.loads(p.stdout)["issues"]) == 1, p.stdout)
    # real exports are not accused of bad coordinates
    for name in ("original", "angelo_meshopt", "angelo_draco", "angelo_apart", "gltfpack_cc"):
        got = [i["code"] for i in json.loads(run("check", os.path.join(data, name + ".glb")).stdout)["issues"]]
        expect("no uv issues " + name, not [c for c in got if c.startswith("uv_")], str(got))
    # a folder or several files: one summary, same findings as one file at a time, same with any number of workers
    glbs = sorted(f for f in os.listdir(data) if f.endswith(".glb"))
    one = {}
    for f in glbs:
        r = json.loads(run("check", os.path.join(data, f)).stdout)
        one[os.path.join(data, f)] = sorted(i["code"] for i in r.get("issues", [])) if "error" not in r else "error"
    b4 = run("check", data)
    b1 = run("check", data, "--jobs", "1")
    expect("batch same with 1 and 4 workers", b4.stdout == b1.stdout, b4.stdout[:300])
    br = json.loads(b4.stdout)
    expect("batch counts", br["files"] == len(glbs) and br["clean"] + br["problems"] + br["unreadable"] == len(glbs), b4.stdout[:300])
    shown = {r["file"]: (sorted(i["code"] for i in r["issues"]) if "error" not in r else "error") for r in br["results"]}
    expect("batch lists exactly the files with a problem", shown == {k: v for k, v in one.items() if v != []}, str(shown))
    expect("batch exit code", b4.returncode == (2 if br["problems"] else 1 if br["unreadable"] else 0), str(b4.returncode))
    two = json.loads(run("check", os.path.join(data, glbs[0]), os.path.join(data, glbs[1])).stdout)
    expect("batch of two files", two["files"] == 2, str(two))
    # inspect: the inventory of a file
    p = run("inspect", original)
    r = json.loads(p.stdout)
    expect("inspect exit", p.returncode == 0, p.stdout[:300])
    expect("inspect counts", r["counts"]["meshes"] > 0 and r["counts"]["materials"] > 0 and r["tris"] > 0 and len(r["size"]) == 3, p.stdout[:400])
    expect("inspect images", len(r["images"]) == r["counts"]["images"] and all("x" in i["size"] for i in r["images"]), p.stdout[:400])
    expect("inspect materials", all(m["alpha_mode"] in ("OPAQUE", "MASK", "BLEND") and isinstance(m["maps"], list) for m in r["materials"]), p.stdout[:400])
    for name in ("angelo_draco", "angelo_meshopt", "gltfpack_cc"):
        q = json.loads(run("inspect", os.path.join(data, name + ".glb")).stdout)
        expect("inspect " + name, "error" not in q and q["tris"] > 0 and q["counts"]["nodes"] > 0, str(q)[:300])
    bad = os.path.join(d, "notgltf.glb")
    open(bad, "wb").write(b"hello")
    p = run("inspect", bad)
    expect("inspect refuses a non-glTF file", p.returncode == 1 and "error" in json.loads(p.stdout), p.stdout)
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

# telemetry: only ever against a listener on 127.0.0.1, in a throwaway HOME, never the real collector
got = []


class Collector(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        got.append(self.rfile.read(int(self.headers["Content-Length"])).decode())
        self.send_response(200)
        self.end_headers()

    def log_message(self, *a):
        pass


srv = http.server.HTTPServer(("127.0.0.1", 0), Collector)
threading.Thread(target=srv.serve_forever, daemon=True).start()
url = "http://127.0.0.1:%d/t" % srv.server_address[1]
schema = json.load(open(os.path.join(here, "event.schema.json")))
allowed = set(schema["properties"])
try:
    import jsonschema
except ImportError:
    jsonschema = None
with tempfile.TemporaryDirectory() as d:
    subprocess.run([sys.executable, os.path.join(here, "make_models.py"), d], check=True)
    good, bad = os.path.join(d, "good.glb"), os.path.join(d, "absent.glb")
    scene = os.path.join(d, "s.json")
    json.dump({"size": [20, 20], "objects": [{"id": "a", "at": [1, 1], "size": [3, 3]}]}, open(scene, "w"))
    drop = ("DIAVOLO_TELEMETRY", "DO_NOT_TRACK", "CI", "CONTINUOUS_INTEGRATION", "GITHUB_ACTIONS", "GITLAB_CI", "BUILDKITE",
            "JENKINS_URL", "TF_BUILD", "CIRCLECI", "XDG_CONFIG_HOME")

    def tel(home, *args, **env):
        e = {k: v for k, v in os.environ.items() if k not in drop}
        e.update(HOME=os.path.join(d, home), DIAVOLO_TELEMETRY_URL=url)
        e.update(env)
        return subprocess.run([exe, *args], capture_output=True, text=True, timeout=20, env=e)

    def settle(n):
        for _ in range(60):
            if len(got) >= n:
                break
            time.sleep(0.1)
        time.sleep(0.3)

    # first run: JSON alone on stdout, the notice on stderr, an install event
    p = tel("h", "check", good)
    expect("tel stdout is still json", json.loads(p.stdout)["file"] == good and "telemetry" not in p.stdout, p.stdout)
    expect("tel notice on stderr, max 4 lines", p.stderr.count("[telemetry]") == len(p.stderr.splitlines()) and 1 <= len(p.stderr.splitlines()) <= 4, p.stderr)
    settle(1)
    expect("tel install event", len(got) == 1 and json.loads(got[0])["event"] == "install", str(got))
    # second run: no notice, a run event; findings are a result, not a failure
    p = tel("h", "check", good, "--height", "99")
    expect("tel notice once", p.returncode == 2 and p.stderr == "", p.stderr)
    settle(2)
    expect("tel run event", len(got) == 2 and json.loads(got[1])["event"] == "run" and json.loads(got[1])["exit_class"] == 0, str(got))
    # an unreadable input is an error event, class 80, and says nothing about the file
    p = tel("h", "check", bad)
    settle(3)
    last = json.loads(got[-1]) if got else {}
    expect("tel error event", p.returncode == 1 and len(got) == 3 and last["event"] == "error" and last["exit_class"] == 80 and "absent" not in got[-1], str(got))
    for verb, args in (("scene", [scene]), ("shot", [good, "-o", os.path.join(d, "o.png"), "--size", "64"]), ("diff", [os.path.join(d, "o.png"), os.path.join(d, "o.png")])):
        n = len(got)
        p = tel("h", verb, *args)
        settle(n + 1)
        expect("tel verb " + verb, len(got) == n + 1 and json.loads(got[-1])["verb"] == verb and p.stderr == "", str(got[n:]) + p.stderr)
    # every captured payload is exactly the allow-list, and no id is sent
    for line in got:
        o = json.loads(line)
        expect("tel allow-list", set(o) == allowed - {"install_id"} and o["tool"] == "diavolo" and "install_id" not in o, line)
        if jsonschema:
            try:
                jsonschema.validate(o, schema)
            except jsonschema.ValidationError as e:
                expect("tel schema", False, line + " " + e.message)
    for secret in (d, "good.glb", "absent", "s.json", "/home"):
        expect("tel leaks nothing " + secret, not any(secret in line for line in got), str(got))
    # the verbs that must not count, and every way off, send nothing
    n = len(got)
    tel("h", "version")
    tel("h", "guide")
    tel("h", "check", "--help")
    tel("h", "nonsense", good)
    tel("h", "telemetry")
    tel("h2", "version")
    tel("h3", "check", good, DO_NOT_TRACK="1")
    tel("h3", "check", good, DIAVOLO_TELEMETRY="0")
    tel("h3", "check", good, DIAVOLO_TELEMETRY="off")
    for ci in ("CI", "GITHUB_ACTIONS", "GITLAB_CI", "BUILDKITE"):
        tel("h3", "check", good, **{ci: "true"})
    p = tel("h3", "check", good, DO_NOT_TRACK="1")
    expect("tel off prints no notice", p.stderr == "", p.stderr)
    expect("tel off leaves no state", not os.path.exists(os.path.join(d, "h3")), "")
    settle(n + 1)
    expect("tel off and non-use verbs send nothing", len(got) == n, str(got[n:]))
    # `telemetry` shows the payload that would go out, the reasons, and --off persists
    r = json.loads(tel("h4", "telemetry").stdout)["data"]
    expect("tel command", r["enabled"] is True and r["install_id"] is None and r["endpoint"] == url and r["disable"] == "DIAVOLO_TELEMETRY=0"
           and set(r["next_payload"]) == allowed - {"install_id"} and r["next_payload"]["event"] == "install" and r["notice_shown"] is False and r["last_sent"] is None, str(r))
    expect("tel command, no event", len(got) == n, "")
    expect("tel reason DO_NOT_TRACK", "DO_NOT_TRACK" in json.loads(tel("h4", "telemetry", DO_NOT_TRACK="1").stdout)["data"]["reason"], "")
    expect("tel reason CI", json.loads(tel("h4", "telemetry", CI="1").stdout)["data"]["reason"] == "CI detected", "")
    expect("tel reason env", json.loads(tel("h4", "telemetry", DIAVOLO_TELEMETRY="0").stdout)["data"]["enabled"] is False, "")
    r = json.loads(tel("h", "telemetry").stdout)["data"]
    expect("tel command after use", r["notice_shown"] is True and r["last_sent"] is not None and r["next_payload"]["event"] == "run", str(r))
    r = json.loads(tel("h", "telemetry", "--off").stdout)["data"]
    expect("tel --off", r["enabled"] is False and "--off" in r["reason"] and r["changed"] == "off, saved", str(r))
    tel("h", "check", good)
    tel("h", "scene", scene)
    settle(n + 1)
    expect("tel --off persists, sends nothing", len(got) == n, str(got[n:]))
    expect("tel --on", json.loads(tel("h", "telemetry", "--on").stdout)["data"]["enabled"] is True, "")
    p = tel("h", "telemetry", "--bogus")
    expect("tel refuses unknown flag", p.returncode == 1 and not p.stdout.startswith('{"ok":true'), p.stdout)
    # a collector that is down changes nothing: same stdout, same exit code, no stderr, no delay
    t0 = time.time()
    a = tel("h5", "check", good, DIAVOLO_TELEMETRY_URL="http://127.0.0.1:1/t")
    b = tel("h5", "check", good, DIAVOLO_TELEMETRY_URL="http://127.0.0.1:1/t")
    expect("tel unreachable collector", a.returncode == 0 and b.returncode == 0 and a.stdout == b.stdout == run("check", good).stdout
           and b.stderr == "" and time.time() - t0 < 10, a.stderr + b.stderr)
    # the URL goes to a shell: anything but plain URL characters is not sent, and nothing runs
    mark = os.path.join(d, "pwned")
    n = len(got)
    tel("h6", "check", good, DIAVOLO_TELEMETRY_URL="http://127.0.0.1:1/t';touch %s;'" % mark)
    time.sleep(0.5)
    expect("tel url is not shell-injectable", not os.path.exists(mark) and len(got) == n, "")
srv.shutdown()

# skinned models: quantized positions mean something only through the skin, and a clip poses them
import struct, shutil
with tempfile.TemporaryDirectory() as d:
    def parts(g, blob):
        blob = bytearray(blob)

        def view(data):
            while len(blob) % 4:
                blob.append(0)
            g["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)})
            blob.extend(data)
            return len(g["bufferViews"]) - 1

        def acc(data, kind, count, typ, **more):
            g["accessors"].append(dict({"bufferView": view(data), "componentType": kind, "count": count, "type": typ}, **more))
            return len(g["accessors"]) - 1
        return blob, acc

    def write(name, g, blob):
        g["buffers"][0]["byteLength"] = len(blob)
        p = os.path.join(d, name)
        open(p, "wb").write(make_models.glb(g, bytearray(blob)))
        return p

    g, blob = make_models.skinned("ok")
    plain = write("plain.glb", dict(g), blob)
    base = json.loads(run("inspect", plain).stdout)
    # the same box with 16 bit positions in millimetres, the millimetre undone by the inverse bind matrices
    g, blob = make_models.skinned("ok")
    ai = g["meshes"][0]["primitives"][0]["attributes"]["POSITION"]
    a = g["accessors"][ai]
    v = g["bufferViews"][a["bufferView"]]
    start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    xyz = [struct.unpack_from("<3f", blob, start + i * v.get("byteStride", 12)) for i in range(a["count"])]
    blob, acc = parts(g, blob)
    g["meshes"][0]["primitives"][0]["attributes"]["POSITION"] = acc(b"".join(struct.pack("<3hh", *(round(c * 1000) for c in p), 0) for p in xyz), 5122, len(xyz), "VEC3")
    g["bufferViews"][-1]["byteStride"] = 8
    mm = struct.pack("<16f", .001, 0, 0, 0, 0, .001, 0, 0, 0, 0, .001, 0, 0, 0, 0, 1) * 2
    g["skins"][0]["inverseBindMatrices"] = acc(mm, 5126, 2, "MAT4")
    g["extensionsUsed"] = g["extensionsRequired"] = ["KHR_mesh_quantization"]
    q = write("quant.glb", g, blob)
    r = json.loads(run("inspect", q).stdout)
    expect("a quantized skinned mesh is read", r["tris"] == base["tris"] and r["size"] == base["size"] and "geometry_error" not in r, (r.get("tris"), r.get("size"), r.get("geometry_error")))
    p = run("check", q)
    expect("check measures it as the unquantized one", "quantized skinned" not in p.stdout and json.loads(p.stdout)["size"] == json.loads(run("check", plain).stdout)["size"], p.stdout[:400])
    if shutil.which("gltfpack"):
        out = os.path.join(d, "packed.glb")
        subprocess.run(["gltfpack", "-i", plain, "-o", out], check=True, capture_output=True)
        r = json.loads(run("inspect", out).stdout)
        expect("gltfpack's quantized skinned output is read", r["tris"] == base["tris"] and all(abs(a - b) < 0.02 for a, b in zip(r["size"], base["size"])), r)

    # a clip that carries the upper joint 4 m along x in 2 s: half the weight, so the box ends 2 m along
    g, blob = make_models.skinned("ok")
    blob, acc = parts(g, blob)
    joint = g["skins"][0]["joints"][1]
    times = acc(struct.pack("<2f", 0, 2), 5126, 2, "SCALAR", min=[0], max=[2])
    vals = acc(struct.pack("<6f", 0, 0, 0, 4, 0, 0), 5126, 2, "VEC3")
    g["animations"] = [{"name": "slide", "samplers": [{"input": times, "output": vals}], "channels": [{"sampler": 0, "target": {"node": joint, "path": "translation"}}]}]
    moving = write("moving.glb", g, blob)
    sheet = os.path.join(d, "s.png")
    p = run("shot", moving, "--clip", "slide", "--at", "0,2", "--views", "top", "--size", "128", "--no-labels", "-o", sheet)
    r = json.loads(p.stdout)
    expect("shot draws a clip at the times asked", p.returncode == 0 and r["clip"] == "slide" and r["times"] == [0, 2] and len(r["rows"]) == 2, p.stdout[:400])
    def bands():  # the two rows of the sheet, as raw scanlines (diavolo writes PNG filter 0)
        b = open(sheet, "rb").read()
        data, at = b"", 8
        while at < len(b):
            n = struct.unpack(">I", b[at:at+4])[0]
            if b[at+4:at+8] == b"IDAT":
                data += b[at+8:at+8+n]
            at += 12 + n
        line = struct.unpack(">I", b[16:20])[0] * 3 + 1
        raw = zlib.decompress(data)
        return raw[0:128 * line], raw[132 * line:260 * line]
    first, second = bands()
    expect("and the pose moves between them", len(second) == len(first) and first != second, "same picture")
    r = json.loads(run("shot", moving, "--clip", "0", "--frames", "4", "--views", "top", "--size", "64", "-o", sheet).stdout)
    expect("frames are spread over the clip, by index too", r["times"] == [0, 0.5, 1, 1.5], r)
    for args, needle in ((["--clip", "nope"], "no clip 'nope' (clips: slide)"), (["--at", "1"], "need --clip"), (["--clip", "slide", "--at", "1", "--frames", "2"], "not both")):
        p = run("shot", moving, *args, "-o", sheet)
        expect("shot refuses " + " ".join(args), p.returncode != 0 and needle in p.stdout + p.stderr, p.stdout + p.stderr)

print("%d checks" % checks[0])
print("\n".join(fails) if fails else "all tests passed")
sys.exit(1 if fails else 0)
