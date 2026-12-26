"""Training puzzles only: rank values that NO scratch end uses but that have >= 3 relations to starts, targets and helpers common to the ends. Leave-one-puzzle-out logistic model;
right = helper of the bank program. Compared: random choice, number of relations, model. argv: bank csv, ends jsonl..."""
import json, sys; sys.path[:0] = ['.', 'experiments']
import numpy as np; from collections import defaultdict, Counter
from cand_model import table, fit, auc, F; from exam import puzzle; from santa.core import *
import os; FREQ = float(os.environ.get("FREQ", 0.5))
if __name__ == '__main__':
    B = read_submission(sys.argv[1]); G = defaultdict(list); [G[r['k']].append(set(r['vals'])) for f in sys.argv[2:] for r in map(json.loads, open(f))]; D = {}
    for k, E in G.items():
        p = puzzle(k); T = set(p.targets); st = set(p.starts); b = set(values_of(p, B['scored_' + k])); U = set().union(*E) | T | st; c = Counter(v for e in E for v in e)
        S = {v for v in U if c[v] >= FREQ * len(E)} | T | st; u, X = table(S, T, p.limit); n = np.expm1(X[:, [4, 6, 8, 10]]).sum(1); ok = (n >= 2.5) & ~np.isin(u, sorted(U | {1})); D[k] = u[ok], X[ok], np.isin(u[ok], sorted(b)), n[ok]
    tot = defaultdict(list); W = {}
    for k in D:
        w = W[k] = fit(np.vstack([D[q][1] for q in D if q != k]), np.concatenate([D[q][2] for q in D if q != k]).astype(float)); u, X, y, n = D[k]
        if not y.sum(): print(k, 'none right of', len(y)); continue
        r = [y.mean() * 10] + [y[np.argsort(-z, kind='stable')[:10]].sum() for z in (n, X @ w)] + [y[np.argsort(-(X @ w), kind='stable')[:30]].sum(), auc(y, n), auc(y, X @ w)]; tot['r'].append(r)
        print(k, 'candidates', len(y), 'right', y.sum(), '| right in 10: random %.2f relations %d model %d | in 30 %d | AUC relations %.2f model %.2f' % tuple(r))
    print('mean', np.round(np.mean(tot['r'], 0), 2)); w = fit(np.vstack([D[q][1] for q in D]), np.concatenate([D[q][2] for q in D]).astype(float)); print({a: round(float(x), 2) for a, x in zip(F, w)})
