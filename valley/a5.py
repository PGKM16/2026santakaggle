"""Attempt 5: random hints. Candidates = values in no way required to be in the pool that lie in DEG+ triads with starts + targets + helpers of 5+ of 20 scratch solutions. Per run: backbone (18+) and M random
candidates frozen, neutral start; hints that the result does not use are dropped; then a short second cooling (shi=4) with nothing frozen. usage: a5.py PUZZLE SECS1 SECS2 MINUTES SEED0 [M=10 DEG=3 WORKERS=4]"""
import random, time, itertools
from mv import *
from keys_blind import degs
a = sys.argv; k, s1, s2, mins, z0 = 'scored_' + a[1], int(a[2]), int(a[3]), float(a[4]), int(a[5]); M, DEG, nw = (list(map(int, a[6:])) + [10, 3, 4][len(a[6:]):]); p = P[k]; c = counts(p, pool(k)); t0 = time.time(); ref = min(map(len, pool(k)))
F = [v for v in c if c[v] >= 18]; K = set(p.starts) | set(p.targets) | {v for v in c if c[v] >= 5}; D = degs(K, p.limit); C = sorted(w for w, x in D.items() if w not in K and x >= DEG); print(k, 'candidates', len(C), flush=True)
it = itertools.count(1); tot = []
def loop(_):
    while time.time() - t0 < mins * 60:
        i = next(it); H = random.Random(z0 + i).sample(C, min(M, len(C))); r = run(dict(k=k, tag='a5', seed=z0 + i, secs=s1, freeze=F + H, src=H))
        if not r['prog']: continue
        q = run(dict(k=k, tag='a5b', seed=z0 + i, secs=s2, shi=4, prog=r['prog'])); u = set(values(p, q['prog'] or r['prog'])); tot.append((r['cut'], q['cut'] or 999, len(u & set(H))))
        if min(r['cut'], q['cut'] or 999) < ref: print('RES BELOW', k, i, r['cut'], q['cut'], 'hints', H, 'kept', sorted(u & set(H)), f'{time.time() - t0:.0f}s', flush=True)
with ThreadPoolExecutor(nw) as ex: list(ex.map(loop, range(nw)))
print('RES', k, 'runs', len(tot), 'first', sorted(collections.Counter(x[0] for x in tot).items()), 'second', sorted(collections.Counter(x[1] for x in tot).items()), 'hints kept', collections.Counter(x[2] for x in tot))
