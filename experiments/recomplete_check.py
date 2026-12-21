"""Exp 3: recomplete = keep shared scaffold, drop private chains, re-complete targets by bidirectional search (depth<=3),
schedule with the original order as hint. Reports length changes and schedulability.
usage: python experiments/recomplete_check.py N_PUZZLES [engine flags]"""
import subprocess, sys, time, random, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, replay
from tools.run_engine import encode, parse
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
ids = [k for k in sorted(P) if len(P[k].targets) >= 28]; random.Random(3).shuffle(ids); ids = ids[:int(sys.argv[1])]
t = time.time()
r = subprocess.run(['bin/elf', '--mode', 'recomplete', '--verbose', *sys.argv[2:]], input="".join(encode(P[k], B[k]) for k in ids), capture_output=True, text=True)
got = {pid: (kind, prog) for kind, pid, prog in parse(r.stdout)}
c = collections.Counter()
for pid in ids:
    if pid not in got: c['no feasible output'] += 1; continue
    n = replay(P[pid], got[pid][1]); c['shorter' if n < len(B[pid]) else 'equal'] += 1
print(f"{len(ids)} puzzles, {time.time()-t:.0f}s: {dict(c)}")
print("\n".join(r.stderr.strip().split("\n")[-8:]))
