"""Growth instead of cooling: the structured targets are solved alone (n0 runs), then the random targets (most common number of digits) join in groups of q; at every stage nr runs from the best program,
each with its own random group, start temperature sg; the shortest one goes on (same=1: one group for all runs of a stage, so that luck of the draw is not selected). lines=8: tournament of independent lines over the first random targets. Last stage: all targets, several runs. beam=2: two clearly different programs per stage. argv = file, seed, seconds, k=v; dev=1: 4 parallel."""
import json, os, random, subprocess, sys, time, tempfile
from concurrent.futures import ThreadPoolExecutor
f, seed, secs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); O = dict(x.split('=') for x in sys.argv[4:]); g = lambda k, d: float(O.get(k, d))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t0 = time.time(); r = random.Random(seed); par = 4 if g('dev', 0) else 1; budget = secs - 5
L, s, t = [list(map(int, l.split())) for l in open(f).read().strip().split('\n')]; R = L[1]; L = L[0]; s = s[1:]; t = t[1:]
def vals(prog):
    q = s + [0] * (600 - len(s)); o = []
    for op, i, j, d in prog: a, b = q[i], q[j]; q[d] = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b; o.append(q[d])
    return o
LONG = max(t) >> 45; nraw = [0]; VALID = []
def order(S):     # value set -> instructions with one register per value (more than 48 allowed; only as start of the next stage)
    import numpy as np
    reg = {}; o = []
    for i, x in enumerate(s): reg.setdefault(x, i)
    want = {int(x) for x in S if x not in reg}; n = 48; new = True
    if 1 in want: o.append(['/', 0, 0, n]); reg[1] = n; n += 1; want.discard(1)
    while want and new:
        A = np.array(sorted(reg), dtype=np.int64); i, j = np.triu_indices(len(A)); a, b = A[i], A[j]; W = np.array(sorted(want), dtype=np.int64); new = {}
        for op, z, ok in (('+', a + b, a <= L - b), ('-', b - a, b > a), ('*', a * b, a.astype(float) * b <= 1.01 * L), ('/', b // np.maximum(a, 1), (a > 1) & (b % np.maximum(a, 1) == 0))):
            for h in np.nonzero(ok & np.isin(z, W))[0]: v = int(z[h]); new.setdefault(v, (op, int(b[h]), int(a[h])))
        for v, (op, x, y) in new.items(): o.append([op, reg[x], reg[y], n]); reg[v] = n; n += 1; want.discard(v)
    return None if want else o
VOTE = []
if 'votes' in O:     # votes=files (glob, joined by +): helpers above 1024 that at least two of these own programs share are soft hints in every run (held while s > hrel, wrong ones may go afterwards)
    import glob; from collections import Counter as C0; c0 = C0(v for a in O['votes'].split('+') for h in sorted(glob.glob(a)) for v in set(vals([[x.split()[0], *map(int, x.split()[1:])] for x in open(h) if x.strip()])))
    VOTE = sorted(v for v, n in c0.items() if n >= 2 and v > 1024 and v not in t and v not in s); print('hints from votes', len(VOTE), file=sys.stderr, flush=True)
def run(j):
    T2, sd, T, shi, start, hold = j; REP = [] if not LONG else ['rep=0'] if len(T2) < len(t) else ['rep=%.1f' % (T * g('rf', 0.25))]     # long numbers: register repair only for complete sets
    if LONG and len(T2) == len(t): T *= 1 - g('rf', 0.25)
    with tempfile.TemporaryDirectory() as d:
        X = []; open(d + '/p', 'w').write(f'{L} {R}\n{len(s)} {" ".join(map(str, s))}\n{len(T2)} {" ".join(map(str, T2))}\n')
        if start: json.dump(start, open(d + '/start.json', 'w')); X = ['start=' + d + '/start.json']
        if start and hold:
            H = sorted(set(vals(start)) - set(t) - set(s) - {0, 1}); X += ['hints=' + ','.join(map(str, H)), 'hrel=' + str(hold)]
        if VOTE: X += ['hints=' + ','.join(map(str, VOTE)), 'hrel=' + str(g('hrel', 1))]
        x = subprocess.run([sys.executable, ROOT + '/methods/ref_gcg.py', d + '/p', str(sd), str(T), 'rest=0', 'min=0.3', 'fb=1', *REP, 'exe=sp', 'shi=' + str(shi), *X], cwd=d, capture_output=True, text=True); o = x.stdout.split('\n')
    if not o[0].startswith('P'): print(x.stderr[-200:], file=sys.stderr); return None
    P = [[x.split()[0], *map(int, x.split()[1:])] for x in o[1:1 + int(o[0].split()[1])]]
    if len(T2) == len(t) and all(max(x[1:]) < R for x in P): VALID.append((len(P), P))     # complete and with 48 registers
    if g('raw', 1):     # a shorter value set without a 48-register program may go on to the next stage
        for l in o:
            if l.startswith('S '):
                U = order([int(v) for v in l.split()[1:]]); nraw[0] += 1
                if U and len(T2) == len(t): json.dump(sorted(int(v) for v in l.split()[1:]), open(f'unfit_{len(U)}.json', 'w'))     # complete set without a 48-register program, for diagnosis
                if U and len(U) < len(P): return U
    return P
ex = ThreadPoolExecutor(par); k = [0]
def stage(groups, T, shi, start, hold=0):
    J = []
    for G in groups: k[0] += 1; J.append((G, seed * 1000 + k[0], T, shi, start, hold))
    P = list(ex.map(run, J)); X = [(len(p), i) for i, p in enumerate(P) if p]
    if g('reg', 0) and len(X) > 1:     # the register need counts in the choice: length + reg * (registers above what the best known programs need at this number of targets, 40 at half of the targets to 47 at all)
        N = list(ex.map(lambda x: regs(P[x[1]], groups[x[1]]), X)); lim = lambda G: 40 + 7 * max(0, 2 * len(G) / len(t) - 1); m = min((a + g('reg', 0) * max(0, n - lim(groups[i])), a, i) for (a, i), n in zip(X, N)); print('length/registers', sorted((a, n) for (a, _), n in zip(X, N)), 'taken', m[1], file=sys.stderr, flush=True); return P[m[2]], groups[m[2]], sorted(x[0] for x in X)
    m = min(X); return P[m[1]], groups[m[1]], sorted(x[0] for x in X)
def regs(p, G):     # fewest registers the engine's scheduler finds for the values of p in 1.5 s (bin/gcst, tools/build_sp.py)
    with tempfile.TemporaryDirectory() as d:
        open(d + '/p.csv', 'w').write('id,starting_values,targets,value_limit,registers\nX,"%s","%s",%d,%d\n' % (json.dumps(s), json.dumps(G), L, R)); open(d + '/b.csv', 'w').write('id,program\n'); open(d + '/j', 'w').write(f'J X 1 {seed} {len(p)}\n' + ''.join('%s %d %d %d\n' % tuple(q) for q in p))
        x = subprocess.run([ROOT + '/bin/gcst', '--puzzles', 'p.csv', '--best', 'b.csv', '--jobs', 'j', '--threads', '1'], cwd=d, env={**os.environ, 'SCHEDTEST': '1.5'}, capture_output=True, text=True).stdout
    return min([int(l.split()[2]) for l in x.split('\n') if l.startswith('SCHED')], default=120)
from collections import Counter
D = int(O.get('digits', Counter(len(str(x)) for x in t).most_common(1)[0][0]))     # random targets = the most common length (12 on the puzzles of the 20 pairs)
rand = [x for x in t if len(str(x)) == D]; cur = [x for x in t if len(str(x)) != D]
if not cur or not rand: r.shuffle(t); cur, rand = t[:len(t) // 4], t[len(t) // 4:]
q = int(g('q', 4)); nr = int(g('nr', 4)); n0 = int(g('n0', 4)); fin = g('fin', 0.35) * budget; st = -(-len(rand) // q); a0 = g('a0', 0.2) * budget; per = (budget - fin - a0) / st / nr * par
FROM = O.get('from')     # a complete program instead of the growth
if FROM: p = [[x.split()[0], *map(int, x.split()[1:])] for x in open(FROM) if x.strip()]; cur = list(t); rand = []; VALID.append((len(p), p)); fin = 0
M = int(g('lines', 1)); log = []
if FROM: log = [f'from {len(p)}']
elif M > 1:     # tournament: M independent lines through the first up random targets (one common order), share fl of the time; the shortest line goes on
    order_ = r.sample(rand, min(int(g('up', 6)), len(rand))); ql = int(g('ql', 2)); steps = [cur] + [cur + order_[:i + ql] for i in range(0, len(order_), ql)]; Tl = g('fl', 0.35) * budget / M / (len(steps) + 1) * par
    def line(i):
        x = None; h = []
        for j, G in enumerate(steps):
            y = run((G, seed * 1000 + 100 * i + j + 500, Tl * (2 if j == 0 else 1), 20 if x is None else g('sg', 5), x, None)); x = y or x; h.append(len(x) if x else None)
        return h, x
    Z = [z for z in ex.map(line, range(M)) if z[1]]; Z.sort(key=lambda z: z[0][-1]); p = Z[0][1]; cur = steps[-1]; rand = [x for x in rand if x not in cur]; log = [f'lines {[z[0] for z in Z]}']; a0 = 0; print('%.0fs' % (time.time() - t0), log[0], 'per run %.1f' % Tl, file=sys.stderr, flush=True)
else: p, _, l = stage([cur] * n0, a0 / n0 * par, 20, None); log = [f'{len(cur)}:{l}']
W = int(g('beam', 1)); old = s; HS = lambda p: set(vals(p)) - set(t) - set(old) - {0, 1}
if W > 1:     # beam=W: W programs with few common helpers (at most the share sh of the smaller set) go through every stage, each with its own group
    B = [(p, cur, rand)]; allr = list(rand)
    while any(b[2] for b in B):
        m = max(len(b[2]) for b in B); per = max(0.3, (budget - fin - (time.time() - t0)) / -(-m // q) / nr * par); J = []; Gs = []
        for i in range(nr): b = B[i % len(B)]; G = b[1] + r.sample(b[2], min(q, len(b[2]))); k[0] += 1; Gs.append(G); J.append((G, seed * 1000 + k[0], per, g('sg', 5), b[0], 0))
        X = sorted(((len(x), i, x) for i, x in enumerate(ex.map(run, J)) if x), key=lambda x: x[:2]); N = []
        for n, i, x in X:
            h = HS(x)
            if len(N) < W and all(len(h & y[3]) <= g('sh', 0.5) * min(len(h), len(y[3])) for y in N): N.append((x, Gs[i], [v for v in allr if v not in Gs[i]], h))
        B = N; log.append(f'{len(B[0][1])}:{[x[0] for x in X]}w{len(B)}'); print('%.0fs' % (time.time() - t0), log[-1], 'per run %.1f' % per, file=sys.stderr, flush=True)
    p, cur, rand = B[0][:3]
while rand:
    G = [cur + r.sample(rand, min(q, len(rand))) for _ in range(nr)]; G = [G[0]] * nr if g('same', 0) else G; per = max(0.3, (budget - fin - (time.time() - t0)) / -(-len(rand) // q) / nr * par); p, cur, l = stage(G, per, g('sg', 5), p, g('hold', 0)); rand = [x for x in rand if x not in cur]; log.append(f'{len(cur)}:{l}'); g('dump', 0) and json.dump(dict(targets=cur, values=sorted(set(vals(p)))), open(f'stage_{len(cur):02d}_{len(p)}.json', 'w')); print('%.0fs' % (time.time() - t0), log[-1], 'per run %.1f' % per, file=sys.stderr, flush=True)
def show(p): print('P', len(p)); print('\n'.join('%s %d %d %d' % tuple(x) for x in p)); print('E', flush=True)
if VALID: show(min(VALID)[1])
def cones(p):     # target -> number of instructions that only this target needs; and the instructions needed for a set of targets
    reg = {}; dep = []; at = {}
    for i, (x, v) in enumerate(zip(p, vals(p))): dep.append([reg[y] for y in x[1:3] if y in reg]); reg[x[3]] = i; at.setdefault(v, i)
    def need(T):
        S = set(); Q = [at[x] for x in T if x in at]
        while Q:
            i = Q.pop()
            if i not in S: S.add(i); Q += dep[i]
        return S
    C = {x: need([x]) for x in t}; c = Counter(i for x in t for i in C[x]); return {x: sum(c[i] == 1 for i in C[x]) for x in t}, need
# rg=N: drop N targets of a complete program (dk=1: more likely the more private instructions they have, 0: at random), grow them back in groups of q; rg=0 with cy: only reheats, the control
cy = g('cy', 0)     # seconds per cycle
if cy:
    pr = int(g('rg', 8)); RT = [x for x in t if len(str(x)) == D]; best = p; hist = []; dr = []
    while time.time() - t0 < budget - (0 if FROM else fin) - 0.6 * cy:
        S = min(cy, budget - (0 if FROM else fin) - (time.time() - t0))
        if not pr: x, _, l = stage([t] * int(g('rn', 3)), S / int(g('rn', 3)) * par, g('sg', 5), p)
        else:
            c, need = cones(p); w = {x: (c[x] + 0.1) ** g('dk', 1) for x in RT}; out = []
            while len(out) < min(pr, len(RT) - 2): v = r.choices(list(w), list(w.values()))[0]; out.append(v); del w[v]
            cur = [x for x in t if x not in out]; N = need(cur); V = vals(p); x = order([V[i] for i in sorted(N)]); n1 = x and len(x); ns = -(-len(out) // q); rr = int(g('rn', 3)); x = x or p
            while out:
                G = [cur + r.sample(out, min(q, len(out))) for _ in range(rr)]; x, cur, l = stage(G, S / ns / rr * par, g('sg', 5), x); out = [v for v in out if v not in cur]
            dr.append(n1)
        n = len(x); hist.append(n)
        if n <= len(p) + g('tol', 0): p = x
        if n < len(best): best = x
    p = best; print('cycles', len(hist), hist, 'after drop', dr, 'start', log[-1], 'best', len(best), file=sys.stderr); log.append(f'rg{hist} drop{dr}')
if FROM:
    b = min(VALID)[0]; show(min(VALID)[1]); print('end', b, ' '.join(log), '%.0fs' % (time.time() - t0), file=sys.stderr); sys.exit()
nf = int(g('nf', 1)) * (par if par > 1 else 1); left = (budget - (time.time() - t0)) / nf * par
p2, _, l = stage([t] * nf, left, g('sf', 5), p, 0); b = min(VALID)[0] if VALID else None; b and show(min(VALID)[1])
print('sets without registers', nraw[0], file=sys.stderr); print('end', b, 'per run %.1fs' % per, ' '.join(log), 'final', l, '%.0fs' % (time.time() - t0), file=sys.stderr)
