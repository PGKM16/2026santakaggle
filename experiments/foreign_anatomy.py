"""Structure of the public programs of 27 Dec that replaced ours, against our former programs of the same puzzles (OLD = commit before the merge).   python3 experiments/foreign_anatomy.py OLD"""
import csv, io, json, statistics as st, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import *
csv.field_size_limit(10**9); rd = csv.reader(io.StringIO(subprocess.run(['git', 'show', sys.argv[1] + ':data/best.csv'], capture_output=True, text=True, check=True).stdout)); next(rd)
old = {k: json.loads(p) for k, p in rd}; new = read_submission('data/best.csv'); P = load_puzzles('data/puzzles.csv'); K = ['scored_' + x for x in (sys.argv[2] if len(sys.argv) > 2 else '0122 0261 0389 0579 0634 0703 0481').split()]
def feat(k, prog):
    p = P[k]; R = list(p.starts) + [0] * 48; src = {}; V = {}; use = {}; T = set(p.targets); order = []; first = None
    for i, (op, a, b, d) in enumerate(prog):
        x, y = R[a], R[b]; z = x + y if op == '+' else x - y if op == '-' else x * y if op == '*' else x // y; R[d] = z; order.append(z); V[z] = (op, x, y)
        for u in {x, y}: use[u] = use.get(u, 0) + 1
        if z in T and first is None: first = i
    cone = {}
    def c(v, seen):
        if v in seen or v not in V: return
        seen.add(v); c(V[v][1], seen); c(V[v][2], seen)
    share = {}
    for t in T:
        s = set(); c(t, s)
        for v in s: share[v] = share.get(v, 0) + 1
    H = [v for v in V if v not in T]; n = len(prog); dep = {}
    def dp(v):
        if v not in V: return 0
        if v not in dep: dep[v] = 0; dep[v] = 1 + max(dp(V[v][1]), dp(V[v][2]))
        return dep[v]
    top = max(T); digs = [len(str(v)) for v in H]
    return dict(length=n, mult=sum(V[v][0] == '*' for v in V) / n, sub=sum(V[v][0] == '-' for v in V) / n, squares=sum(V[v][0] == '*' and V[v][1] == V[v][2] for v in V), has1=float(1 in V), first_target=first / n, private=sum(share.get(v, 0) == 1 for v in H), core=sum(share.get(v, 0) > len(T) / 3 for v in H),
                used_once=sum(use.get(v, 0) == 1 for v in H), max_use=max(use.values()), depth=st.mean(dp(t) for t in T), small=sum(d <= 3 for d in digs), middle=sum(4 <= d <= 8 for d in digs), large=sum(d >= 9 for d in digs), target_as_helper=sum(use.get(t, 0) > 0 for t in T))
A = [feat(k, old[k]) for k in K]; B = [feat(k, new[k]) for k in K]; print(len(K), 'puzzles; feature: ours, theirs, difference (se)')
for f in A[0]: d = [b[f] - a[f] for a, b in zip(A, B)]; print(f'{f:17s} {st.mean(a[f] for a in A):8.2f} {st.mean(b[f] for b in B):8.2f} {st.mean(d):+8.2f} ({st.stdev(d) / len(d) ** .5:.2f})', ' '.join(f'{x:+.2g}' for x in d))
# control on the whole group: independent puzzles with 12 digits, 130-175 instructions; excess = length minus a linear fit on the number of targets and sum of log2(targets)
import math
F = {r['id']: r['family'] for r in csv.DictReader(io.StringIO(subprocess.run(['git', 'show', 'origin/claude/relay-runs:data/bounds.csv'], capture_output=True, text=True, check=True).stdout))}
G = [k for k in new if F[k] == 'independent' and 130 <= len(new[k]) <= 176 and len(str(max(P[k].targets))) == 12]
import numpy as np
X = np.array([[1, len(P[k].targets), sum(math.log2(t) for t in P[k].targets), len(P[k].starts)] for k in G]); y = np.array([len(new[k]) for k in G]); w = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ w
print(f'\n{len(G)} independent 12-digit puzzles in the bank, excess over the fit: sd {e.std():.2f}; correlation of the excess with')
Q = [feat(k, new[k]) for k in G]
for f in ('core', 'middle', 'large', 'small', 'private', 'squares', 'mult', 'sub', 'depth', 'has1', 'target_as_helper'): v = np.array([q[f] / q['length'] if f in ('core', 'middle', 'large', 'small', 'private') else q[f] for q in Q]); print(f'  {f:17s} {np.corrcoef(v, e)[0, 1]:+.2f}   mean {v.mean():.2f} sd {v.std():.2f}')
m = np.array([q['middle'] / q['length'] for q in Q]); o = np.argsort(m); n = len(o) // 4
print('quarter of the group with the fewest middle values: excess %+.2f, most: %+.2f (se %.2f)' % (e[o[:n]].mean(), e[o[-n:]].mean(), (e[o[:n]].var() / n + e[o[-n:]].var() / n) ** .5))
print('theirs among them, middle share and excess:', [(k[-4:], round(float(m[G.index(k)]), 2), round(float(e[G.index(k)]), 1)) for k in K if k in G])
