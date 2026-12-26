"""Private instructions per random target (itself included) in finished programs and the best known; and by counting: expected number of ways to reach a random target from n fixed values with k instructions.
argv: bank csv, program files"""
import os, sys, math, statistics as st; from collections import Counter; sys.path[:0] = ['.', 'experiments']
from santa.core import *; from exam import puzzle
def priv(p, prog):
    v = values_of(p, prog); reg = {}; dep = []; at = {}
    for i, (op, a, b, d) in enumerate(prog): dep.append([reg[y] for y in {a, b} if y in reg]); reg[d] = i; at.setdefault(v[i], i)
    C = {}; c = Counter()
    for x in p.targets:
        S = set(); Q = [at[x]] if x in at else []
        while Q:
            i = Q.pop()
            if i not in S: S.add(i); Q += dep[i]
        C[x] = S; c.update(S)
    L = Counter(len(str(x)) for x in p.targets).most_common(1)[0][0]; return L, [sum(c[i] == 1 for i in C[x]) for x in p.targets if len(str(x)) == L]
# trees with k operations over n values: n^(k+1) * (leaf-labelled shapes) * 3 useful operations each, divided by symmetry 2^k; hit chance of one tree about 1/t (values spread evenly over size)
for D, n in ((12, 140), (15, 180), (18, 220)): print(f'{D} digits, {n} values: expected ways', ' '.join(f'{k}:{n ** (k + 1) * math.comb(2 * k, k) / (k + 1) * 3 ** k / 2 ** k / 10 ** D / (D * 2.3):.1e}' for k in range(2, 8)))
B = read_submission(sys.argv[1]); H = {}
for f in sys.argv[2:]:
    k, _, m = os.path.basename(f).split('_')[:3]; p = puzzle(k); pr = [(x[0], *map(int, x[1:])) for x in (l.split() for l in open(f)) if x]
    L, a = priv(p, pr); H.setdefault((L, m), []).extend(a)
    if (L, k) not in H: H[L, k] = 1; H.setdefault((L, 'best'), []).extend(priv(p, B['scored_' + k])[1])
for (L, m), a in sorted((x for x in H.items() if x[1] != 1), key=str): c = Counter(a); print(L, 'digits', f'{m:5s}', f'targets {len(a)} mean {st.mean(a):.2f} | share with 0..9 private instructions:', ' '.join(f'{100 * c[i] / len(a):.0f}' for i in range(10)))
