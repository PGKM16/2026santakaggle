"""Can a cheap 2-step score see the values of a known improvement? Program before the linked block (runs/clump.txt), candidates = all one-step values.
score2(w) = number of (s, op) with w op s again a one-step value (or in the program), i.e. how well w would connect; score1 = relations to the program.
Reported: percentile of each needed one-step value among 300 random candidates of the same size (+-1 bit). 50 = no signal.  usage: OLD.csv CLUMP.txt"""
import sys, numpy as np
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from clump_cost import cands, P, O, recipes_of, needed_recipes
def run(line):
    x = line.split(); k = x[0]; d = x.index('D'); A = list(map(int, x[2:d])); D = list(map(int, x[d + 1:])); L = P[k].limit; S = set(P[k].starts) | set(needed_recipes(P[k], recipes_of(P[k], O[k]))) | set(A); T = np.array(P[k].targets, dtype=np.int64)
    u, c = cands(S, L); U = np.union1d(u, np.array(sorted(S))); s = np.array(sorted(S), dtype=np.int64); rng = np.random.default_rng(1); bits = np.floor(np.log2(u.astype(float)))
    def sc(w):
        r = [w + s, np.abs(w - s), (s[s.astype(float) * w <= L]) * w]; q = s[(s > 1) & (s < w)]; q = q[w % q == 0]; r.append(w // q); q = s[s > w]; r.append(q[q % w == 0] // w if w > 1 else q[:0]); r = np.concatenate(r); r = r[(r > 1) & (r <= L)]; i = np.minimum(np.searchsorted(U, r), len(U) - 1); return int((U[i] == r).sum())
    out = []
    for w in D:
        i = np.searchsorted(u, w)
        if i >= len(u) or u[i] != w: continue
        g = np.flatnonzero(np.abs(bits - bits[i]) <= 1); g = rng.choice(g, min(300, len(g)), replace=False); a = np.array([sc(int(v)) for v in u[g]]); b = sc(w); p2 = 100 * ((a < b).mean() + (a == b).mean() / 2); p1 = 100 * ((c[g] < c[i]).mean() + (c[g] == c[i]).mean() / 2); out.append((round(p1), round(p2)))
    return k, len(D), out
if __name__ == '__main__':
    al = []
    with ProcessPoolExecutor(4) as ex:
        for k, m, o in ex.map(run, open(sys.argv[2]).read().splitlines()): print(k, 'block', m, 'one-step values: (percentile 1-step score, 2-step score)', o); al += o
    a = np.array(al); print('n', len(a), 'mean percentile', a.mean(0).round(1), 'se', (a.std(0) / len(a) ** .5).round(1), '| median', np.median(a, 0), '| share in top 10 %', (a >= 90).mean(0).round(2))
