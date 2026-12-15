#!/usr/bin/env python3
"""fuzz.py <diavolo binary> [rounds] [seed model...]: damaged files must be refused or read, never crash."""
import json, os, random, struct, subprocess, sys, tempfile
os.environ["DIAVOLO_TELEMETRY"] = "0"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_models as mm

exe = os.path.abspath(sys.argv[1])
rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 500
extra = [open(f, "rb").read() for f in sys.argv[3:]]
rng = random.Random(7)
ODD = [-1, 0, 1, 2, 3, 7, 255, 65535, 10**6, 2**31, 2**40, 1e300, "x", [], {}, None, True]


def mutate_json(v, p):
    if rng.random() < p:
        return rng.choice(ODD)
    if isinstance(v, dict):
        return {k: mutate_json(x, p) for k, x in v.items() if rng.random() > p / 3}
    if isinstance(v, list):
        return [mutate_json(x, p) for x in v]
    return v


def mutate_bytes(b):
    b = bytearray(b)
    for _ in range(rng.randint(1, 8)):
        i = rng.randrange(len(b))
        b[i] = rng.choice([0, 1, 127, 128, 255, rng.randrange(256)])
    if rng.random() < 0.2:
        del b[rng.randrange(len(b)):]
    return bytes(b)


bad = []
with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "f.glb")
    for n in range(rounds):
        g, blob = mm.house()
        kind = n % 4 if extra else n % 3
        if kind == 0:
            data = mm.glb(mutate_json(g, rng.choice([0.005, 0.02, 0.1])), blob)
        elif kind == 1:
            data = mutate_bytes(mm.glb(g, blob))
        elif kind == 2:
            data = mm.glb(g, mutate_bytes(blob))
        else:
            data = mutate_bytes(rng.choice(extra))
        open(path, "wb").write(data)
        for args in (["check", path], ["shot", path, "-o", os.path.join(d, "o.png"), "--size", "64"]):
            try:
                rc = subprocess.run([exe, *args], capture_output=True, timeout=10).returncode
            except subprocess.TimeoutExpired:
                rc = "timeout"
            if rc not in (0, 1, 2):
                keep = "crash_%d_%s.glb" % (n, args[0])
                open(keep, "wb").write(data)
                bad.append((n, args[0], rc))

print("%d rounds, %d crashes or timeouts %s" % (rounds, len(bad), bad[:10]))
sys.exit(1 if bad else 0)
