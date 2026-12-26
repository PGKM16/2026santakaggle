"""Runs a list of annealing jobs in one private Kaggle CPU notebook (engine source, puzzles and start programs are embedded; no data attached, no internet).
  python3 tools/kaggle_run.py push NAME JOBS.json [--hours 11.3] [--dry] [--rough: the public starting programs instead of the bank]   JOBS: [{"id","cfg","secs","seed","tag"}, ...] in order of priority
  python3 tools/kaggle_run.py fetch NAME                                   referee check, merge into data/best.csv, log in kaggle_runs/results.csv
Needs runs/gcpop_src (tools/build_drift.py ENGINE_DIR gcpop).   status NAME: state of the run."""
import time, argparse, base64, csv, io, json, lzma, os, re, subprocess, sys, tarfile, urllib.request, urllib.error
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, replay, write_submission
def api(path, body=None):
    """Kaggle REST call; the environment's proxy replaces the dummy token by the real one."""
    q = urllib.request.Request("https://www.kaggle.com/api/v1/" + path, json.dumps(body).encode() if body else None, {"Authorization": "Bearer KGAT_dummy", "Content-Type": "application/json"})
    for n in range(6):   # rate limit shared by all sessions: wait as long as Kaggle asks
        try: return json.loads(urllib.request.urlopen(q, timeout=120).read())
        except urllib.error.HTTPError as e:
            if e.code != 429 or n == 5 or "output" in path:   # downloads: one attempt, then 45 minutes of quiet (agreed 25 Dec)
                return dict(http=e.code, retry_after=e.headers.get('Retry-After'), error=e.read().decode()[:600])
            w = e.headers.get("Retry-After") or ""; time.sleep(min(900, int(w) if w.isdigit() else 40) + 5)
RUN = r'''
import base64, io, json, lzma, os, re, subprocess, tarfile, threading, time
T0 = time.time(); D = json.loads(lzma.decompress(base64.b64decode(PAYLOAD))); os.makedirs("/tmp/w", exist_ok=True); os.chdir("/tmp/w")
tarfile.open(fileobj=io.BytesIO(base64.b64decode(D["src"]))).extractall("src"); open("p.csv", "w").write(D["puzzles"]); open("b.csv", "w").write("id,program\n")
cpu = open("/proc/cpuinfo").read(); n = os.cpu_count(); v4 = all(f in cpu for f in ("avx512f", "avx512bw", "avx512vl", "avx512dq", "avx512cd"))
print(re.search("model name.*", cpu)[0], "| threads", n, "| avx512", v4, flush=True)
subprocess.run(["g++", "-O3", "-march=x86-64-v" + "34"[v4], "-std=c++20", "-pthread", "-w", "src/gcg.cpp", "-o", "gc"], check=True); print("built %.0f s" % (time.time() - T0), flush=True)
Q = list(D["jobs"]); lock = threading.Lock(); OUT = "/kaggle/working/results.jsonl"
def work():
    while True:
        with lock:
            left = D["hours"] * 3600 - (time.time() - T0); j = next((q for q in Q if (q["secs"] + 900 if D.get("long") else q["secs"] * 1.1 + 60) < left), None)
            if j is None: return
            Q.remove(j)
        t = "%s_%s_%d_%d" % (j["id"], j["tag"], j["secs"], j["seed"]); g = j["prog"]; S = str(j["secs"])
        open(t + ".cfg", "w").write(j["tag"] + " deep=1 h=1 M=200 shr=0.03 " + j["cfg"] + "\n")
        open(t + ".jobs", "w").write("J %s %s %d %d\n" % (j["id"], S, j["seed"], len(g)) + "".join("%s %d %d %d\n" % tuple(x) for x in g))
        t1 = time.time(); o = subprocess.run(["./gc", "--puzzles", "p.csv", "--best", "b.csv", "--ref", "1000", "--jobs", t + ".jobs", "--threads", "1", "--secs", S, "--cyc", S, "--repair", str(min(300, max(3, j["secs"] // 20))),
            "--rb", "0.5", "--cfg", t + ".cfg", "--out", t + ".out"], capture_output=True, text=True, env=dict(os.environ, **({"GCL_CK": D.get("ck", "/kaggle/working"), "GCL_TAG": str(j["seed"])} if D.get("long") else {}))).stdout
        r = {k: v for k, v in j.items() if k != "prog"}; r.update(wall=round(time.time() - t1), out=open(t + ".out").read() if os.path.exists(t + ".out") else "", log=o[-9000:])
        with lock:
            open(OUT, "a").write(json.dumps(r) + "\n"); print("%6.0f s" % (time.time() - T0), t, "start", len(g), "|", (o.strip().split("\nTOTAL")[0].split("\n") or [""])[-1][:60], "|", r["out"][:40].split("\n")[0], flush=True)
W = [threading.Thread(target=work) for _ in range(n)]; [w.start() for w in W]; [w.join() for w in W]; print("done, not started:", len(Q))
'''
def main():
    a = argparse.ArgumentParser(); a.add_argument("cmd"); a.add_argument("name"); a.add_argument("jobs", nargs="?"); a.add_argument("--hours", type=float, default=11.3); a.add_argument("--user", default="moritzpaal"); a.add_argument("--dry", action="store_true"); a.add_argument("--rough", action="store_true"); a.add_argument("--fr1", action="store_true", help="engine of tools/build_fr1.py; adds fr1=1 to every job"); a.add_argument("--long", action="store_true", help="engine of tools/build_long.py: state and best program of every job go to the output while it runs; one job per core, up to 40000 s"); a.add_argument("--own", action="store_true", help="start from the program in each job (field prog)"); a = a.parse_args(); assert not (a.long and a.fr1), "--long and --fr1 cannot be combined"
    P, B = load_puzzles("data/puzzles.csv"), read_submission("data/best.csv"); d = Path("kaggle_runs") / a.name; ref = f"{a.user}/santa26-{a.name}"
    if a.cmd == "push":
        jobs = json.load(open(a.jobs)); [j.update(cfg=j["cfg"] + " fr1=1") for j in jobs if a.fr1 and "fr1" not in j["cfg"]]; csv.field_size_limit(1 << 30); S = {}
        for r in csv.DictReader(open("data/raw/slow-cooling/starts.csv")): S.setdefault(r["id"], json.loads(r["program"]))
        for j in jobs: j["prog"] = j["prog"] if a.own else S.get(j["id"]) if a.rough and j["id"] in S else B[j["id"]]   # the bank, unless the rough public starts are asked for
        for j in jobs: j["start"] = replay(P[j["id"]], j["prog"])
        print("starts equal to the bank:", sum(j["start"] == len(B[j["id"]]) for j in jobs), "of", len(jobs), "|", " ".join(f"{j['id'][-4:]}:{j['start']}" for j in jobs))
        L = open("data/puzzles.csv").read().split("\n"); ids = {j["id"] for j in jobs}; b = io.BytesIO()
        with tarfile.open(fileobj=b, mode="w") as t:
            for f in sorted(Path("runs/gclong_src" if a.long else "runs/gcfr1_src" if a.fr1 else "runs/gcpop_src").iterdir()):
                if f.suffix in (".h", ".cpp"): t.add(f, f.name)
        D = dict(src=base64.b64encode(b.getvalue()).decode(), puzzles="\n".join([L[0]] + [l for l in L[1:] if l.split(",")[0] in ids]) + "\n", jobs=jobs, hours=a.hours, long=a.long)
        k = Path("runs/kaggle") / a.name; k.mkdir(parents=True, exist_ok=True)
        code = "PAYLOAD = '" + base64.b64encode(lzma.compress(json.dumps(D).encode())).decode() + "'\n" + RUN; (k / "run.py").write_text(code); print(a.name, len(jobs), "jobs,", len(code) // 1024, "KB")
        d.mkdir(parents=True, exist_ok=True); json.dump([{k: v for k, v in j.items() if k != "prog"} for j in jobs], open(d / "jobs.json", "w"))
        if not a.dry: print(api("kernels/push", dict(slug=ref, newTitle=f"santa26-{a.name}", text=code, language="python", kernelType="script", isPrivate=True, enableGpu=False, enableTpu=False, enableInternet=False,
                                                     datasetDataSources=[], competitionDataSources=[], kernelDataSources=[], modelDataSources=[], categoryIds=[])))
    elif a.cmd == "status": print(a.name, api(f"kernels/status?userName={a.user}&kernelSlug=santa26-{a.name}"))
    else:
        o = Path("runs/kaggle") / a.name / "out"; o.mkdir(parents=True, exist_ok=True); J = o.parent / "output.json"; R = json.loads(J.read_bytes()) if J.exists() else api(f"kernels/output?userName={a.user}&kernelSlug=santa26-{a.name}")
        if "http" in R: sys.exit(f"fetch failed: {R}")
        (o / "log.txt").write_text(R.get("log") or str(R)); F = R.get("files") or []; print([x["fileName"] for x in F])
        for x in F: (o / Path(x["fileName"]).name).write_bytes(urllib.request.urlopen(x["url"], timeout=300).read())
        log = Path("kaggle_runs/results.csv"); have = {tuple(r[:5]) for r in csv.reader(open(log))} if log.exists() else set(); new = not log.exists(); f = csv.writer(open(log, "a"))
        if new: f.writerow("run,id,tag,secs,seed,bank_then,program,shortest_set,ends".split(","))
        for r in map(json.loads, open(o / "results.jsonl")):
            i = r["id"]; m = re.search(r"start (\d+) end", r["log"]); st = {j["id"]: j.get("start") for j in json.load(open(d / "jobs.json"))}.get(i)
            if m and st and int(m[1]) != st: print("** WRONG START", i, m[1], "instead of", st)
            L = r["out"].split("\n"); h = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:]) if len(x) == 4 and x[0] in "+-*/"] if L[0].startswith("R ") else None; n0 = len(B[i]); n = -1
            if h:
                try: replay(P[i], h); n = len(h)
                except ValueError as e: print("invalid", i, e)
            c = [l for l in r["log"].split("\n") if "POP s" in l]; e = [int(x.split("/")[0]) for x in c[-1].split("len")[1].split()] if c else []
            if (a.name, i, r["tag"], str(r["secs"]), str(r["seed"])) in have: continue
            f.writerow([a.name, i, r["tag"], r["secs"], r["seed"], n0, n, min(e) if e else -1, " ".join(map(str, e))]); print(i, r["tag"], r["secs"], "bank", n0, "program", n, "sets", e, "wall", r["wall"])
            if 0 < n < n0: B[i] = h; print("** NEW BEST", i, n0, "->", n)
        print("bank", write_submission("data/best.csv", P, B))
if __name__ == "__main__": main()
