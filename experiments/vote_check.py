"""Training puzzles only: would two-step voting (x = h*a+c, x in the set, a and c known) rank bank helpers that an engine end lacks?
argv: bank csv, ends jsonl files. Prints per end: missing helpers, how many get >=2 votes, their ranks against all other voted values."""
import json, sys; sys.path[:0] = ['.', 'experiments']
import numpy as np
from exam import puzzle; from santa.core import *
from concurrent.futures import ProcessPoolExecutor
def votes(S, T):
    A = np.array(sorted(S), dtype=np.int64); C = np.concatenate([[0], A, -A]); D = np.concatenate([[1], A[(A > 1)]]); H = []
    for x in sorted(S):
        d = x - C; d = d[d > 0]; out = []
        for a in D: q, r = np.divmod(d, a); out.append(q[r == 0])
        h = np.unique(np.concatenate(out)); H.append(h[h > 300])
    h, n = np.unique(np.concatenate(H), return_counts=True); return h, n
def one(j):
    k, r, b = j; p = puzzle(k); T = set(p.targets) | set(p.starts); S = set(r['vals']) | T; h, n = votes(S, T); M = b - S; W = dict(zip(h.tolist(), n.tolist())); o = []
    known = np.isin(h, sorted(S)); h2, n2 = h[~known], n[~known]; z = np.log2(h2.astype(float))
    for m in sorted(M):
        if m > 300 and W.get(m, 0) >= 2:     # rank among unknown values at least half as large
            o.append((m, W[m], int(((n2 >= W[m]) & (h2 >= m / 2)).sum())))
    return k, r['n'], len(M), sum(m > 300 for m in M), sorted(o, key=lambda x: x[2])
if __name__ == '__main__':
    B = read_submission(sys.argv[1]); J = [(r['k'], r, set(values_of(puzzle(r['k']), B['scored_' + r['k']]))) for f in sys.argv[2:] for r in map(json.loads, open(f)) if r['seed'] == 1]
    with ProcessPoolExecutor(4) as ex:
        for k, n, m, m3, o in ex.map(one, J): print(k, 'end', n, 'bank', len(B['scored_' + k]), 'missing', m, '(>300: %d)' % m3, 'voted', len(o), 'value,votes,rank:', o[:7])
