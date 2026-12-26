"""Attempt 1: backbone, many short runs. 0 = plain; A = freeze helpers present in 18+ of 20 scratch solutions; B = A and forbid a random half of those present in 5 to 15; C = only forbid.
usage: a1.py SECS SEEDS PUZZLE.."""
import random
from mv import *
secs, n = int(sys.argv[1]), int(sys.argv[2]); J = []
for z in range(1, n + 1):
    for k in ('scored_' + x for x in sys.argv[3:]):
        p = P[k]; c = counts(p, pool(k)); F = sorted(v for v in c if c[v] >= 18); M = sorted(v for v in c if 5 <= c[v] <= 15); X = random.Random(z).sample(M, len(M) // 2)
        J += [dict(k=k, tag=f'a1{a}_{secs}', seed=z, secs=secs, freeze=F if a in 'AB' else [], ban=X if a in 'BC' else []) for a in '0ABC']
R = go(J); D = collections.defaultdict(list)
for r in R: D[r['k'], r['tag']].append(r['cut'] or 999)
for x, v in sorted(D.items()): print(*x, sorted(v), sum(v) / len(v))
