"""Attempt 3a: knock-out of the backbone. Forbid ONE helper that is present in 10+ of 20 scratch solutions, nothing frozen, neutral start.
Which forbidden helpers cost nothing (= not essential) and does any lead below the usual length? usage: a3.py PUZZLE SECS SEEDS"""
from mv import *
k, secs, n = 'scored_' + sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); p = P[k]; c = counts(p, pool(k)); M = [v for v, x in c.most_common() if x >= 10 and v > 1]
R = go([dict(k=k, tag='a3', seed=1000 * z + i, secs=secs, ban=[v], src=v) for z in range(1, n + 1) for i, v in enumerate(M)]); D = collections.defaultdict(list)
for r in R: D[r['src']].append(r['cut'] or 999)
for v in M: print('RES', k, v, 'in', c[v], sorted(D[v]))
print('RES all', collections.Counter(min(D[v]) for v in M), collections.Counter(x for v in M for x in D[v]))
