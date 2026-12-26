"""Exp M29: partial restarts on 17-18 digit puzzles (assignment of the coordination session, counterpart to valley/hubs.py of claude/dreamy-heisenberg-soyyhj).
Arms, 1,200 s of CPU each, seed 230: H25 / H50 = a random 25 / 50 % of the bank program's helpers held as extra targets, everything else forgotten, neutral start, shi=20; C = shi=5 from the bank program.
Neutral start for so many values (over 512 if written out at once): targets as chains, then the held values in groups, 20 s at shi=3 after each group; that time is taken from the 1,200 s. Only targets, starts and held values enter.
Engine bin/gcset (tools/build_setio.py). Afterwards held values nothing needs are removed. Bank: runs/bank463.csv (123,463, coordination branch, 26 Dec).
usage: python3 experiments/partial_restart.py prep K ARM (test of the start) | run | show        log data/partial_restart.jsonl (no values), sets and programs in runs/partial/"""
import collections, csv, json, os, random, re, statistics as st, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import *
P = load_puzzles('data/puzzles.csv'); B = read_submission('runs/bank463.csv'); KS = ['scored_' + x for x in '0203 0424 0217 0075 0446 0581 0612 0444'.split()]; W = Path('runs/partial'); W.mkdir(parents=True, exist_ok=True)
LOG = Path('data/partial_restart.jsonl'); SEED = 230; SECS = 1200; STEP = 20; lock = threading.Lock()
def helpers(k): p = P[k]; return sorted(set(values_of(p, B[k])) - set(p.targets) - set(p.starts))
def held(k, arm):   # H25 is a part of H50
    h = helpers(k); o = random.Random(f'{SEED}{k}').sample(h, len(h)); return sorted(o[:round(len(h) * {'H25': .25, 'H50': .5}[arm])])
def small(p):   # shared small values: 1..20 and a ladder of sums to about 2000
    C = list(range(1, 21)); x, y = 19, 20
    while len(C) < 40: x, y = y, y + C[len(C) - 17]; C.append(y)
    return C
def add(S, V, p, room):   # add the values V one by one: one step from two known values, two steps, else backwards as t = q * m +- r with small m, r
    S = set(S) | {1}; C = small(p); S |= set(C); L = p.limit; left = list(V); s1 = None
    while left:
        t = left[0]; new = None
        if t in S: left.pop(0); continue
        if len(S) > room - 14: break
        A = sorted(S)
        def one(v): return any((v - a in S) or (v + a in S) or (a > 1 and (v % a == 0 and v // a in S or v * a in S)) for a in A)
        if one(t): new = [t]
        else:
            if s1 is None or s1[1] != len(S):
                a = np.array(A, dtype=np.uint64); f = a.astype(float); X = [np.add.outer(a, a).ravel(), (np.maximum.outer(a, a) - np.minimum.outer(a, a)).ravel()]; m = np.multiply.outer(f, f) <= L * .999; X.append(np.multiply.outer(a, a)[m]); s1 = (np.unique(np.concatenate(X)), len(S))
            Z = s1[0]; q = [abs(t - a) for a in A] + [t + a for a in A] + [t // a for a in A if a > 1 and t % a == 0]; q = [x for x in q if 0 < x <= L]; i = np.searchsorted(Z, np.array(q, dtype=np.uint64)); i[i == len(Z)] = 0; h = [x for x, j in zip(q, i) if int(Z[j]) == x]
            if h: new = [h[0], t]
        if new is None:
            F = {t: ()}; end = None
            for _ in range(40):
                N = {}
                for x, path in F.items():
                    for r in [0] + C:
                        for w in ({x} if r == 0 else {x - r, x + r}):
                            if 0 < w <= L:
                                for m in C[1:]:
                                    if w % m == 0 and w // m not in N: N[w // m] = path + ((w, x) if w != x else (x,),)
                e = [x for x in N if x in S]
                if e: end = min(e, key=lambda x: sum(len(y) for y in N[x])); break
                F = {x: N[x] for x in sorted(N)[:150]}
            new = [v for g in N[end] for v in g]
        S |= set(new); left.pop(0)
    return S, left
def closed(p, S):
    """triples of the set and check that everything follows from the starts"""
    V = sorted(S); D = set(V) | set(p.starts); T = collections.defaultdict(list); A = sorted(D); L = p.limit
    for i, a in enumerate(A):
        for b in A[i:]:
            for r in (a + b, b - a, a * b, b // a if a and b % a == 0 else 0):
                if r in D and r != a and r != b and 0 < r <= L: T[r].append((a, b))
            if a == b and 1 in D: T[1].append((a, a))
    return T
def follows(p, S, T):
    K = set(p.starts); left = set(S) - K; go = True
    while go and left:
        n = {v for v in left if any(a in K and b in K for a, b in T[v])}; K |= n; left -= n; go = bool(n)
    return not left
def prune(p, S, F, tries=6, seed=0):   # remove held values (and then whatever else becomes useless)
    S = set(S) - set(p.starts); T = closed(p, S); assert follows(p, S, T); best = S; R = random.Random(seed); tg = set(p.targets)
    for _ in range(tries):
        Q = set(S); c = [v for v in Q if v not in tg]; R.shuffle(c); c.sort(key=lambda v: v not in F)
        for _ in range(2):
            for v in c:
                if v in Q and follows(p, Q - {v}, T): Q.discard(v)
        if len(Q) < len(best): best = Q
    return best
def engine(p, S, tag, secs, shi, opt, seed, rep):
    t = W / tag; f = {e: Path(f'{t}.{e}') for e in ('csv', 'in', 'sets', 'best', 'cfg', 'jobs', 'out', 'txt')}; f['sets'].unlink(missing_ok=True); f['out'].unlink(missing_ok=True)
    with f['csv'].open('w', newline='') as h: w = csv.writer(h); w.writerow(['id', 'starting_values', 'targets', 'value_limit', 'registers']); w.writerow([p.id, json.dumps(list(p.starts)), json.dumps([int(x) for x in p.targets]), p.limit, 48])
    f['in'].write_text(' '.join(map(str, sorted(S)))); f['best'].write_text('id,program\n'); f['cfg'].write_text(f'q8 deep=1 h=1 M=200 shi={shi} slo=0.08 shr=0.03 plan=7 k=2 {opt}\n'); f['jobs'].write_text(f'J {p.id} {secs} {seed} 1\n/ 0 0 47\n')
    r = subprocess.run(['bin/gcset', '--puzzles', str(f['csv']), '--best', str(f['best']), '--jobs', str(f['jobs']), '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--repair', str(rep), '--rb', '0.5', '--cpu', '1', '--cfg', str(f['cfg']), '--out', str(f['out'])], capture_output=True, text=True, timeout=secs * 3 + 900, env={**os.environ, 'GC_INSET': str(f['in']), 'GC_OUTSET': str(f['sets'])}); f['txt'].write_text(r.stdout + r.stderr)
    sets = [set(map(int, l.split())) for l in f['sets'].read_text().split('\n') if l] if f['sets'].exists() else []; L = f['out'].read_text().split('\n') if f['out'].exists() else []; g = None
    if L and L[0].startswith('R '): g = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    if not sets: print('NO SETS', tag, r.stdout[-300:], r.stderr[-200:], flush=True)
    return sets, g if g and is_valid(p, g) else None
def neutral(k, arm, say=False):
    p = P[k]; F = held(k, arm); used = 0; S = set(); T = list(sorted(p.targets)); have = []; todo = T + F
    while todo:
        S, left = add(S, todo, p, 480); n = len(todo) - len(left); assert n > 0, (k, arm, len(S)); have += todo[:n]; todo = left; q = Puzzle(k, p.starts, tuple(sorted(set(have) | {have[0]})), p.limit, 48); a = len(S)
        if not todo: break
        s, _ = engine(q, S, f'{k}_{arm}_pre', STEP, 3, 'n=2 seg=8', SEED, 1); used += STEP; S = min(s, key=len)
        if say: print(k, arm, 'values', a, '->', len(S), 'placed', len(have), 'left', len(todo), flush=True)
    if say: print(k, arm, 'final start', len(S), 'held', len(F), 'time', used)
    return S, F, used
def one(j):
    k, arm = j; p = P[k]; b = len(B[k])
    if arm == 'C': S, F, used = set(values_of(p, B[k])), [], 0
    else: S, F, used = neutral(k, arm)
    q = Puzzle(k, p.starts, tuple(sorted(set(p.targets) | set(F))), p.limit, 48); sets, g = engine(q, S, f'{k}_{arm}', SECS - used, 5 if arm == 'C' else 20, 'n=8 seg=24', SEED, 60)
    cut = sorted((prune(p, s, set(F)) for s in sets), key=len); best = cut[0]; bank = set(helpers(k)); other = bank - set(F); vs = set(values_of(p, g)) if g else None
    json.dump(dict(k=k, arm=arm, held=F, sets=[sorted(s) for s in cut], prog=g), open(W / f'{k}_{arm}.json', 'w'))
    d = dict(k=k, arm=arm, bank=b, helpers=len(bank), held=len(F), start=len(S), prep=used, secs=SECS, seed=SEED, sets=[len(s) for s in cut], back=[len(s & other) for s in cut], kept_held=len(best & set(F)), proglen=len(g) if g else None, progcut=len(prune(p, vs, set(F))) if g else None)
    with lock: print(d, flush=True); LOG.open('a').write(json.dumps(d) + '\n')
def show():
    G = collections.defaultdict(list)
    for r in map(json.loads, LOG.open()): x = r['sets'][0] - r['bank']; G[r['arm']].append(x); o = r['helpers'] - r['held']; print(r['k'][-4:], r['arm'], 'bank', r['bank'], 'held', r['held'], 'best set %+d' % x, 'copies', [y - r['bank'] for y in r['sets']], 'program cut', r['progcut'] and r['progcut'] - r['bank'], f"not held that came back {r['back'][0]} of {o} ({r['back'][0] / o:.0%})")
    for a, x in sorted(G.items()): print(a, len(x), f'mean {st.mean(x):+.2f}', 'below', sum(y < 0 for y in x), 'equal', sum(y == 0 for y in x))
if sys.argv[1] == 'prep': neutral('scored_' + sys.argv[2], sys.argv[3], True)
elif sys.argv[1] == 'run':
    D = {(r['k'], r['arm']) for r in map(json.loads, LOG.open())} if LOG.exists() else set()
    with ThreadPoolExecutor(4) as e: list(e.map(one, [(k, a) for k in KS for a in ('H25', 'H50', 'C') if (k, a) not in D])); show()
elif sys.argv[1] == 'show': show()
