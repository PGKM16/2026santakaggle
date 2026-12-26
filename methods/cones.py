"""Selective melting: one cooling from nothing (share f0), then rounds: the helpers that a random subset of the targets needs are held, everything else is melted at s = shi and
cooled again in t seconds; kept if not longer. argv = file, seed, seconds, k=v. dev=1: 4 parallel (development)."""
import json, os, random, subprocess, sys, time, tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
f, seed, secs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); O = dict(x.split('=') for x in sys.argv[4:]); g = lambda k, d: float(O.get(k, d))
ROOT = '/home/user/2026santakaggle'; t0 = time.time(); r = random.Random(seed); par = 4 if g('dev', 0) else 1; end = secs - 4
L, s, t = [list(map(int, l.split())) for l in open(f).read().strip().split('\n')]; R = L[1]; L = L[0]; s = s[1:]; t = t[1:]; TS = set(t) | set(s)
def vals(prog):
    q = s + [0] * (R - len(s)); o = []
    for op, i, j, d in prog: a, b = q[i], q[j]; q[d] = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b; o.append(q[d])
    return o
def clean(p):    # drop instructions nobody needs (the forced value, if nothing uses it)
    need = {x for x in t if x not in s}; live = {}; v = vals(p); keep = [False] * len(p); want = set(); done = set()
    for k in range(len(p) - 1, -1, -1):
        op, i, j, d = p[k]
        if d in want or (v[k] in need and v[k] not in done):
            if v[k] in need: done.add(v[k])
            keep[k] = True; want.discard(d); want.add(i); want.add(j)
    return [x for x, y in zip(p, keep) if y]
def run(H, sd, T, shi, start):
    with tempfile.TemporaryDirectory() as d:
        X = []; open(d + '/p', 'w').write(f'{L} {R}\n{len(s)} {" ".join(map(str, s))}\n{len(t)} {" ".join(map(str, t))}\n')
        if start: json.dump(start, open(d + '/start.json', 'w')); X = ['start=' + d + '/start.json']
        if H: X += ['hints=' + ','.join(map(str, H)), 'hrel=' + O.get('hrel', '0.5')]
        o = subprocess.run([sys.executable, ROOT + '/methods/ref_gcg.py', d + '/p', str(sd), str(T), 'rest=0', 'min=0.3', 'exe=sp', 'shi=' + str(shi), *X], cwd=d, capture_output=True, text=True).stdout.split('\n')
    if not o[0].startswith('P'): return None
    return clean([[x.split()[0], *map(int, x.split()[1:])] for x in o[1:1 + int(o[0].split()[1])]])
def cone(p, W):    # helpers that the values W need in program p
    v = vals(p); src = [None] * R; dep = []; at = {}
    for i, (op, a, b, d) in enumerate(p): dep.append((src[a], src[b])); src[d] = i; at.setdefault(v[i], i)
    Q = [at[x] for x in W if x in at]; S = set()
    while Q:
        i = Q.pop()
        if i is not None and i not in S: S.add(i); Q += dep[i]
    return {v[i] for i in S} - TS - {0, 1}
def show(p): print('P', len(p)); print('\n'.join('%s %d %d %d' % tuple(x) for x in p)); print('E', flush=True)
ex = ThreadPoolExecutor(par); f0 = g('f0', 0.35); n0 = int(g('n0', 1)); T0 = f0 * end / n0 * par
A = [x for x in ex.map(lambda i: run([], seed * 1000 + i, T0, 20, None), range(n0)) if x]; base = min(A, key=len); show(base); best = len(base); first = best
T = g('t', 4); k = 0; hist = Counter(); lo, hi = g('lo', 0.3), g('hi', 0.9); tb = Counter(); gain = Counter()
while time.time() - t0 < end - T - 0.5:
    J = []
    for _ in range(par):
        q = lo + (hi - lo) * r.random(); K = [x for x in t if r.random() < q]; H = cone(base, K); k += 1; J.append(((H, seed * 1000 + 500 + k, T, g('shi', 10), base), round(q, 1)))
    for ((H, *_), q), p in zip(J, ex.map(lambda a: run(*a[0]), J)):
        if not p: hist['none'] += 1; continue
        d = len(p) - len(base); hist[max(-4, min(d, 6))] += 1; tb[q] += 1; gain[q] += d < 0
        if d <= 0 or r.random() < g('up', 0.0) and d < 2:
            base = p
            if len(p) < best: best = len(p); show(p)
print('first', first, 'end', best, 'tries', k, 'change', sorted(hist.items(), key=str), 'gains by held share', {q: (gain[q], tb[q]) for q in sorted(tb)}, file=sys.stderr)
