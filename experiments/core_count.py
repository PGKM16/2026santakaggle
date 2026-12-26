"""Does growth end without a common core? Helpers that serve more than a third / more than half of the targets, in finished programs against the best known one (training puzzles only). argv: bank csv, program files"""
import os, sys, statistics as st; from collections import defaultdict, Counter; sys.path[:0] = ['.', 'experiments']
from santa.core import *; from exam import puzzle
B = read_submission(sys.argv[1]); F = defaultdict(list)
def core(p, prog):
    v = values_of(p, prog); t = [x for x in p.targets]; reg = {}; dep = []; at = {}
    for i, (op, a, b, d) in enumerate(prog): dep.append([reg[y] for y in {a, b} if y in reg]); reg[d] = i; at.setdefault(v[i], i)
    c = Counter()
    for x in t:
        S = set(); Q = [at[x]] if x in at else []
        while Q:
            i = Q.pop()
            if i not in S: S.add(i); Q += dep[i]
        c.update(S)
    n = len(t); return sum(3 * m > n for m in c.values()), sum(2 * m > n for m in c.values()), sum(m == 1 for m in c.values()), sum(c.values()) / n
for f in sys.argv[2:]: a = os.path.basename(f).split('_'); F[a[0], a[2]].append([l.split() for l in open(f) if l.strip()])
print('puzzle version | length, helpers for > 1/3 of targets, > 1/2, for one target only, helpers per target'); D = defaultdict(list)
for (k, m), X in sorted(F.items()):
    p = puzzle(k); b = B['scored_' + k]; cb = core(p, b); xs = [[(x[0], *map(int, x[1:])) for x in q] for q in X]; c = [st.mean(z) for z in zip(*[(len(x), *core(p, x)) for x in xs])]
    D[m].append((c[0] - len(b), *[u - w for u, w in zip(c[1:], cb)])); print(f'{k} {m:5s} n{len(X)} | ' + ' '.join('%.0f' % x for x in c) + ' | best known ' + ' '.join('%.0f' % x for x in (len(b), *cb)))
for m, v in D.items(): print(f'{m}: minus best known, mean of {len(v)} puzzles:', ' '.join('%+.1f' % st.mean(z) for z in zip(*v)), '| se', ' '.join('%.1f' % (st.stdev(z) / len(v) ** .5) if len(v) > 1 else '-' for z in zip(*v)))
