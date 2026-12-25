"""G25: does q8 with much more time reach the public lengths on independent puzzles? Starts from OUR old programs (commit OLD), never from the public ones.
  python3 experiments/long_indep.py SEED [SECS=6000]     log: experiments/long_indep_log.jsonl"""
import json, re, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from popscreen import progs
from santa.core import load_puzzles, read_submission, replay, write_submission
OLD = "c4a0699"; PUBLIC = dict(scored_0083=160, scored_0098=172, scored_0242=145, scored_0411=163)
seed, secs = int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 6000; T = Path("runs/g25"); T.mkdir(exist_ok=True); old = T / "old.csv"
old.write_text(subprocess.run(["git", "show", OLD + ":data/best.csv"], capture_output=True, text=True, check=True).stdout)
P = load_puzzles("data/puzzles.csv"); S = read_submission(str(old)); lock = threading.Lock()
def valid(k, p):
    try: replay(P[k], p); return True
    except (ValueError, TypeError): return False
def run(k):
    assert len(S[k]) > PUBLIC[k] and valid(k, S[k]); t = T / f"{k}_{seed}_{secs}"; Path(f"{t}.out").unlink(missing_ok=True)
    Path(f"{t}.cfg").write_text("a deep=1 h=1 M=200 shr=0.03 shi=20 slo=0.08 plan=7 seg=24 n=8 k=2\n")
    Path(f"{t}.jobs").write_text(f"J {k} {secs} {seed} {len(S[k])}\n" + "".join("%s %d %d %d\n" % tuple(x) for x in S[k]))
    o = subprocess.run(["bin/gcpop", "--puzzles", "data/puzzles.csv", "--best", str(old), "--ref", "1000", "--jobs", f"{t}.jobs", "--threads", "1", "--secs", str(secs), "--cyc", str(secs), "--repair", str(max(3, secs // 20)), "--cpu", "1", "--rb", "0.5", "--cfg", f"{t}.cfg", "--out", f"{t}.out"], capture_output=True, text=True).stdout
    Path(f"{t}.log").write_text(o); ends = [int(x) for x in re.search(r"ends ([\d ]+)", o)[1].split()]; shr = [int(x) for x in re.findall(r"shrink (\d+)", o) if int(x) < 10**6]
    unfit = [int(x) for x in re.findall(r"REP unfit [1-9]\d* min (\d+)", o) if int(x)]; out = Path(f"{t}.out").read_text() if Path(f"{t}.out").exists() else ""; ps = [p for p in progs(out) if valid(k, p)]
    r = dict(k=k, seed=seed, secs=secs, old=len(S[k]), public=PUBLIC[k], set=min(ends + shr + unfit), fit=min(shr + [len(p) for p in ps], default=0), ends=ends, unfit=unfit)   # fit = shortest program that fits 48 registers; set = shortest value set, also when it does not fit
    with lock:
        open("experiments/long_indep_log.jsonl" if secs >= 6000 else T / "smoke.jsonl", "a").write(json.dumps(r) + "\n"); print(r, flush=True); B = read_submission("data/best.csv")
        for p in ps:
            if len(p) < len(B[k]): print("WIN", k, len(B[k]), "->", len(p), flush=True); B[k] = p; write_submission("data/best.csv", P, B)
with ThreadPoolExecutor(4) as e: list(e.map(run, PUBLIC))
