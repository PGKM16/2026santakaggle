"""Exp 23: escape test. bin/melt (triwalk annealer that forgets the incumbent) with a tabu ratchet on the reference's
values. Arms, equal time, same puzzles and seed: plain = annealing only; kick = reference values may not return during
the first 15 % of the run, then the ban is lifted. Puzzles: data/gaps.csv (a shorter program is known to exist).
Every improvement is replayed by the referee and merged into data/best.csv.
usage: python experiments/melt_kick.py [N=28] [SECS=8] [SEED=1]"""
import sys, csv, random, subprocess, statistics as st
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, replay, write_submission
from tools.run_engine import encode, parse
N, SECS, SEED = (list(map(int, sys.argv[1:])) + [28, 8, 1][len(sys.argv) - 1:])
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
known = {r['id']: int(r['best_known']) for r in csv.DictReader(open('data/gaps.csv'))}
ids = [k for k in sorted(known) if len(B[k]) > known[k] and len(B[k]) >= 60]
print(len(ids), 'puzzles still above a published length'); random.Random(SEED).shuffle(ids); ids = ids[:N]
ARMS = {'plain': '--pu0 0.01 --pu1 0.0001 --rb 0.3 --deep 0.2',
        'kick': '--pu0 0.03 --pu1 0.0001 --rb 0.3 --deep 0.2 --hold 0.1 --tabu 0.15'}
def job(j):
    k, a = j
    r = subprocess.run(['bin/melt', '--melt', '--time', str(SECS), '--seed', str(SEED), *ARMS[a].split()],
                       input=encode(P[k], B[k]), capture_output=True, text=True)
    f = next(l for l in r.stderr.splitlines() if l.startswith('M ')).split()
    progs = [q for _, pid, q in parse(r.stdout) if pid == k and replay(P[k], q) < len(B[k])]
    return k, a, int(f[5]), int(f[7]), eval(f[9]), progs
res = {}; new = {}
with ThreadPoolExecutor(4) as ex:
    for k, a, end, best, kept, progs in ex.map(job, [(k, a) for k in ids for a in ARMS]):
        L = len(B[k]); g = max([L - len(q) for q in progs], default=0); res[k, a] = (end - L, kept, g)
        for q in progs:
            if k not in new or len(q) < len(new[k]): new[k] = q
        if g or end < L: print(f"  {k} {a}: {L} -> {L - g} in 48 registers (value set {end}; known {known[k]}), kept {kept:.0%}", flush=True)
for a in ARMS:
    r = [res[k, a] for k in ids]
    print(f"{a:6s} saved {sum(x[2] for x in r)} on {sum(x[2] > 0 for x in r)}/{len(ids)} puzzles; end - ref mean {st.mean(x[0] for x in r):+.2f}; end <= ref {sum(x[0] <= 0 for x in r)}; old values kept {st.mean(x[1] for x in r):.0%}")
if new: print('bank', write_submission('data/best.csv', P, {**B, **new}))
