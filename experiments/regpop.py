"""Exp T4: region cooling. Population cooling (plan=7 of bin/gcreg, built by tools/build_drift.py ENGINE_DIR gcreg) of ONE part of a long bank program.
Region = a group of targets that share helpers, plus every helper only they use; all other values stay as free, frozen givens.
  python3 experiments/regpop.py JOBS.json [WORKERS=4]     job = {"id", "reg": helpers in the region (0 = whole program), "secs", "seed"}
  python3 experiments/regpop.py list OUT.json REG SECS SEED PART PARTS [LO=160]     jobs for every PARTS-th mixed/independent puzzle with a bank >= LO, most headroom per instruction first
  python3 experiments/regpop.py report [LOG=runs/regpop.jsonl]     wins, excess, share of the region changed, runs whose shortest value set had no 48-register program
Build (needs data/puzzles.csv and the public engine, see "How to run this list" in PLAN.md): python3 tools/build_drift.py data/raw/slow-cooling/engine gcreg   (no AVX-512: MARCH=x86-64-v3)
Wins are replayed and written to data/best.csv; log runs/regpop.jsonl."""
import csv, json, os, random, re, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent)); sys.path.insert(0, str(Path(__file__).resolve().parent))
from popscreen import progs
from santa.core import load_puzzles, read_submission, recipes_of, replay, values_of, write_submission
CFG = "a deep=1 h=1 M=200 shr=0.03 shi=20 slo=0.08 plan=7 seg=24 n=8 k=2 warm=4\n"
def region(p, prog, m, rng):
    """values to melt: grow a target group greedily by the number of helpers that become exclusive to it, until about m helpers are free"""
    rec = recipes_of(p, prog); S = set(p.starts); T = [t for t in p.targets if t not in S]; users = {}
    for t in T:
        st, seen = [t], set()
        while st:
            v = st.pop()
            if v in S or v in seen: continue
            seen.add(v); users.setdefault(v, set()).add(t); st += [x for x in rec[v][1:3]]
    H = [v for v in users if v not in set(T)]; G = {rng.choice(T)}; ex = lambda g: sum(users[v] <= g for v in H)
    while ex(G) < m and len(G) < len(T):
        c = [t for t in T if t not in G]
        s = {t: ex(G | {t}) for t in c}; b = max(s.values()); near = [t for t in c if s[t] == b]
        if b == ex(G): near = [t for t in c if any(users[v] & G and t in users[v] for v in H)] or c   # nothing freed yet: take a target that shares a helper
        G.add(rng.choice(near))
    return [v for v in H if users[v] <= G] + sorted(G), len(G), ex(G), len(T), len(H)
def one(P, j, prog):
    k = j["id"]; t = Path(f"runs/regpop/{k}_{j['reg']}_{j['seed']}"); t.mkdir(parents=True, exist_ok=True); info = None; env = dict(os.environ)
    if j["reg"]: hot, *info = region(P[k], prog, j["reg"], random.Random(f"{k}{j['seed']}")); (t / f"{k}.txt").write_text(" ".join(map(str, hot))); env["GCR_HOT"] = str(t)
    (t / "cfg").write_text(CFG); (t / "out").unlink(missing_ok=True); (t / "jobs").write_text(f"J {k} {j['secs']} {j['seed']} {len(prog)}\n" + "".join("%s %d %d %d\n" % tuple(x) for x in prog))
    s = str(j["secs"]); o = subprocess.run(["bin/gcreg", "--puzzles", "data/puzzles.csv", "--best", "data/best.csv", "--ref", "1000", "--jobs", str(t / "jobs"), "--threads", "1", "--secs", s, "--cyc", s, "--repair", str(max(3, j["secs"] // 20)), "--cpu", "1", "--rb", "0.5", "--cfg", str(t / "cfg"), "--out", str(t / "out")], capture_output=True, text=True, env=env).stdout
    e = re.search(r"ends((?: \d+)+)", o); e = [int(x) for x in e[1].split()] if e else []; new = None; old = set(values_of(P[k], prog))
    out = (t / "out").read_text() if (t / "out").exists() else ""; V = [set(map(int, l.split()[3:])) for l in out.split("\n") if l.startswith("V")]
    return dict(j, start=len(prog), info=info, ends=e, raw=o[-6000:], out=out, changed=[len(v - old) for v in V] + [len(set(values_of(P[k], q)) - old) for q in progs(out)])
def main(path, W=4):
    P = load_puzzles("data/puzzles.csv"); J = json.load(open(path)); lock = threading.Lock()
    def f(j):
        r = one(P, j, read_submission("data/best.csv")[j["id"]])
        with lock:
            open("runs/regpop.jsonl", "a").write(json.dumps(r) + "\n"); B = read_submission("data/best.csv"); k = j["id"]
            print(k, "reg", j["reg"], "targets/helpers/of", r["info"], "start", r["start"], "ends", sorted(r["ends"]), "changed", r["changed"], flush=True)
            for p in progs(r["out"]):
                try: replay(P[k], p)
                except (ValueError, TypeError) as x: print("INVALID", k, x, flush=True); continue
                if len(p) < len(B[k]): print("WIN", k, len(B[k]), "->", len(p), flush=True); B[k] = p; write_submission("data/best.csv", P, B)
    with ThreadPoolExecutor(W) as e: list(e.map(f, J))
def make(out, reg, secs, seed, part, parts, lo=160):
    B = {k: len(v) for k, v in read_submission("data/best.csv").items()}; R = {r["id"]: r for r in csv.DictReader(open("data/bounds.csv"))}
    room = {k: (float(R[k]["headroom"] or 0) - int(R[k]["best"]) + B[k]) / B[k] for k in B if R[k]["family"] in ("mixed", "independent") and B[k] >= lo}
    K = sorted(room, key=lambda k: -room[k])[part::parts]; json.dump([dict(id=k, reg=reg, secs=secs, seed=seed) for k in K], open(out, "w")); print(len(K), "jobs", len(K) * secs / 3600, "core h", K[:5])
def report(log="runs/regpop.jsonl"):
    g = {}
    for r in map(json.loads, open(log)):
        if r["secs"] < 300: continue
        u = re.search(r"REP unfit (\d+) min (\d+)", r["raw"]); fit = [len(q) for q in progs(r["out"])]; m = min(r["ends"] + ([int(u[2])] if u and int(u[1]) else []))
        g.setdefault(r["reg"], []).append((m - r["start"], min(fit) - r["start"] if fit else None, r["id"], max(r["changed"] or [0]), r["info"]))
    for m, v in sorted(g.items()):
        print(f"reg {m}: {len(v)} runs; shortest set vs start mean {sum(x[0] for x in v) / len(v):+.2f}; wins {sum(x[1] is not None and x[1] < 0 for x in v)}; no program {sum(x[1] is None for x in v)}; shorter set without a program {sum(x[0] < 0 and (x[1] is None or x[1] >= 0) for x in v)}")
        for x in v: print("  ", *x)
if __name__ == "__main__" and sys.argv[1] in ("list", "report"): make(sys.argv[2], *map(int, sys.argv[3:])) if sys.argv[1] == "list" else report(*sys.argv[2:])
elif __name__ == "__main__": main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4)
