# run.py <fixtures> <samples> <name=command...>: right answers, wall time, peak memory
import json, os, shlex, statistics, subprocess, sys

fx, samples = sys.argv[1], sys.argv[2]
ONE = "import resource,subprocess,sys,time\nt=time.monotonic()\np=subprocess.run(sys.argv[1:],capture_output=True,text=True,timeout=120)\nprint(p.stdout)\nprint('MEASURE',time.monotonic()-t,resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024)"


def once(argv):
    p = subprocess.run([sys.executable, "-c", ONE] + argv, capture_output=True, text=True, timeout=150)
    got, secs, mb = None, None, None
    for line in p.stdout.splitlines():
        if line.startswith("MEASURE "):
            secs, mb = map(float, line.split()[1:])
        elif line.startswith("RESULT "):
            got = json.loads(line[7:])
        elif line.startswith("{"):
            d = json.loads(line)
            got = None if "error" in d else [i["code"] for i in d["issues"]]
    return got, secs, mb


cases = json.load(open(os.path.join(fx, "manifest.json")))
for spec in sys.argv[3:]:
    name, cmd = spec.split("=", 1)
    for label, files in (("faults", [(os.path.join(fx, c["file"]), c["args"], c["faults"]) for c in cases]),
                         ("samples", [(os.path.join(samples, f), [], None) for f in sorted(os.listdir(samples))])):
        right, wrong, secs, mem = 0, [], [], []
        for path, args, want in files:
            runs = [once(shlex.split(cmd) + [path] + args) for _ in range(3)]
            got = runs[0][0]
            secs.append(statistics.median(r[1] for r in runs))
            mem.append(max(r[2] for r in runs))
            if got is None or (want is not None and sorted(got) != sorted(want)):
                wrong.append((os.path.basename(path), got))
            else:
                right += 1
            if want is None:
                print(f"  {name} {os.path.basename(path)}: {secs[-1]*1000:.0f} ms, {mem[-1]:.0f} MB")
        print(f"{name} {label}: {right}/{len(files)} {'right' if label == 'faults' else 'read'}, median {statistics.median(secs)*1000:.0f} ms, peak {max(mem):.0f} MB, wrong: {wrong}")
