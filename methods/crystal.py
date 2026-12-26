"""Crystallisation: rounds of quick independent coolings from nothing. Helpers that several runs agree on become required values of the next round (a random part is
left out again each round, so a wrong one can go). Last part: one longer cooling with the agreed values. argv = puzzle file, seed, seconds, key=value.
dev=1: 4 runs in parallel (development only; the examiner uses one thread)."""
import json, os, random, subprocess, sys, time, tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
f, seed, secs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); O = dict(x.split('=') for x in sys.argv[4:]); g = lambda k, d: float(O.get(k, d))
ROOT = '/home/user/2026santakaggle'; t0 = time.time(); r = random.Random(seed); par = 4 if g('dev', 0) else 1; budget = secs - 6
L, s, t = [list(map(int, l.split())) for l in open(f).read().strip().split('\n')]; R = L[1]; L = L[0]; s = s[1:]; t = t[1:]; TS = set(t) | set(s)
def vals(prog):
    q = s + [0] * (R - len(s)); o = []
    for op, i, j, d in prog: a, b = q[i], q[j]; q[d] = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b; o.append(q[d])
    return o
best = [None]; bp = [None]; soft = int(g('soft', 1))
def run(j):
    F, sd, T = j
    with tempfile.TemporaryDirectory() as d:
        T2 = sorted(set(t) | set(() if soft else F)); X = []
        if bp[0]: json.dump(bp[0], open(d + '/start.json', 'w')); X.append('start=' + d + '/start.json')
        if soft and F: X += ['hints=' + ','.join(map(str, F)), 'hrel=' + O.get('hrel', '1')]
        open(d + '/p', 'w').write(f'{L} {R}\n{len(s)} {" ".join(map(str, s))}\n{len(T2)} {" ".join(map(str, T2))}\n')
        o = subprocess.run([sys.executable, ROOT + '/methods/ref_gcg.py', d + '/p', str(sd), str(T), 'rest=0', 'exe=sp', 'shi=' + O.get('shi', '20'), *X], cwd=d, capture_output=True, text=True).stdout.split('\n')
    if not o[0].startswith('P'): return None
    p = [[x.split()[0], *map(int, x.split()[1:])] for x in o[1:1 + int(o[0].split()[1])]]
    if best[0] is None or len(p) < best[0]: best[0] = len(p); bp[0] = p; print('\n'.join(o), flush=True)
    return len(p), set(vals(p)) - TS
ex = ThreadPoolExecutor(par); n = int(g('n', 10)); T = max(6, g('t', 6)); rounds = int(g('r', 4)); W = Counter(); F = set(); k0 = 0
fin = g('fin', 0.25) * budget; per = (budget - fin) / rounds; n = max(4, int(per / T))
for rd in range(rounds):
    J = []
    for i in range(n): D = {v for v in F if r.random() > g('drop', 0.2)}; J.append((D, seed * 1000 + k0, T)); k0 += 1
    A = [x for x in ex.map(run, J) if x]; m = sorted(x[0] for x in A); c = Counter(); w = Counter()
    for (D, _, _), x in zip(J, A):     # a required value is no evidence for itself
        for v in x[1]:
            if v not in D: c[v] += 1
        for v in F - D: w[v] += 1
    old = F; F = {v for v in old if w[v] == 0 or c[v] >= g('keep', 0.34) * w[v]} | {v for v in c if v not in old and v > 16 and c[v] >= g('q', 0.2) * len(A) and c[v] >= 2}
    print('round', rd, 'runs', len(A), 'ends', m, 'required', len(old), '->', len(F), 'best', best[0], '%.0fs' % (time.time() - t0), file=sys.stderr, flush=True)
left = fin if par > 1 else budget - (time.time() - t0)
z = list(ex.map(run, [(F, seed * 1000 + 900 + i, left) for i in range(par)])); print('final', [x and x[0] for x in z], 'required', len(F), file=sys.stderr)
