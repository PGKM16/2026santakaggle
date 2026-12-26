"""Attempt 2: pool growth. Backbone frozen (each frozen value dropped with chance 0.2), few random trap candidates (present in 25-85 % of the pool) forbidden, short runs.
usage: a2.py PUZZLE SECS RUNS SEED0 [TAG]"""
import random
from mv import *
k, secs, n, z0 = 'scored_' + sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); tag = sys.argv[5] if len(sys.argv) > 5 else 'a2'; p = P[k]; c = counts(p, pool(k))
F = sorted(v for v in c if c[v] >= 18); M = sorted(v for v in c if 5 <= c[v] <= 17); J = []
for z in range(z0, z0 + n):
    q = random.Random(z); m = (2, 4, 8)[z % 3]; J.append(dict(k=k, tag=tag, seed=z, secs=secs, freeze=[v for v in F if q.random() > .2], ban=q.sample([v for v in M if v not in F], m), src=m))
R = go(J)
for m in (2, 4, 8): print('RES', k, 'ban', m, sorted(collections.Counter(r['cut'] for r in R if r['src'] == m).items(), key=str))
