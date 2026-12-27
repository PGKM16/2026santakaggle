"""Growth instead of cooling: the structured targets are solved alone (n0 runs), then the 12-digit targets join in groups of q; at every stage nr runs from the best program,
each with its own random group, start temperature sg; the shortest one goes on (same=1: one group for all runs of a stage, so that luck of the draw is not selected). Last stage: all targets, several runs. argv = file, seed, seconds, k=v; dev=1: 4 parallel."""
import collections, json, os, random, subprocess, sys, time, tempfile
from concurrent.futures import ThreadPoolExecutor
if os.path.exists(sys.argv[1] + '.skip'): sys.exit('skipped')     # taken out of a running queue
f, seed, secs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); O = dict(x.split('=') for x in sys.argv[4:]); g = lambda k, d: float(O.get(k, d))
ROOT = '/home/user/2026santakaggle'; t0 = time.time(); r = random.Random(seed); par = 4 if g('dev', 0) else 1; budget = secs - 5
L, s, t = [list(map(int, l.split())) for l in open(f).read().strip().split('\n')]; R = L[1]; L = L[0]; s = s[1:]; t = t[1:]
def vals(prog):
    q = s + [0] * (600 - len(s)); o = []
    for op, i, j, d in prog: a, b = q[i], q[j]; q[d] = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b; o.append(q[d])
    return o
def order(S):     # value set -> instructions with one register per value; more than 48 are allowed as a start (bin/gcstepr)
    reg = {}; o = []; n = 48; want = set(S) - set(s)
    for i, x in enumerate(s): reg.setdefault(x, i)
    if 1 in want: o.append(['/', 0, 0, n]); reg[1] = n; n += 1; want.discard(1)
    while want:
        new = {}
        for v in want:
            for a in reg:
                h = next(((op, x, y) for op, x, y in (('+', a, v - a), ('-', a, a - v), ('-', v + a, a), ('*', a, v // a if v % a == 0 else -1), ('/', v * a, a), ('/', a, a // v if a % v == 0 else -1)) if x in reg and y in reg), None)
                if h: new[v] = h; break
        if not new: return None
        for v, (op, x, y) in new.items(): o.append([op, reg[x], reg[y], n]); reg[v] = n; n += 1; want.discard(v)
    return o
SETS = []     # (length, instructions with any number of registers) of runs that found no program
fits = lambda p: all(max(x[1:]) < R for x in p)
def run(j):
    T2, sd, T, shi, start, hold = j
    with tempfile.TemporaryDirectory() as d:
        X = []; open(d + '/p', 'w').write(f'{L} {R}\n{len(s)} {" ".join(map(str, s))}\n{len(T2)} {" ".join(map(str, T2))}\n')
        if start: json.dump(start, open(d + '/start.json', 'w')); X = ['start=' + d + '/start.json']
        if start and hold:
            H = sorted(set(vals(start)) - set(t) - set(s) - {0, 1}); X += ['hints=' + ','.join(map(str, H)), 'hrel=' + str(hold)]
        x = subprocess.run([sys.executable, ROOT + '/grow/ref_gcg.py', d + '/p', str(sd), str(T), 'rest=0', 'min=0.3', 'exe=sp', 'shi=' + str(shi), *X], cwd=d, capture_output=True, text=True, env={**os.environ, 'GCG': ROOT + '/bin/gcstepr', 'RAWOUT': d + '/raw'}); o = x.stdout.split('\n')
        U = order(map(int, open(d + '/raw').read().split())) if not o[0].startswith('P') and os.path.exists(d + '/raw') else None
    if not o[0].startswith('P'): print(x.stderr[-200:], file=sys.stderr); return U
    return [[x.split()[0], *map(int, x.split()[1:])] for x in o[1:1 + int(o[0].split()[1])]]
ex = ThreadPoolExecutor(par); k = [0]; nofit = [0]
def stage(groups, T, shi, start, hold=0):
    J = []
    for G in groups: k[0] += 1; J.append((G, seed * 1000 + k[0], T, shi, start, hold))
    P = list(ex.map(run, J)); X = [(not fits(p), len(p), i) for i, p in enumerate(P) if p]     # a set without a program goes on only if no run of the stage has a program
    if not X: return start, groups[0], []
    m = min(X); nofit[0] += m[0]; return P[m[2]], groups[m[2]], sorted(x[1] for x in X)
D = collections.Counter(len(str(x)) for x in t).most_common(1)[0][0]; rand = [x for x in t if len(str(x)) == D]; cur = [x for x in t if len(str(x)) != D]   # 12 digits in the original; here 18 or 15
if not cur or not rand: r.shuffle(t); cur, rand = t[:len(t) // 4], t[len(t) // 4:]
q = int(g('q', 4)); nr = int(g('nr', 4)); n0 = int(g('n0', 4)); fin = g('fin', 0.35) * budget; st = -(-len(rand) // q); a0 = g('a0', 0.2) * budget; per = (budget - fin - a0) / st / nr * par
p, _, l = stage([cur] * n0, a0 / n0 * par, 20, None); log = [f'{len(cur)}:{l}']
while rand:
    G = [cur + r.sample(rand, min(q, len(rand))) for _ in range(nr)]; G = [G[0]] * nr if g('same', 0) else G; p, cur, l = stage(G, per, g('sg', 5), p, g('hold', 0)); rand = [x for x in rand if x not in cur]; log.append(f'{len(cur)}:{l}')
def show(p): fits(p) and print('P', len(p)); fits(p) and print('\n'.join('%s %d %d %d' % tuple(x) for x in p)); fits(p) and print('E', flush=True)
show(p); nf = int(g('nf', 1)) * (par if par > 1 else 1); left = (budget - (time.time() - t0)) / nf * par
b = len(p); p2, _, l = stage([t] * nf, left, g('sf', 5), p, 0)
if len(p2) <= b or not fits(p): show(p2)
print('stages without a program', nofit[0], 'end', min(b, len(p2)), 'per run %.1fs' % per, ' '.join(log), 'final', l, '%.0fs' % (time.time() - t0), file=sys.stderr)
