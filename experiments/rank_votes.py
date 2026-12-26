"""Training puzzles only: rank values that no scratch end uses by two-step votes (x = h*a+c for x, a, c in the common set). argv: bank csv, share of ends for the common set, ends jsonl."""
import json, sys; sys.path[:0] = ['.', 'experiments']
import numpy as np; from collections import defaultdict, Counter
from vote_check import votes; from exam import puzzle; from santa.core import *
B = read_submission(sys.argv[1]); fr = float(sys.argv[2]); G = defaultdict(list); [G[r['k']].append(set(r['vals'])) for r in map(json.loads, open(sys.argv[3]))]; tot = []
for k, E in G.items():
    p = puzzle(k); T = set(p.targets); st = set(p.starts); b = set(values_of(p, B['scored_' + k])); U = set().union(*E) | T | st; c = Counter(v for e in E for v in e); S = {v for v in U if c[v] >= max(1, fr * len(E))} | T | st
    h, n = votes(S, T); ok = ~np.isin(h, sorted(U)); h, n = h[ok], n[ok]; y = np.isin(h, sorted(b)); lg = np.log(h.astype(float)); Z = {'n': n + lg / 100, 'n*log': n * lg, 'n+log/8': n + lg / 8, 'n+log/3': n + lg / 3}
    never = len([v for v in b - U if v > 300]); r = [never, y.sum()] + [y[np.argsort(-z, kind='stable')[:m]].sum() for z in Z.values() for m in (10, 100)]; tot.append(r); print(k, 'set', len(S), 'candidates', len(h), 'never used', never, 'voted', r[1], r[2:])
print('sum: never used, voted, then right in 10/100 for', list(Z), np.sum(tot, 0))
