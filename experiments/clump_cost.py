"""Search cost of the linked block inside a known smallest edit (runs/clump.txt from CLUMP=.. bin/gen --reach). The block D is added to the program one value
at a time, nothing is removed before the end (= the program may be |D| longer on the way). Guide = number of relations (a+b=c, a*b=c) a value has with the
present set. rank = values with at least as many relations; bits = log2(rank). Best order over all orders (exact DP); 'free' = the last value costs nothing.
usage: python experiments/clump_cost.py OLD.csv CLUMP.txt"""
import sys, math, numpy as np
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes
P = load_puzzles('data/puzzles.csv'); O = read_submission(sys.argv[1])
def cands(vals, L):
    v = np.array(sorted(vals), dtype=np.int64); i, j = np.triu_indices(len(v)); a, b = v[i], v[j]; ok = b.astype(float) * a <= 2.0**62; p = (a[ok] * b[ok]); q = (b % np.maximum(a, 1) == 0) & (a > 1) & (b > a)
    w = np.concatenate([a + b, (b - a)[b > a], p[a[ok] > 1], (b // a)[q]]); w = w[(w <= L) & (w > 1)]; u, c = np.unique(w, return_counts=True); k = ~np.isin(u, v); return u[k], c[k]
def run(line):
    x = line.split(); k = x[0]; d = x.index('D'); A = list(map(int, x[2:d])); D = list(map(int, x[d + 1:])); L = P[k].limit; S = set(P[k].starts) | set(needed_recipes(P[k], recipes_of(P[k], O[k]))) | set(A); m = len(D)
    best = {0: (0.0, [])}; n1 = 0
    for M in range(1 << m):
        if M not in best: continue
        u, c = cands(S | {D[j] for j in range(m) if M >> j & 1}, L); n1 = n1 or (len(u), int((c >= 2).sum()), int((c >= 3).sum())); cost, tr = best[M]
        for j in range(m):
            if M >> j & 1: continue
            i = np.searchsorted(u, D[j])
            if i >= len(u) or u[i] != D[j]: continue
            r = int(c[i]); b = math.log2((c >= r).sum()); N = M | 1 << j; t = (cost + (b if N != (1 << m) - 1 else 0), tr + [(r, round(b, 1))])
            if N not in best or t[0] < best[N][0]: best[N] = t
    return k, m, n1, best.get((1 << m) - 1)
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex:
        for k, m, n1, r in ex.map(run, open(sys.argv[2]).read().splitlines()): print(k, 'block', m, '| values with >=1/2/3 relations', n1, '|', f'{r[0]:.0f} bits (last value free), order (relations, bits):' if r else 'not addable one by one', r[1] if r else '')
