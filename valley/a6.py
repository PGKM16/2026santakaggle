"""Ablation of attempt 5, arms in turns. H = as attempt 5; N = no hints (backbone, second cooling); L = hints from one-step values in only 1 triad; X = hints without backbone; P = 17 s plain runs.
usage: a6.py PUZZLE SECS1 SECS2 MINUTES SEED0 ARMS [M=10 DEG=3]"""
import random, time, itertools
from mv import *
from keys_blind import degs
a = sys.argv; k, s1, s2, mins, z0, ARMS = 'scored_' + a[1], int(a[2]), int(a[3]), float(a[4]), int(a[5]), a[6]; M, DEG = (list(map(int, a[7:])) + [10, 3][len(a[7:]):]); p = P[k]; c = counts(p, pool(k)); t0 = time.time(); ref = min(map(len, pool(k)))
F = [v for v in c if c[v] >= 18]; K = set(p.starts) | set(p.targets) | {v for v in c if c[v] >= 5}; D = degs(K, p.limit); C = sorted(w for w, x in D.items() if w not in K and x >= DEG); C1 = sorted(w for w, x in D.items() if w not in K and x == 1)
it = itertools.count(0); tot = collections.defaultdict(list)
def loop(_):
    while time.time() - t0 < mins * 60:
        i = next(it); A = ARMS[i % len(ARMS)]; z = z0 + i // len(ARMS); q = random.Random(z * 7 + 1); H = q.sample(C, M) if A in 'HX' else q.sample(C1, M) if A == 'L' else []
        if A == 'P': r = run(dict(k=k, tag='a6P', seed=z, secs=s1 + s2)); tot[A].append(r['cut'] or 999); continue
        r = run(dict(k=k, tag='a6' + A, seed=z, secs=s1, freeze=(F if A != 'X' else []) + H, src=H))
        if not r['prog']: continue
        e = run(dict(k=k, tag='a6b' + A, seed=z, secs=s2, shi=4, prog=r['prog'], src=H)); tot[A].append(min(r['cut'], e['cut'] or 999))
with ThreadPoolExecutor(4) as ex: list(ex.map(loop, range(4)))
for A in ARMS: print('RES', k, A, len(tot[A]), 'below', sum(x < ref for x in tot[A]), sorted(collections.Counter(tot[A]).items()))
