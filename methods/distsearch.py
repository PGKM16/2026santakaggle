"""Distribution search over helper sets: every short run (T seconds) holds, while hot, a random draw of helpers; a helper is drawn with the weight of the archive programs that contain it
(weight exp(-(length - best) / tau), archive = the arch shortest different ones, chance times pm). Last share fin: coolings with the best draw rule. argv = file, seed, seconds, k=v; dev=1: 4 parallel."""
import json, math, os, random, subprocess, sys, time, tempfile
from concurrent.futures import ThreadPoolExecutor
f, seed, secs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); O = dict(x.split('=') for x in sys.argv[4:]); g = lambda k, d: float(O.get(k, d))
ROOT = '/home/user/2026santakaggle'; t0 = time.time(); r = random.Random(seed); par = 4 if g('dev', 0) else 1; budget = secs - 5
L, s, t = [list(map(int, l.split())) for l in open(f).read().strip().split('\n')]; R = L[1]; L = L[0]; s = s[1:]; t = t[1:]
def vals(prog):
    q = s + [0] * (R - len(s)); o = []
    for op, i, j, d in prog: a, b = q[i], q[j]; q[d] = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b; o.append(q[d])
    return o
def run(j):
    T2, sd, T, shi, start, H = j
    with tempfile.TemporaryDirectory() as d:
        X = []; open(d + '/p', 'w').write(f'{L} {R}\n{len(s)} {" ".join(map(str, s))}\n{len(T2)} {" ".join(map(str, T2))}\n')
        if start: json.dump(start, open(d + '/start.json', 'w')); X = ['start=' + d + '/start.json']
        if H: X += ['hints=' + ','.join(map(str, H)), 'hrel=' + O.get('hrel', '1')]
        x = subprocess.run([sys.executable, ROOT + '/methods/ref_gcg.py', d + '/p', str(sd), str(T), 'rest=0', 'min=0.3', 'exe=sp', 'shi=' + str(shi), *X], cwd=d, capture_output=True, text=True); o = x.stdout.split('\n')
    if not o[0].startswith('P'): print(x.stderr[-200:], file=sys.stderr); return None
    return [[x.split()[0], *map(int, x.split()[1:])] for x in o[1:1 + int(o[0].split()[1])]]
ex = ThreadPoolExecutor(par); T = g('t', 6); n0 = int(g('n0', 8)); tau = g('tau', 2); na = int(g('arch', 8)); pm = g('pm', 0.8); fin = g('fin', 0.2) * budget; A = []; k = 0; base = set(t) | set(s) | {0, 1}; best = 1 << 30; log = []
def draw(m):
    w = [math.exp(-(a[0] - A[0][0]) / tau) for a in A]; z = sum(w); p = {}
    for x, a in zip(w, A):
        for v in a[1]: p[v] = p.get(v, 0) + x / z
    return sorted(v for v in p if r.random() < p[v] * m)
def show(p): print('P', len(p)); print('\n'.join('%s %d %d %d' % tuple(x) for x in p)); print('E', flush=True)
def batch(T, m, shi):
    global k, best
    J = []
    for _ in range(par):
        k += 1; H = draw(m) if len(A) >= 2 and k > n0 else []; J.append((t, seed * 1000 + k, T, shi, A[0][2] if A else None, H))
    for j, p in zip(J, ex.map(run, J)):
        if not p: log.append(None); continue
        S = frozenset(set(vals(p)) - base); log.append(len(p))
        if len(p) < best: best = len(p); show(p)
        if all(len(S ^ a[1]) > g('dist', 6) for a in A): A.append((len(p), S, p))
        else:
            for i, a in enumerate(A):
                if len(S ^ a[1]) <= g('dist', 6) and len(p) < a[0]: A[i] = (len(p), S, p); break
        A.sort(key=lambda a: a[0]); del A[na:]
while time.time() - t0 < budget - fin - T: batch(T, pm, 20)
f0 = best; batch(budget - (time.time() - t0), pm, 20)
c = [round(sum(x for x in log[i:i + 8] if x) / max(1, sum(x is not None for x in log[i:i + 8])), 1) for i in range(0, len(log), 8)]
print('end', best, 'before last', f0, 'runs', k, 'means of 8', c, 'archive', [a[0] for a in A], 'shared by the first two', len(A[0][1] & A[1][1]), 'last', log[-par:], file=sys.stderr)
