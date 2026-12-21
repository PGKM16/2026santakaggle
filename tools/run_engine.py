"""Run a search engine (our bin/elf, or the public triwalk) over a puzzle queue and merge results.

Both engines share one I/O format. --configs takes engine flag sets separated by ";".

  python -m tools.run_engine --exe bin/elf --configs "--mode recomplete --iters 20" --best data/best.csv --gaps data/gaps.csv --secs 60 --jobs 4 --budget 3600

* Queue: gap puzzles (a shorter program provably exists) weighted by gap, then everything else if --all.
* Every returned program is replayed by our referee; strictly shorter ones are written into --best at once.
* Equal-length variants ("V") go to runs/variants.jsonl: lineage diversity for later restarts / pheromone.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from santa.core import load_puzzles, read_submission, replay, write_submission  # noqa: E402

CONFIGS = ["--cap 1 --T 0.2 --rb 0.85 --deep 0.4", "--cap 2 --T 0.2 --rb 0.85 --deep 0.4",
           "--cap 2 --T 0.2 --rb 0.6 --deep 0.1", "--cap 3 --T 0.2 --rb 0.85 --deep 0.2",
           "--rb 0.85 --deep 0.4 --pu0 0.02 --pu1 0.0005"]


def encode(p, prog) -> str:
    head = ["P", p.id, len(p.starts), *p.starts, len(p.targets), *p.targets, p.limit, p.registers, len(prog)]
    return " ".join(map(str, head)) + "\n" + "".join("%s %d %d %d\n" % tuple(x) for x in prog)


def parse(out: str):
    lines, res = out.split("\n"), []
    for i, ln in enumerate(lines):
        if ln[:2] in ("R ", "V "):
            kind, pid, _, n = ln.split()
            prog = [[o, int(x), int(y), int(d)] for o, x, y, d in (l.split() for l in lines[i + 1:i + 1 + int(n)])]
            res.append((kind, pid, prog))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--puzzles", default="data/puzzles.csv"); ap.add_argument("--best", default="data/best.csv")
    ap.add_argument("--gaps", default="data/gaps.csv"); ap.add_argument("--exe", default="bin/elf"); ap.add_argument("--configs", default="")
    ap.add_argument("--secs", type=float, default=60); ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--budget", type=float, default=3600); ap.add_argument("--all", action="store_true")
    ap.add_argument("--only", default=""); ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()

    P = load_puzzles(a.puzzles)
    best = read_submission(a.best)
    lock = threading.Lock()
    Path("runs").mkdir(exist_ok=True)
    rng = random.Random(a.seed or time.time_ns())

    if a.only:
        weights = {k: 1.0 for k in a.only.split(",")}
    else:
        weights = {r["id"]: float(r["gap"]) for r in csv.DictReader(open(a.gaps))} if Path(a.gaps).exists() else {}
        if a.all or not weights:
            for k in P:
                weights.setdefault(k, 0.15 if len(best[k]) >= 20 else 0.0)
    ids = [k for k, w in weights.items() if w > 0]
    t_end = time.time() + a.budget
    stats = {"runs": 0, "saved": 0, "variants": 0}

    def job(_):
        if time.time() > t_end:
            return
        k = rng.choices(ids, weights=[weights[i] for i in ids])[0]
        with lock:
            prog = best[k]
        cfg = rng.choice(a.configs.split(";") if a.configs else (CONFIGS if "triwalk" in a.exe else ["--mode recomplete --iters 20"]))
        cmd = [a.exe, "--seed", str(rng.randrange(1 << 30)), *cfg.split()] + (["--time", str(a.secs)] if "triwalk" in a.exe else [])
        r = subprocess.run(cmd, input=encode(P[k], prog), capture_output=True, text=True, timeout=a.secs * 4 + 120)
        for kind, pid, cand in parse(r.stdout):
            try:
                n = replay(P[pid], cand)
            except ValueError as e:
                print(f"  {pid}: engine returned invalid program ({e})", flush=True)
                continue
            with lock:
                if n < len(best[pid]):
                    print(f"  ** {pid}: {len(best[pid])} -> {n}  [{cfg}]", flush=True)
                    stats["saved"] += len(best[pid]) - n
                    best[pid] = cand
                    write_submission(a.best, P, best)
                    with open("runs/improvements.csv", "a") as f:
                        f.write(f"{time.strftime('%F %T')},{pid},{n},{cfg}\n")
                elif n == len(best[pid]) and kind == "V":
                    stats["variants"] += 1
                    with open("runs/variants.jsonl", "a") as f:
                        f.write(json.dumps({"k": pid, "p": cand}) + "\n")
        with lock:
            stats["runs"] += 1
            if stats["runs"] % 20 == 0:
                tot = sum(len(v) for v in best.values())
                print(f"[{time.strftime('%T')}] runs {stats['runs']} saved {stats['saved']} variants {stats['variants']} total {tot:,}", flush=True)

    n_jobs = int(a.budget / a.secs * a.jobs) + a.jobs
    with ThreadPoolExecutor(a.jobs) as ex:
        list(ex.map(job, range(n_jobs)))
    tot = sum(len(v) for v in best.values())
    print(f"done: runs {stats['runs']} saved {stats['saved']} total {tot:,}")


if __name__ == "__main__":
    main()
