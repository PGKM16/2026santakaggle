"""Exp G33: chain on structured puzzles. Step A makes programs about as long as the bank but built differently, step B starts hot runs from them.
Like popscreen.py jobs (q8 setup), but: engine bin/gcrelay (same search, prints the program of all 8 copies, tools/build_relay.py) and an optional own start program.
  python3 experiments/chain_runs.py JOBS.json LOG.jsonl [WORKERS=4]     job = {id, seed, secs, shi, prog (optional)}; wins against the bank go to data/best.csv
Log row: k seed secs shi start bank set, ends = [[len, share of the bank's helpers], ...] of every valid copy, progs = these programs (same order)."""
import json, re, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from popscreen import progs
from santa.core import load_puzzles, read_submission, replay, write_submission
from tie_starts import helpers
P = load_puzzles("data/puzzles.csv"); T = Path("runs/chain"); T.mkdir(parents=True, exist_ok=True); lock = threading.Lock()
def run(x):
    i, j, log = x; k = j["id"]; s = j["secs"]; t = T / f"{j['seed']}_{i}"; B0 = read_submission("data/best.csv")[k]; prog = j.get("prog") or B0; replay(P[k], prog)
    Path(f"{t}.cfg").write_text(f"a deep=1 h=1 M=200 shr=0.03 shi={j['shi']} slo=0.08 plan=7 seg=24 n=8 k=2 rlim=3 rpl=3\n"); Path(f"{t}.out").unlink(missing_ok=True)
    Path(f"{t}.jobs").write_text(f"J {k} {s} {j['seed']} {len(prog)}\n" + "".join("%s %d %d %d\n" % tuple(o) for o in prog))
    o = subprocess.run(["bin/gcrelay", "--puzzles", "data/puzzles.csv", "--best", "data/best.csv", "--ref", "1000", "--jobs", f"{t}.jobs", "--threads", "1", "--secs", str(s), "--cyc", str(s), "--repair", str(max(3, s // 20)), "--cpu", "1", "--rb", "0.5", "--cfg", f"{t}.cfg", "--out", f"{t}.out"], capture_output=True, text=True).stdout
    Path(f"{t}.log").write_text(o); v = [int(y) for q in (r"ends (\d+)", r"shrink (\d+)", r"REP unfit [1-9]\d* min (\d+)") for y in re.findall(q, o)]; v = [y for y in v if y > 0]
    C = list(progs(Path(f"{t}.out").read_text())) if Path(f"{t}.out").exists() else []
    for l in o.split("\n"):
        if l.startswith("FPROG "): a = l.split()[2:]; C.append([[a[n], *map(int, a[n + 1:n + 4])] for n in range(0, len(a), 4)])
    ok = {}
    for q in C:
        try: replay(P[k], q); ok[json.dumps(q)] = q
        except (ValueError, TypeError): pass
    hb = helpers(P[k], B0); E = sorted(([len(q), round(len(helpers(P[k], q) & hb) / max(1, len(hb)), 3)], q) for q in ok.values())
    with lock:
        open(log, "a").write(json.dumps(dict(k=k, seed=j["seed"], secs=s, shi=j["shi"], start=len(prog), own=bool(j.get("prog")), bank=len(B0), set=min(v) if v else 0, ends=[e for e, _ in E], progs=[q for _, q in E])) + "\n")
        print(k, "start", len(prog), "bank", len(B0), "set", min(v) if v else 0, "valid ends", [e for e, _ in E], flush=True); B = read_submission("data/best.csv")
        if E and len(E[0][1]) < len(B[k]): print("WIN", k, len(B[k]), "->", len(E[0][1]), flush=True); B[k] = E[0][1]; write_submission("data/best.csv", P, B)
if __name__ == "__main__":
    J = json.load(open(sys.argv[1]))
    with ThreadPoolExecutor(int(sys.argv[3]) if len(sys.argv) > 3 else 4) as e: list(e.map(run, [(i, j, sys.argv[2]) for i, j in enumerate(J)]))
