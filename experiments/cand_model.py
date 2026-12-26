"""Training puzzles only: P(candidate is a helper of the bank program | its relations to a hot set of the engine). Leave-one-puzzle-out.
argv: bank csv, dump files <puzzle>_<seed> (one line per snapshot: s values...). Writes the weights of the model trained on all puzzles to data/cand_model.json."""
import json, os, sys; sys.path[:0] = ['.', 'experiments']
import numpy as np; from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from exam import puzzle; from santa.core import *
F = ['bias', 'log2w', 'w>=2^14', 'w>=2^28', 'dSum', 'dSumT', 'rSum', 'rSumT', 'dMul', 'dMulT', 'rMul', 'rMulT', 'self', 'targets', 'anyMul', 'anyMulT', 'rAny', 'minCo<=1024', 'n==2']
MIN = int(os.environ.get('MINW', 2))     # smallest candidate looked at
def table(S, T, L, own=False):
    """candidates with >= 2 relations to S (own: the members of S) and their features"""
    A = np.array(sorted(x for x in S if x > 0), dtype=np.int64); n = len(A); tg = np.isin(A, sorted(T)); i, j = np.triu_indices(n); a, b = A[i], A[j]; P = []
    def add(w, kind, t, co): P.append((w, np.full(len(w), kind), t.astype(np.int64), co))
    m = a + b <= L; add((a + b)[m], 1, (tg[i] | tg[j])[m], b[m]); m = b > a; add((b - a)[m], 0, tg[j][m], a[m])       # w = a+b ; w + a = b (t: b is a target)
    f = (a > 1) & (a.astype(float) * b <= L); add((a * b)[f], 3, (tg[i] | tg[j])[f], b[f])
    q = (a > 1) & (b > a) & (b % np.maximum(a, 1) == 0); add((b // np.maximum(a, 1))[q], 2, tg[j][q], a[q])
    e = A % 2 == 0; add(A[e] // 2, 4, tg[e], A[e] // 2); r = np.sqrt(A.astype(float)).round().astype(np.int64); e = (r * r == A) & (r > 1); add(r[e], 5, tg[e], r[e])
    w, k, t, co = [np.concatenate(x) for x in zip(*P)]
    ok = np.isin(w, A) if own else ~np.isin(w, A); w, k, t, co = w[ok], k[ok], t[ok], co[ok]; u, inv, c = np.unique(w, return_inverse=True, return_counts=True)
    keep = c >= 2; X = np.zeros((len(u), len(F))); C = lambda m: np.bincount(inv[m], minlength=len(u)).astype(float); lg = np.log2(u.astype(float))
    n0, n1, n2, n3 = [C(k == z) for z in range(4)]; t0, t1, t2, t3 = [C((k == z) & (t > 0)) for z in range(4)]; self_ = C(k >= 4); t2 += C((k == 5) & (t > 0)); t0 += C((k == 4) & (t > 0)); n2 += C(k == 5); n0 += C(k == 4)
    l = np.log1p; X[:, 0] = 1; X[:, 1] = lg / 10; X[:, 2] = lg >= 14; X[:, 3] = lg >= 28
    for z, v in zip(range(4, 13), (n0, t0, n1, t1, n2, t2, n3, t3, self_)): X[:, z] = l(v)
    X[:, 13] = l(t0 + t2); X[:, 14] = (n2 + n3) > 0; X[:, 15] = t2 > 0; X[:, 16] = (n1 + n3) > 0; X[:, 17] = C((k == 2) & (co <= 1024)) > 0; X[:, 18] = c == 2
    return u[keep], X[keep]
def fit(X, y, l=5.0):
    w = np.zeros(X.shape[1])
    for _ in range(25): p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30))); H = (X * (p * (1 - p))[:, None]).T @ X + l * np.eye(len(w)); w -= np.linalg.solve(H, X.T @ (p - y) + l * w)
    return w
def auc(y, z): o = np.argsort(np.argsort(z)) + 1.; p = y.sum(); n = len(y) - p; return (o[y].sum() - p * (p + 1) / 2) / max(p * n, 1)
def load(j):
    bank, f = j; k = os.path.basename(f).split('_')[0]; p = puzzle(k); T = set(p.targets); st = set(p.starts); b = set(values_of(p, bank)) - T - st; O = []
    for l in open(f):
        a = l.split(); S = set(map(int, a[1:])) | T | st
        for own in (False, True):
            u, X = table(S, T, p.limit, own); ok = ~np.isin(u, sorted(T | st | {1})) & (u >= MIN); u, X = u[ok], X[ok]; O.append((k, float(a[0]), own, X, np.isin(u, sorted(b))))
    return O
if __name__ == '__main__':
    B = read_submission(sys.argv[1]); files = [f for f in sys.argv[2:] if not f.endswith('.len')]
    with ProcessPoolExecutor(3) as ex: R = [x for o in ex.map(load, [(B['scored_' + os.path.basename(f).split('_')[0]], f) for f in files]) for x in o]
    ks = sorted({r[0] for r in R}); out = {}
    for own in (False, True):
        D = defaultdict(list); [D[r[0]].append((r[1], r[3], r[4])) for r in R if r[2] == own]; W = {}; res = defaultdict(list)
        for k in ks:
            X = np.vstack([x[1] for q in ks if q != k for x in D[q]]); y = np.concatenate([x[2] for q in ks if q != k for x in D[q]]); w = W[k] = fit(X, y.astype(float))
            for s, X, y in D[k]:
                if y.sum(): z = X @ w; o = np.argsort(-z); h = max(1, len(o) // 10); res[s].append((auc(y, z), y.mean(), y[o[:h]].sum() / y.sum(), len(y)))
        print('members' if own else 'candidates')
        for s in sorted(res, reverse=True): m = np.mean(res[s], 0); print('  s %4g AUC %.3f  share right %.4f  caught by the best tenth %.2f  number %d' % (s, *m))
        w = fit(np.vstack([x[1] for q in ks for x in D[q]]), np.concatenate([x[2] for q in ks for x in D[q]]).astype(float)); print('  ', {a: round(float(x), 2) for a, x in zip(F, w)}); out['members' if own else 'candidates'] = w.tolist()
        os.makedirs('runs/cw', exist_ok=True); [open(f"runs/cw/{k}{'m' if own else 'c'}", 'w').write(' '.join('%.4f' % x for x in v)) for k, v in [*W.items(), ('all', w)]]     # one file per left-out puzzle
    json.dump(dict(features=F, **out), open('data/cand_model.json', 'w'))
