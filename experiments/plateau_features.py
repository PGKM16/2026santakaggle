"""Exp E5: which features of an equal-length state predict that a shortening insertion exists? Input: bin/tri --probe output files.
Within-run comparison: per run, top vs bottom third of each feature, mean number of improving insertions (ratio pooled over runs)."""
import sys, numpy as np
F = ['swapnb', 'tri', 'cand', 'sumD', 'sumdep2', 'dep1', 'pairs', 'bits']
for group in sys.argv[1:]:
    runs = {}
    for f in group.split(','):
        for l in open(f):
            q = l.split(); runs.setdefault((f, q[1]), []).append(list(map(float, q[3:])))
    use = {k: np.array(v) for k, v in runs.items() if len(v) >= 60}; act = {k: v for k, v in use.items() if (v[:, 0] > 0).sum() >= 5}
    print(f'{group}: runs {len(use)}, with >=5 improving states {len(act)}, share of improving states {np.mean([ (v[:,0]>0).mean() for v in use.values()]):.4f}')
    for j, n in enumerate(F, 1):
        hi = lo = 0; rs = []
        for v in act.values():
            x = v[:, j]; y = (v[:, 0] > 0).astype(float); a, b = np.quantile(x, [1 / 3, 2 / 3]); L, H = y[x <= a], y[x >= b]
            if x.std() == 0: continue
            hi += H.mean() / y.mean(); lo += L.mean() / y.mean(); rs.append(np.corrcoef(x, y)[0, 1])
        if rs: print(f'   {n:8s} rate top third {hi/len(rs):.2f}x  bottom third {lo/len(rs):.2f}x   corr {np.mean(rs):+.3f} (se {np.std(rs)/len(rs)**.5:.3f}, n {len(rs)})')
