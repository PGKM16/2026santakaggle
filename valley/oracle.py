"""Diagnosis only, uses the bank: how much correct knowledge does a short run need to reach the bank valley? Results never feed the search (separate log tag 'or', excluded from the pool).
K = backbone (18+ of 20) that is in the bank; O0 = K; O1 = every pool helper of the bank; O2 = K and all wrong pool helpers in 5+ of 20 forbidden; O3/O4/O5 = K and 1/3/6 random bank-only helpers. usage: oracle.py SECS RUNS PUZZLE.."""
import random
from mv import *
B = read_submission('data/best.csv'); secs, n = int(sys.argv[1]), int(sys.argv[2]); J = []
for z in range(1, n + 1):
    for k in ('scored_' + x for x in sys.argv[3:]):
        p = P[k]; c = counts(p, pool(k)); b = set(values(p, B[k])) - set(p.targets); K = [v for v in c if c[v] >= 18 and v in b]; new = sorted(b - set(c)); q = random.Random(z)
        for t, F, X in (('O0', K, []), ('O1', [v for v in c if v in b], []), ('O2', K, [v for v in c if c[v] >= 5 and v not in b]), *((f'O{i}', K + q.sample(new, m), []) for i, m in ((3, 1), (4, 3), (5, 6)))):
            J.append(dict(k=k, tag='or' + t, seed=z, secs=secs, freeze=F, ban=X))
R = go(J); D = collections.defaultdict(list)
for r in R: D[r['k'], r['tag'], r['nf'], r['nb']].append(r['cut'] or 999)
for x, v in sorted(D.items()): print('RES', len(B[x[0]]), *x, sorted(v))
