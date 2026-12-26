"""Vote and force: values h that explain several values of the present program in two steps (x = h*a+c, a and c known) are voted for; one of them, not in the program,
is made a required value and the program is repaired by a short cooling from its own state; kept if (after dropping h when it is unused) not longer. argv = file, seed, seconds, k=v."""
import json, os, random, subprocess, sys, time, tempfile
import numpy as np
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
def run(F, sd, T, shi, start):
    with tempfile.TemporaryDirectory() as d:
        T2 = sorted(set(t) | set(F)); X = []; open(d + '/p', 'w').write(f'{L} {R}\n{len(s)} {" ".join(map(str, s))}\n{len(T2)} {" ".join(map(str, T2))}\n')
        if start: json.dump(start, open(d + '/start.json', 'w')); X = ['start=' + d + '/start.json']
        o = subprocess.run([sys.executable, ROOT + '/methods/ref_gcg.py', d + '/p', str(sd), str(T), 'rest=0', 'min=0.3', 'exe=sp', 'shi=' + str(shi), *X], cwd=d, capture_output=True, text=True).stdout.split('\n')
    if not o[0].startswith('P'): return None
    return clean([[x.split()[0], *map(int, x.split()[1:])] for x in o[1:1 + int(o[0].split()[1])]])
def votes(S):
    A = np.array(sorted(S), dtype=np.int64); C = np.concatenate([[0], A, -A]); D = np.concatenate([[1], A[A > 1]]); H = []
    for x in A:
        d = x - C; d = d[d > 0]; out = []
        for a in D: q, m = np.divmod(d, a); out.append(q[m == 0])
        h = np.unique(np.concatenate(out)); H.append(h[h > 300])
    h, n = np.unique(np.concatenate(H), return_counts=True); k = (n >= 3) & ~np.isin(h, A); h, n = h[k], n[k]
    z = n * np.log(h.astype(float)); i = np.argsort(-z, kind='stable'); return h[i].tolist()
def show(p): print('P', len(p)); print('\n'.join('%s %d %d %d' % tuple(x) for x in p)); print('E', flush=True)
ex = ThreadPoolExecutor(par); T0 = g('t0', 10); n0 = int(g('n0', 4))
A = [x for x in ex.map(lambda i: run([], seed * 1000 + i, T0, 20, None), range(n0)) if x]; base = min(A, key=len); show(base); best = len(base)
print('starts', sorted(map(len, A)), file=sys.stderr); T = g('t', 1.5); shi = g('shi', 3); tried = {}; k = 0; ctl = g('ctl', 0); hist = []; V = votes(set(vals(base)) | TS)
while time.time() - t0 < end - T - 0.5:
    J = []
    for _ in range(par):
        for _ in range(50):
            h = V[min(int(len(V) * r.random() ** g('pw', 3)), len(V) - 1)]
            if tried.get(h, -99) < k - 40: break
        tried[h] = k; k += 1; J.append(([] if ctl else [h], seed * 1000 + 500 + k, T, shi, base))     # ctl=1: same coolings without the forced value
    for (F, *_), p in zip(J, ex.map(lambda a: run(*a), J)):
        if not p: hist.append(None); continue
        hist.append(len(p))
        if len(p) <= len(base) + (r.random() < g('up', 0.05)):
            base = p; V = votes(set(vals(p)) | TS)
            if len(p) < best: best = len(p); show(p); print('%.0fs %d after %d tries, forced %s' % (time.time() - t0, best, k, F), file=sys.stderr, flush=True)
print('end', best, 'tries', k, 'candidates', len(V), 'lengths', {a: hist.count(a) for a in sorted(set(hist) - {None})}, 'none', hist.count(None), file=sys.stderr)
