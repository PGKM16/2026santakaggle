"""Training puzzles only: can helpers of an engine end that are in the bank program be told from the others by shape? leave-one-puzzle-out AUC. argv: bank csv, ends jsonl..."""
import json, sys; sys.path[:0] = ['.', 'experiments']
import numpy as np; from collections import Counter, defaultdict
from exam import puzzle; from santa.core import *
NAMES = ['log2', 'made+', 'made-self', 'made*', 'made square', 'used in +', 'used in *', 'distinct uses', 'made total', 'deg2 fragile', 'ratio next', 'uses by targets', 'recipe size gap']
def feats(S, T, st):
    A = sorted(S); I = S; made = defaultdict(list); use = defaultdict(set); um = Counter(); ua = Counter(); mx = A[-1]
    for i, a in enumerate(A):
        for b in A[i:]:
            if a + b > mx: break
            if a + b in I and a > 0: made[a + b].append(('+', a, b)); [use[x].add(a + b) for x in (a, b)]; ua[a] += 1; ua[b] += 1; use[a + b] |= {a, b}; ua[a + b] += 2
    for i, a in enumerate(A):
        if a < 2: continue
        for b in A[i:]:
            if a * b > mx: break
            if a * b in I: made[a * b].append(('*', a, b)); [use[x].add(a * b) for x in (a, b)]; um[a] += 1; um[b] += 1
    X = {}
    for k, v in enumerate(A):
        if v in T or v in st or v == 0: continue
        m = made[v]; lo = A[k - 1]; hi = A[k + 1] if k + 1 < len(A) else v * 2
        X[v] = [np.log2(v), sum(o == '+' for o, a, b in m), sum(o == '+' and a == b for o, a, b in m), sum(o == '*' for o, a, b in m), sum(o == '*' and a == b for o, a, b in m), ua[v], um[v], len(use[v]), len(m), len(m) == 1,
                np.log2(hi / v), sum(x in T for x in use[v]), min([abs(np.log2(max(a, 1) / max(b, 1))) for o, a, b in m] or [40])]
    return X
def auc(y, z):
    o = np.argsort(np.argsort(z)) + 1.; p = y.sum(); n = len(y) - p; return (o[y == 1].sum() - p * (p + 1) / 2) / max(p * n, 1)
def fit(X, y, l=3.0):
    w = np.zeros(X.shape[1])
    for _ in range(30): p = 1 / (1 + np.exp(-X @ w)); g = X.T @ (p - y) + l * w; H = (X * (p * (1 - p))[:, None]).T @ X + l * np.eye(len(w)); w -= np.linalg.solve(H, g)
    return w
if __name__ == '__main__':
    B = read_submission(sys.argv[1])
    for f in sys.argv[2:]:
        G = {}
        for r in map(json.loads, open(f)):
            k = r['k']; p = puzzle(k); T = set(p.targets); st = set(p.starts); b = set(values_of(p, B['scored_' + k])); F = feats(set(r['vals']) | T | st, T, st)
            G.setdefault(k, []).extend([(*x, v in b) for v, x in F.items()])
        ks = list(G); D = {k: np.array(G[k], dtype=float) for k in ks}
        def prep(M): M = np.log1p(np.maximum(M, 0)); return M
        res = []; W = []
        for k in ks:
            Z = np.vstack([D[q] for q in ks if q != k]); m, s = prep(Z[:, :-1]).mean(0), prep(Z[:, :-1]).std(0) + 1e-9; q = lambda M: np.hstack([(prep(M) - m) / s, ((prep(M) - m) / s) ** 2, np.ones((len(M), 1))])
            w = fit(q(Z[:, :-1]), Z[:, -1]); W.append(w); res.append((k, len(D[k]), round(D[k][:, -1].mean(), 2), round(auc(D[k][:, -1], q(D[k][:, :-1]) @ w), 2)))
        print(f, 'AUC mean %.3f' % np.mean([r[3] for r in res])); print(res); w = np.mean(W, 0); n = len(NAMES); print({a: (round(x, 2), round(y, 2)) for a, x, y in zip(NAMES, w[:n], w[n:])})
