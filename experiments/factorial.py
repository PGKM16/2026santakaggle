"""Exp T1: factorial screen of the slow-cooling engine. Every run draws ALL settings at random, so each run informs every setting; effects come from a
least-squares fit with a separate level per puzzle. Response: shortest value set in % of the bank (negative effect = better). Rough public starts, big independent and mixed puzzles.
  python3 experiments/factorial.py run HOURS [SECS=160] [WORKERS=4] [LOG]     python3 experiments/factorial.py fit [LOG]"""
import csv, json, random, re, subprocess, sys, threading, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); csv.field_size_limit(1 << 30)
from santa.core import read_submission
K = dict(shi=[4, 10, 20], slo=[.03, .1, .2], rb=[.3, .5, .7], M=[60, 200, 600], rmcap=[6, 9, 14], dneu=[1, .3], g=[1, .3], wsel=[0, 1, -1], pw=[1, .7, 1.5], pref=[0, 1], t3=[0, 2], h=[1, 0], na=[16, 64], upm=[1, 5, 25], f2p=[1, .3])
# stage 2 (run2): only the settings still open after stage 1; everything else fixed. Same log, pooled fit.
K2 = dict(shi=[4, 10], M=[60, 200], rb=[.3, .5, .7], dneu=[1, .3], g=[1, .3], pw=[1, 1.5], slo=[.1], rmcap=[9], wsel=[0], pref=[0], t3=[0], h=[1], na=[16], upm=[1], f2p=[1])
LOG = Path("runs/factorial.jsonl"); T = Path("runs/fac"); T.mkdir(parents=True, exist_ok=True); B = {k: len(v) for k, v in read_submission("data/best.csv").items()}
def ids():
    S = {}; F = {r["id"]: r for r in csv.DictReader(open("data/bounds.csv"))}
    for r in csv.DictReader(open("data/raw/slow-cooling/starts.csv")): S.setdefault(r["id"], []).append(json.loads(r["program"]))
    return {k: v for k, v in S.items() if F[k]["family"] != "structured" and B[k] >= 110}
def one(k, prog, cfg, secs, seed, w):
    t = T / f"w{w}"; c = " ".join(f"{a}={b}" for a, b in cfg.items() if a != "rb"); Path(f"{t}.cfg").write_text(f"a deep=1 M=200 shr=0.03 {c}\n")
    Path(f"{t}.jobs").write_text(f"J {k} {secs} {seed} {len(prog)}\n" + "".join("%s %d %d %d\n" % tuple(x) for x in prog))
    o = subprocess.run(["bin/gct", "--puzzles", "data/puzzles.csv", "--best", "data/best.csv", "--ref", "1000", "--jobs", f"{t}.jobs", "--threads", "1", "--secs", str(secs), "--cyc", str(secs), "--repair", "1", "--cpu", "1", "--rb", str(cfg.get("rb", .5)), "--cfg", f"{t}.cfg"], capture_output=True, text=True).stdout
    v = [int(x) for x in re.findall(r"ends (\d+)", o)] + [int(x) for x in re.findall(r"shrink (\d+)", o)] + [int(x) for x in re.findall(r"REP unfit [1-9]\d* min (\d+)", o)]
    return dict(k=k, secs=secs, seed=seed, set=min(x for x in v if x > 0), cfg=cfg, start=len(prog))
def run(h, secs, W, log, K=K):
    S = ids(); lock = threading.Lock(); end = time.time() + 3600 * h; order = []
    def work(w):
        while time.time() + secs + 5 < end:
            with lock:
                if not order: order.extend(random.sample(sorted(S), len(S)))
                k = order.pop(); cfg = {a: random.choice(v) for a, v in K.items()}; p = random.choice(S[k]); seed = random.randrange(1, 10**6)
            r = one(k, p, cfg, secs, seed, w)
            with lock, open(log, "a") as f: f.write(json.dumps(r) + "\n")
    t = [threading.Thread(target=work, args=(w,)) for w in range(W)]; [x.start() for x in t]; [x.join() for x in t]
def fit(log):
    R = [json.loads(l) for l in open(log)]; ks = sorted({r["k"] for r in R}); col = [(a, v) for a in K for v in K[a][1:]]
    X = np.array([[float(r["k"] == k) for k in ks] + [float(r["cfg"][a] == v) for a, v in col] for r in R]); y = np.array([100 * (r["set"] / B[r["k"]] - 1) for r in R])
    b, *_ = np.linalg.lstsq(X, y, rcond=None); e = y - X @ b; df = len(y) - np.linalg.matrix_rank(X); s2 = e @ e / df; C = np.linalg.pinv(X.T @ X) * s2
    print(len(R), "runs, mean excess %.2f %%, residual sd %.2f pp" % (y.mean(), s2 ** .5)); n = len(ks)
    for i, (a, v) in enumerate(col): se = C[n + i, n + i] ** .5; print(f"  {a:6s} {K[a][0]!s:>4} -> {v!s:<4} {b[n + i]:+.2f} (se {se:.2f}) {'*' * int(min(4, abs(b[n + i]) / se - 1)) if abs(b[n + i]) > 2 * se else ''}")
if __name__ == "__main__":
    a = sys.argv[2:]
    if sys.argv[1] == "fit": fit(a[0] if a else LOG)
    else: run(float(a[0]), int(a[1]) if len(a) > 1 else 160, int(a[2]) if len(a) > 2 else 4, a[3] if len(a) > 3 else LOG, K2 if sys.argv[1] == "run2" else K)
