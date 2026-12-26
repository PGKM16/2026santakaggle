"""Growth (grow/grow.py of claude/new-methods, version of claude/relay-runs) with several lines kept alive; plan and marks in PLAN.md, "Growth with two lines".   argv = file, seed, seconds, k=v
lines=1: the stock method, same draws and seeds. lines=2: the two shortest of the first four runs start two lines; in each stage 4 targets join, the SAME for all, and each line gets 2 tries;
the line with the shorter best try leads; the other survives with its own best if it is at most gap=3 longer, otherwise the leader's second try takes its place. The last cooling starts from the leader."""
import collections, json, os, random, subprocess, sys, tempfile, time
f, seed, secs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); O = dict(x.split('=') for x in sys.argv[4:]); g = lambda k, d: float(O.get(k, d))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t0 = time.time(); r = random.Random(seed); budget = secs - 5; two = g('lines', 1) == 2
L, s, t = [list(map(int, l.split())) for l in open(f).read().strip().split('\n')]; R = L[1]; L = L[0]; s = s[1:]; t = t[1:]
def vals(prog):
    q = s + [0] * (R - len(s)); o = []
    for op, i, j, d in prog: a, b = q[i], q[j]; q[d] = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b; o.append(q[d])
    return o
def run(T2, sd, T, shi, start):
    with tempfile.TemporaryDirectory() as d:
        X = []; open(d + '/p', 'w').write(f'{L} {R}\n{len(s)} {" ".join(map(str, s))}\n{len(T2)} {" ".join(map(str, T2))}\n')
        if start: json.dump(start, open(d + '/start.json', 'w')); X = ['start=' + d + '/start.json']
        x = subprocess.run([sys.executable, ROOT + '/grow/ref_gcg.py', d + '/p', str(sd), str(T), 'rest=0', 'min=0.3', 'exe=sp', 'shi=' + str(shi), *X], cwd=d, capture_output=True, text=True); o = x.stdout.split('\n')
    if not o[0].startswith('P'): print(x.stderr[-200:], file=sys.stderr); return None
    return [[x.split()[0], *map(int, x.split()[1:])] for x in o[1:1 + int(o[0].split()[1])]]
n = [0]
def tries(groups, T, shi, starts):
    P = []
    for G, st in zip(groups, starts): n[0] += 1; P.append(run(G, seed * 1000 + n[0], T, shi, st))
    return P
def share(p, q): a, b = (set(vals(x)) - set(t) - set(s) - {0, 1} for x in (p, q)); return round(len(a & b) / max(1, min(len(a), len(b))), 3)
def note(**k): print('STAGE', json.dumps(k), file=sys.stderr, flush=True)
order = lambda P, I: sorted((len(P[i]), i) for i in I if P[i])
D = collections.Counter(len(str(x)) for x in t).most_common(1)[0][0]; rand = [x for x in t if len(str(x)) == D]; cur = [x for x in t if len(str(x)) != D]
if not cur or not rand: r.shuffle(t); cur, rand = t[:len(t) // 4], t[len(t) // 4:]
q = 4; nr = 4; fin = .35 * budget; st = -(-len(rand) // q); a0 = .2 * budget; per = (budget - fin - a0) / st / nr
P = tries([cur] * 4, a0 / 4, 20, [None] * 4); X = order(P, range(4)); lead = P[X[0][1]]; sec = P[X[1][1]] if len(X) > 1 else lead; note(targets=len(cur), len=[len(p) if p else 0 for p in P], share=share(lead, sec))
while rand:
    if not two:
        G = [cur + r.sample(rand, min(q, len(rand))) for _ in range(nr)]; P = tries(G, per, 5, [lead] * nr); X = order(P, range(nr)); lead = P[X[0][1]]; cur = G[X[0][1]]; rand = [x for x in rand if x not in cur]
        note(targets=len(cur), len=[len(p) if p else 0 for p in P], share=share(lead, P[X[1][1]]) if len(X) > 1 else None)
    else:
        cur = cur + r.sample(rand, min(q, len(rand))); rand = [x for x in rand if x not in cur]; P = tries([cur] * 4, per, 5, [lead, lead, sec, sec]); A, B = order(P, (0, 1)), order(P, (2, 3))
        swap = bool(B) and (not A or B[0][0] < A[0][0])
        if swap: A, B = B, A
        keep = bool(B) and B[0][0] <= A[0][0] + g('gap', 3); lead = P[A[0][1]]; sec = P[B[0][1]] if keep else P[A[1][1]] if len(A) > 1 else lead
        note(targets=len(cur), len=[len(p) if p else 0 for p in P], swap=swap, kept=keep, share=share(lead, sec), share_lines=share(lead, P[B[0][1]]) if B else None)
def out(p): print('P', len(p)); print('\n'.join('%s %d %d %d' % tuple(x) for x in p)); print('E', flush=True)
out(lead); p2 = tries([t], budget - (time.time() - t0), 5, [lead])[0]
if p2 and len(p2) <= len(lead): out(p2)
print('per run %.1fs' % per, 'final', len(lead), '->', p2 and len(p2), '%.0fs' % (time.time() - t0), file=sys.stderr)
