"""Attempt 4: tabu walk over forbidden sets. State = forbidden set + its short-run end. Step: forbid ADD helpers of the current end (chance by how often they were visited), oldest leave after KEEP;
essential helpers (in 18+ of 20 scratch solutions) are frozen, each left free with chance 0.15 per step. Step rejected if the end is more than SLACK over the walker's reference (best scratch length).
usage: a4.py PUZZLE SECS MINUTES WALKERS SEED0 [ADD=3 KEEP=15 SLACK=1]"""
import random, time
from mv import *
a = sys.argv; k, secs, mins, nw, z0 = 'scored_' + a[1], int(a[2]), float(a[3]), int(a[4]), int(a[5]); ADD, KEEP, SL = (list(map(int, a[6:])) + [3, 15, 1][len(a[6:]):]); p = P[k]; V = pool(k); c = counts(p, V); ref = min(map(len, V)); F = [v for v in c if c[v] >= 18]; T = set(p.targets); t0 = time.time()
def walk(w):
    q = random.Random(z0 + w); g = q.choice([x for x in V if len(x) == ref]); cur = set(values(p, g)) - T; first = set(cur); vis = collections.Counter(cur); B = []; i = 0; best = ref; H = collections.Counter()
    while time.time() - t0 < mins * 60:
        i += 1; C = [v for v in cur if v not in F and v > 1]; X = []
        while len(X) < min(ADD, len(C)):
            v = q.choices(C, [vis[u] for u in C])[0]
            if v not in X: X.append(v)
        N = (B + X)[-KEEP:]; r = run(dict(k=k, tag='a4', seed=z0 + w * 10000 + i, secs=secs, freeze=[v for v in F if q.random() > .15], ban=N)); l = r['cut'] or 999; H[l] += 1
        if l <= ref + SL: B = N; cur = set(values(p, r['prog'])) - T; vis.update(cur); print('WALK', k, w, i, l, 'shared with start', len(cur & first), 'visited', len(vis), flush=True)
        elif B and q.random() < .3: B = B[ADD:]
        if l < best: best = l; print('RES BEST', k, w, i, l, flush=True)
    print('RES', k, 'walker', w, 'steps', i, 'best', best, sorted(H.items())[:6], 'visited values', len(vis))
with ThreadPoolExecutor(nw) as ex: list(ex.map(walk, range(nw)))
