"""Exp T2: factorial screen of population cooling (plan=7) on medium puzzles, n=1 = plain slow cooling. Same method and fit as experiments/factorial.py; wins go to data/best.csv.
  python3 experiments/popscreen.py run HOURS [SECS=1200] [WORKERS=4]     python3 experiments/popscreen.py fit"""
import csv, json, random, re, subprocess, sys, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import factorial as F
from santa.core import load_puzzles, read_submission, replay, write_submission
K = dict(n=[8, 1, 3, 16], kf=[.25, .5], seg=[24, 12, 48], shi=[20, 10, 40], slo=[.08, .2]); LOG = Path("runs/popscreen.jsonl"); T = Path("runs/pops"); T.mkdir(parents=True, exist_ok=True)
def one(k, prog, c, secs, seed, w):
    t = T / f"w{w}"; s = f"shi={c['shi']} slo={c['slo']}" + (f" plan=7 seg={c['seg']} n={c['n']} k={max(1, round(c['n'] * c['kf']))}" if c["n"] > 1 else "")
    Path(f"{t}.cfg").write_text(f"a deep=1 h=1 M=200 shr=0.03 {s}\n"); Path(f"{t}.out").unlink(missing_ok=True)
    Path(f"{t}.jobs").write_text(f"J {k} {secs} {seed} {len(prog)}\n" + "".join("%s %d %d %d\n" % tuple(x) for x in prog))
    o = subprocess.run(["bin/gcpop", "--puzzles", "data/puzzles.csv", "--best", "data/best.csv", "--ref", "1000", "--jobs", f"{t}.jobs", "--threads", "1", "--secs", str(secs), "--cyc", str(secs), "--repair", str(max(3, secs // 20)), "--cpu", "1", "--rb", "0.5", "--cfg", f"{t}.cfg", "--out", f"{t}.out"], capture_output=True, text=True).stdout
    v = [int(x) for p in (r"ends (\d+)", r"shrink (\d+)", r"REP unfit [1-9]\d* min (\d+)") for x in re.findall(p, o)]; v = [x for x in v if x > 0]
    out = Path(f"{t}.out").read_text() if Path(f"{t}.out").exists() else ""
    return dict(k=k, secs=secs, seed=seed, set=min(v) if v else 0, cfg=c, start=len(prog), out=out, log=o[-1500:])
def progs(out):
    cur = None
    for l in out.split("\n") + ["."]:
        x = l.split()
        if x and x[0] in ("+", "-", "*", "/") and cur is not None: cur.append([x[0], *map(int, x[1:])])
        else:
            if cur: yield cur
            cur = [] if x and x[0] == "R" else None
def run(h, secs, W):
    P = load_puzzles("data/puzzles.csv"); S = F.ids(); ids = sorted(sorted(k for k in S if F.B[k] <= 165), key=lambda k: random.Random("T2" + k).random())[:12]; print(ids, flush=True)
    lock = threading.Lock(); end = time.time() + 3600 * h; order = []
    def work(w):
        while time.time() + secs * 1.05 + 30 < end:
            with lock:
                if not order: order.extend(random.sample(ids, len(ids)))
                k = order.pop(); c = {a: random.choice(v) for a, v in K.items()}; seed = random.randrange(1, 10**6)
            r = one(k, S[k][0], c, secs, seed, w)
            with lock:
                open(LOG, "a").write(json.dumps(r) + "\n"); B = read_submission("data/best.csv")
                for p in progs(r["out"]):
                    try: replay(P[k], p)
                    except (ValueError, TypeError): continue
                    if len(p) < len(B[k]): print("WIN", k, len(B[k]), "->", len(p), flush=True); B[k] = p; write_submission("data/best.csv", P, B)
                print(k, r["set"], "bank", F.B[k], c, flush=True)
    t = [threading.Thread(target=work, args=(w,)) for w in range(W)]; [x.start() for x in t]; [x.join() for x in t]
def jobs(path, N=8, W=4):
    """Runs the first N jobs of a Kaggle job list here instead (local cores are about twice as fast), then the list keeps the rest."""
    from concurrent.futures import ThreadPoolExecutor
    P = load_puzzles("data/puzzles.csv"); J = json.load(open(path)); lock = threading.Lock(); todo = J[:N]; json.dump(J[N:], open(path, "w"))
    def f(x):
        i, j = x; k = j["id"]; c = dict(n=8, kf=.25, seg=24, shi=j.get("shi", 20), slo=.08); r = one(k, j.get("prog") or read_submission("data/best.csv")[k], c, j.get("local", 3300), j["seed"], f"j{i}")
        with lock:
            open("runs/popjobs.jsonl", "a").write(json.dumps(r) + "\n"); B = read_submission("data/best.csv"); print(k, r["set"], "bank", len(B[k]), flush=True)
            for p in progs(r["out"]):
                try: replay(P[k], p)
                except (ValueError, TypeError): continue
                if len(p) < len(B[k]): print("WIN", k, len(B[k]), "->", len(p), flush=True); B[k] = p; write_submission("data/best.csv", P, B)
    with ThreadPoolExecutor(W) as e: list(e.map(f, enumerate(todo)))
if __name__ == "__main__":
    a = sys.argv[2:]
    if sys.argv[1] == "run": run(float(a[0]), int(a[1]) if len(a) > 1 else 1200, int(a[2]) if len(a) > 2 else 4)
    elif sys.argv[1] == "jobs": jobs(a[0], int(a[1]) if len(a) > 1 else 8)
    else: F.K = K; F.fit(LOG)
