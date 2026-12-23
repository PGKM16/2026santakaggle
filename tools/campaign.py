"""Persistent annealing campaign: 1 gcg process per core, referee-checked merge into runs/bank.csv (starts from data/best.csv).

python3 tools/campaign.py --hours 1.9 [--workers 4]
Each job anneals one puzzle from its current best program (or a rough start) with a random arm; every result is
logged to runs/campaign.csv so arms and puzzle classes can be compared. Safe to stop and restart at any time.
"""
import argparse, csv, os, re, random, subprocess, sys, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from santa.core import load_puzzles, read_submission, replay, write_submission
from gc_jobs import starts, write

BANK, BEST, LOG = "data/best.csv", "runs/bank.csv", Path("runs/campaign.csv")   # copy BEST over BANK to commit gains
ap = argparse.ArgumentParser()
ap.add_argument("--hours", type=float, default=1.9)
ap.add_argument("--workers", type=int, default=4)
ap.add_argument("--rmax", type=float, default=3.9, help="only puzzles with instructions/target below this")
ap.add_argument("--rmin", type=float, default=0)
ap.add_argument("--arms", default="0.3:240,1:240,0.3:720,1:720", help="shi:seconds, ...")
ap.add_argument("--gapfirst", type=int, default=1)
ap.add_argument("--gaponly", type=int, default=0, help="only puzzles with a published shorter length")
a = ap.parse_args()
P, B = load_puzzles("data/puzzles.csv"), read_submission(BANK)
write_submission(BEST, P, B)
arms = [(float(x.split(":")[0]), int(x.split(":")[1])) for x in a.arms.split(",")]
gap = {r["id"]: int(r["best_known"]) for r in csv.DictReader(open("data/gaps.csv"))}
lock, busy, end = threading.Lock(), set(), time.time() + 3600 * a.hours
ntry = {}
if LOG.exists():
    for r in csv.DictReader(open(LOG)): ntry[r["id"]] = ntry.get(r["id"], 0) + 1
else: LOG.write_text("time,id,shi,secs,start,end,shrink,seed,unscheduled_len\n")

def ratio(i): return len(B[i]) / len(P[i].targets)
def pick():
    c = [i for i in P if i not in busy and a.rmin <= ratio(i) < a.rmax and len(B[i]) >= 20
         and (not a.gaponly or gap.get(i, 999) < len(B[i]))]
    return min(c, key=lambda i: (ntry.get(i, 0) - (a.gapfirst and gap.get(i, 999) < len(B[i])), random.random()))
def parse(path, i):
    best, cur = None, None
    if not os.path.exists(path): return None
    for l in open(path):
        x = l.split()
        if x[0] == "R": cur = []
        elif x[0] in "+-*/" and cur is not None: cur.append([x[0], *map(int, x[1:])])
        else: cur = None
        if cur: best = cur
    try: replay(P[i], best); return best
    except (ValueError, TypeError): return None
def worker(k):
    while time.time() < end:
        with lock:
            i = pick(); busy.add(i); shi, secs = random.choice(arms); prog = B[i]
            ntry[i] = ntry.get(i, 0) + 1
        if time.time() + secs * 1.2 > end + 60: secs = max(60, int((end - time.time()) / 1.2))
        seed = random.randrange(1, 10**6); w = f"runs/w{k}"
        write(w + ".job", [(i, secs, seed, prog)])
        Path(w + ".cfg").write_text(f"c deep=1 h=1 M=200 shi={shi} slo=0.015 shr=0.03\n")
        Path(w + ".out").unlink(missing_ok=True)
        subprocess.run(["bin/gcg", "--jobs", w + ".job", "--puzzles", "data/puzzles.csv", "--best", BEST, "--threads", "1",
                        "--secs", str(secs), "--cyc", str(secs), "--rb", "0.5", "--repair", str(secs // 10), "--cfg", w + ".cfg",
                        "--out", w + ".out"], stdout=open(w + ".txt", "w"))
        m = re.search(r"SHR n \d+ end \d+ shrink (\d+)", open(w + ".txt").read()); shr = int(m[1]) if m else -1
        new = parse(w + ".out", i)
        out = open(w + ".out").read() if os.path.exists(w + ".out") else ""
        v = re.search(r"^V \S+ (\d+)", out, re.M); vlen = int(v[1]) if v else 0   # size of an end state without a 48-register order
        with lock, open("runs/ends.txt", "a") as f: f.write(out)                  # every end state, for repair experiments
        with lock:
            busy.discard(i); n0 = len(prog); n = len(new) if new else -1
            with open(LOG, "a") as f: f.write(f"{int(time.time())},{i},{shi},{secs},{n0},{n},{shr},{seed},{vlen}\n")
            if new and n <= len(B[i]):
                gain = n < len(B[i]); B[i] = new
                if gain: print(f"{i} {n0} -> {n}  total {write_submission(BEST, P, B):,}", flush=True)
threads = [threading.Thread(target=worker, args=(k,)) for k in range(a.workers)]
[t.start() for t in threads]; [t.join() for t in threads]
print("done, total", write_submission(BEST, P, B))
