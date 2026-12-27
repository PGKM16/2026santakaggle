"""Growth method (grow/grow.py and grow/ref_gcg.py of claude/relay-runs, idea and first version of claude/new-methods, unchanged) from scratch in one private Kaggle CPU notebook, one puzzle per core at a time.
  python3 tools/kaggle_grow.py push NAME JOBS.json [--hours 11.5] [--dry]    JOBS: [{"id","secs","seed"}, ...] in order of priority; needs runs/gcstep_src (tools/build_relay.py ENGINE_DIR ban, tools/build_step.py)
  python3 tools/kaggle_grow.py fetch NAME                                    referee check of every stored program, merge into data/best.csv
Job field "polish": seconds of q8 cooling at shi=5 (engine gclong, state and best program saved on the way) from the best program of all stages and tries, if that is at most "maxover" (8) above the bank; otherwise a second growth of that length with seed + 1000.
Job field "prog" (with "polish", "secs": 0): only the cooling, from this program.
Every program that makes all targets is kept, from every try of the last growth stage and from the final cooling; one line per finished puzzle in results.jsonl, and progress of running ones in keep_*.jsonl."""
import argparse, base64, io, json, lzma, sys, tarfile, urllib.request
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
from kaggle_run import api
from santa.core import load_puzzles, read_submission, replay, write_submission
RUN = r'''
import base64, io, json, lzma, os, re, subprocess, sys, tarfile, threading, time
OUTD, TMP = "/kaggle/working", "/tmp/w"
T0 = time.time(); D = json.loads(lzma.decompress(base64.b64decode(PAYLOAD))); os.makedirs(TMP, exist_ok=True); os.chdir(TMP)
tarfile.open(fileobj=io.BytesIO(base64.b64decode(D["src"]))).extractall("src"); os.makedirs("grow", exist_ok=True)
for f, s in D["py"].items(): open("grow/" + f, "w").write(s.replace("/home/user/2026santakaggle", TMP))
cpu = open("/proc/cpuinfo").read(); n = os.cpu_count(); v4 = all(f in cpu for f in ("avx512f", "avx512bw", "avx512vl", "avx512dq", "avx512cd"))
print(re.search("model name.*", cpu)[0], "| threads", n, "| avx512", v4, flush=True)
subprocess.run(["g++", "-O3", "-march=x86-64-v" + "34"[v4], "-std=c++20", "-pthread", "-w", "src/gcg.cpp", "-o", "gcstep"], check=True); print("built %.0f s" % (time.time() - T0), flush=True)
if D["src2"]:
    tarfile.open(fileobj=io.BytesIO(base64.b64decode(D["src2"]))).extractall("src2"); open("p.csv", "w").write(D["puzzles"]); open("b.csv", "w").write("id,program\n")
    subprocess.run(["g++", "-O3", "-march=x86-64-v" + "34"[v4], "-std=c++20", "-pthread", "-w", "src2/gcg.cpp", "-o", "gc"], check=True); print("built both %.0f s" % (time.time() - T0), flush=True)
Q = list(D["jobs"]); lock = threading.Lock(); OUT = OUTD + "/results.jsonl"
def rows(f): return [json.loads(l) for l in open(f)] if os.path.exists(f) else []
def grow(j):
        t = "%s_%d" % (j["id"], j["seed"]); keep, glog = OUTD + "/keep_" + t + ".jsonl", TMP + "/glog_" + t; open(t + ".txt", "w").write(j["text"]); t1 = time.time()
        r = subprocess.run([sys.executable, "grow/grow.py", TMP + "/" + t + ".txt", str(j["seed"]), str(j["secs"])], capture_output=True, text=True, env=dict(os.environ, GCG=TMP + "/gcstep", GLOG=glog, GKEEP=keep))
        L = []
        for x in rows(glog):
            c = x.pop("cfg"); m = re.search(r"ends ([\d ]+)", c); a = re.search(r"add (\d+)", c); L.append(dict(x, set=min(map(int, m[1].split())) if m else None, add=int(a[1]) if a else None))
        K = rows(keep); o = dict(id=j["id"], secs=j["secs"], seed=j["seed"], tag="grow", wall=round(time.time() - t1), progs=[x["prog"] for x in K], steps=L, err=r.stderr[-600:])
        with lock:
            open(OUT, "a").write(json.dumps(o) + "\n"); print("%6.0f s" % (time.time() - T0), t, "wall", o["wall"], "full programs", sorted(len(x) for x in o["progs"]), "sets of all targets", [x["set"] for x in L if x["targets"] == j["nt"]], flush=True)
        return o["progs"]
def polish(j, g):
    t = "%s_%d_polish" % (j["id"], j["seed"]); S = str(j["polish"]); t1 = time.time()
    open(t + ".cfg", "w").write("q8g deep=1 h=1 M=200 shr=0.03 shi=5 slo=0.08 plan=7 seg=24 n=8 k=2\n"); open(t + ".jobs", "w").write("J %s %s %d %d\n" % (j["id"], S, j["seed"], len(g)) + "".join("%s %d %d %d\n" % tuple(x) for x in g))
    o = subprocess.run(["./gc", "--puzzles", "p.csv", "--best", "b.csv", "--ref", "1000", "--jobs", t + ".jobs", "--threads", "1", "--secs", S, "--cyc", S, "--repair", str(min(200, max(3, j["polish"] // 20))), "--rb", "0.5", "--cfg", t + ".cfg", "--out", t + ".out"],
        capture_output=True, text=True, env=dict(os.environ, GCL_CK=OUTD, GCL_TAG=str(j["seed"])))
    L = open(t + ".out").read().split("\n") if os.path.exists(t + ".out") else []; q = [[x[0], *map(int, x[1:])] for x in (l.split() for l in L if l and not l.startswith("R")) if len(x) == 4]
    r = dict(id=j["id"], secs=j["polish"], seed=j["seed"], tag="polish", start=len(g), wall=round(time.time() - t1), progs=[q] if q else [], log=o.stdout[-6000:], err=o.stderr[-300:]); m = re.search(r"ends ([\d ]+)", r["log"])
    with lock:
        open(OUT, "a").write(json.dumps(r) + "\n"); print("%6.0f s" % (time.time() - T0), t, "start", len(g), "program", len(q), "sets", m and m[1], flush=True)
def work():
    while True:
        with lock:
            left = D["hours"] * 3600 - (time.time() - T0); j = next((q for q in Q if (q["secs"] + q.get("polish", 0)) * 1.03 + 60 < left), None)
            if j is None: return
            Q.remove(j)
        if j.get("prog"): polish(j, j["prog"]); continue
        K = grow(j)
        if j.get("polish"): polish(j, min(K, key=len)) if K and min(map(len, K)) <= j["bank"] + j.get("maxover", 8) else grow(dict(j, seed=j["seed"] + 1000, secs=j["polish"]))
W = [threading.Thread(target=work) for _ in range(n)]; [w.start() for w in W]; [w.join() for w in W]; print("done, not started:", len(Q))
'''
A = "    return [[x.split()[0], *map(int, x.split()[1:])] for x in o[1:1 + int(o[0].split()[1])]]\n"   # only change to grow.py: write down every program that makes all targets
A1 = "    P = [[x.split()[0], *map(int, x.split()[1:])] for x in o[1:1 + int(o[0].split()[1])]]\n    if len(T2) == NT and 'GKEEP' in os.environ: open(os.environ['GKEEP'], 'a').write(json.dumps(dict(shi=shi, T=T, prog=P)) + '\\n')\n    return P\n"
B = "s = s[1:]; t = t[1:]\n"
def main():
    a = argparse.ArgumentParser(); a.add_argument("cmd", choices=("push", "fetch")); a.add_argument("name"); a.add_argument("jobs", nargs="?"); a.add_argument("--hours", type=float, default=11.5); a.add_argument("--user", default="moritzpaal"); a.add_argument("--dry", action="store_true"); a = a.parse_args()
    P, ref, k = load_puzzles("data/puzzles.csv"), f"{a.user}/santa26-{a.name}", Path("runs/kaggle") / a.name; P = P if isinstance(P, dict) else {p.id: p for p in P}
    if a.cmd == "push":
        B0 = read_submission("data/best.csv"); J = json.load(open(a.jobs)); assert len({(j["id"], j["seed"]) for j in J}) == len(J)
        for j in J: p = P[j["id"]]; j.update(bank=len(B0[j["id"]]), nt=len(p.targets), text=f'{p.limit} {p.registers}\n{len(p.starts)} {" ".join(map(str, p.starts))}\n{len(p.targets)} {" ".join(map(str, p.targets))}\n')
        for j in J:
            if j.get("prog"): print(j["id"], "start", replay(P[j["id"]], j["prog"]), "bank", j["bank"]); assert j.get("polish") and not j["secs"]
        b = io.BytesIO()
        with tarfile.open(fileobj=b, mode="w") as t:
            for f in sorted(Path("runs/gcstep_src").iterdir()):
                if f.suffix in (".h", ".cpp"): t.add(f, f.name)
        g = Path("grow/grow.py").read_text(); assert g.count(A) == 1 and g.count(B) == 1; g = g.replace(A, A1).replace(B, B + "NT = len(t)\n")
        c = io.BytesIO(); two = any(j.get("polish") for j in J); Z = open("data/puzzles.csv").read().split("\n"); ids = {j["id"] for j in J}
        with tarfile.open(fileobj=c, mode="w") as t:
            for f in sorted(Path("runs/gclong_src").iterdir()):
                if f.suffix in (".h", ".cpp"): t.add(f, f.name)
        D = dict(src2=base64.b64encode(c.getvalue()).decode() if two else "", puzzles="\n".join([Z[0]] + [l for l in Z[1:] if l.split(",")[0] in ids]) + "\n" if two else "", src=base64.b64encode(b.getvalue()).decode(), py={"grow.py": g, "ref_gcg.py": Path("grow/ref_gcg.py").read_text()}, jobs=J, hours=a.hours)
        k.mkdir(parents=True, exist_ok=True); code = "PAYLOAD = '" + base64.b64encode(lzma.compress(json.dumps(D).encode())).decode() + "'\n" + RUN; (k / "run.py").write_text(code)
        print(a.name, len(J), "jobs,", len(code) // 1024, "KB,", sum(j["secs"] + j.get("polish", 0) for j in J) / 4 / 3600, "h on 4 cores without overhead")
        if a.dry: return
        d = Path("kaggle_runs") / a.name; d.mkdir(parents=True, exist_ok=True); json.dump([{x: v for x, v in j.items() if x not in ("text", "prog")} for j in J], open(d / "jobs.json", "w"))
        print(api("kernels/push", dict(slug=ref, newTitle=f"santa26-{a.name}", text=code, language="python", kernelType="script", isPrivate=True, enableGpu=False, enableTpu=False, enableInternet=False, datasetDataSources=[], competitionDataSources=[], kernelDataSources=[], modelDataSources=[], categoryIds=[])))
        return
    o = k / "out"; o.mkdir(parents=True, exist_ok=True)
    if not (o / "results.jsonl").exists():
        R = api(f"kernels/output?userName={a.user}&kernelSlug=santa26-{a.name}")
        if "http" in R: sys.exit(f"fetch failed: {R}")
        (o / "log.txt").write_text(R.get("log") or str(R))
        for x in R.get("files") or []: (o / Path(x["fileName"]).name).write_bytes(urllib.request.urlopen(x["url"], timeout=300).read())
    B0 = read_submission("data/best.csv"); S = {}
    for f in sorted(o.glob("*.jsonl")):
        for r in map(json.loads, open(f)):
            i = r["id"] if "id" in r else f.stem[5:].rsplit("_", 1)[0]
            for q in r["progs"] if "progs" in r else [r["prog"]]:
                try: replay(P[i], q); S.setdefault(i, []).append(q)
                except (ValueError, TypeError, IndexError) as e: print("INVALID", i, e)
    for f in o.glob("*.ck.prog"):   # best program of a cooling, saved on the way
        i = f.name.split(".")[0].rsplit("_", 1)[0]; q = [[x[0], *map(int, x[1:])] for x in map(str.split, f.read_text().split("\n")[1:]) if x]
        try: replay(P[i], q); S.setdefault(i, []).append(q)
        except (ValueError, TypeError, IndexError) as e: print("INVALID", f.name, e)
    for i, Q in S.items():
        q = min(Q, key=len); print(i, "bank", len(B0[i]), "program", len(q), "all", sorted(set(map(len, Q))), "** NEW BEST" if len(q) < len(B0[i]) else "")
        if len(q) < len(B0[i]): B0[i] = q
    print("bank", write_submission("data/best.csv", list(P.values()) if not isinstance(load_puzzles("data/puzzles.csv"), dict) else P, B0))
if __name__ == "__main__": main()
