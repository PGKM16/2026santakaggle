"""Exp 19: generator test. Exact minimum tree size of each target from the starting values ALONE (bin/mitm, <= K),
against random numbers of the same size (null). If targets come from short hidden programs, they are shallower.
usage: python experiments/starts_depth.py PER_FAMILY [K]
"""
import sys, csv, random, subprocess, collections
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles

P = load_puzzles('data/puzzles.csv')
FAM = {r['id']: r['fam'] for r in csv.DictReader(open('data/raw/santa-2026-dag-lns-programs/families.csv'))}


def depths(starts, lim, vals, K):
    line = f"J {lim} {len(starts)} {' '.join(map(str, starts))} {len(vals)} {' '.join(map(str, vals))} {K}\n"
    out = subprocess.run(['bin/mitm'], input=line, capture_output=True, text=True).stdout.split('\n')
    return [int(l.split()[2]) for l in out if l.startswith('T ')]


def job(a):
    k, K = a; p = P[k]; T = sorted(set(p.targets) - set(p.starts)); rng = random.Random(k)
    N = [rng.randrange(t // 2, t) | 1 for t in T]
    return k, FAM[k], depths(list(p.starts), p.limit, T, K), depths(list(p.starts), p.limit, N, K)


if __name__ == '__main__':
    n = int(sys.argv[1]); K = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    ids = []
    for fam in ('independent', 'mixed', 'shared', 'multiplicative'):
        f = [k for k in sorted(P) if FAM[k] == fam and len(P[k].targets) >= 28]; ids += f[::max(1, len(f) // n)][:n]
    agg = collections.defaultdict(lambda: [collections.Counter(), collections.Counter()])
    with Pool(2) as pool:
        for k, fam, d, nd in pool.imap_unordered(job, [(k, K) for k in ids]):
            agg[fam][0].update(d); agg[fam][1].update(nd)
            print(k, fam, 'real', sorted(collections.Counter(d).items()), '| null', sorted(collections.Counter(nd).items()), flush=True)
    for fam, (r, nu) in agg.items():
        print(f"{fam:15s} real {sorted(r.items())}\n{'':15s} null {sorted(nu.items())}")
