"""Exp M27, from small to large: can solutions of small target subsets lead a full 12-digit independent puzzle? This file: the cheap check before any engine change.
Four independent puzzles with 32 targets of 12 digits (fixed random draw, without the four of the 10-target bench). Per puzzle, on one core each: 12 subsets of 8 targets (3 random partitions into 4 blocks, so every
target is in 3 subsets), 80 s each = 960 s, against plain full runs of 960 s (seeds 1, 2); all from the neutral base-32 start, unchanged q8.
Score of a helper = number of targets whose cone holds it (subset runs: summed over the 12 runs / 3). Top N by score (ties: smaller value first). Reported: share of the top N that the bank program makes, all values and values >= 1000 only
(small numbers are common to any program). MARK, fixed before the runs: at N = 20, values >= 1000, subsets at least 10 points above the plain runs on average over the puzzles and higher on 3 of 4 = go on to arm B; otherwise stop.
usage: PYTHONPATH=. python3 experiments/small_to_large.py run [SCALE] | show     log runs/s2l/log.jsonl"""
import collections, csv, json, random, statistics as st, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from santa.core import *
P = load_puzzles('data/puzzles.csv'); F = {r['id']: r['family'] for r in csv.DictReader(open('runs/bounds.csv'))}; scale = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
W = Path('runs/s2l' if scale == 1 else 'runs/s2l_test'); W.mkdir(parents=True, exist_ok=True); LOG = W / 'log.jsonl'; lock = threading.Lock()
C = sorted(k for k in P if F[k] == 'independent' and len(P[k].targets) == 32 and len(str(max(P[k].targets))) == 12 and k[-4:] not in ('0281', '0318', '0481', '0765')); K = random.Random('small to large').sample(C, 4)
def subsets(k):
    o = []
    for j in range(3): s = list(range(32)); random.Random(f'{k} {j}').shuffle(s); o += [sorted(s[i:i + 8]) for i in range(0, 32, 8)]
    return o
def chain(p):   # neutral start as in experiments/bench_room.py
    s = len(p.starts); one = 47; o = [['/', 0, 0, one]]; reg = {1: one}; free = list(range(s, 47)) + list(range(s)); c = free.pop(0)
    for d in range(2, 33): reg[d] = free.pop(0); o.append(['+', reg[d - 1], one, reg[d]])
    for t in p.targets:
        h = []
        while t: h.append(t % 32); t //= 32
        x = reg[h[-1]]
        for d in h[-2::-1]:
            o.append(['*', x, reg[32], c]); x = c
            if d: o.append(['+', c, reg[d], c])
    return o
def run(j):
    k, what, idx, secs, seed = j; T = sorted(P[k].targets); p = replace(P[k], id=f'{k}_{what}', targets=tuple(T[i] for i in idx)); g = chain(p); assert is_valid(p, g); t = W / f'{p.id}_{seed}'
    with open(f'{t}.csv', 'w', newline='') as f: w = csv.writer(f); w.writerow(['id', 'starting_values', 'targets', 'value_limit', 'registers']); w.writerow([p.id, json.dumps(list(p.starts)), json.dumps(list(p.targets)), p.limit, 48])
    Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.out').unlink(missing_ok=True); Path(f'{t}.cfg').write_text('q8 deep=1 h=1 M=200 shi=20 slo=0.08 shr=0.03 plan=7 n=8 seg=24 k=2\n')
    Path(f'{t}.jobs').write_text(f'J {p.id} {secs} {seed} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    try: r = subprocess.run(['bin/gcpop', '--puzzles', f'{t}.csv', '--best', f'{t}.best', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--repair', str(max(3, int(secs) // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--cpu', '1', '--out', f'{t}.out'], capture_output=True, text=True, timeout=2 * secs + 900)   # after the cooling the engine may search long for an order that fits 48 registers
    except subprocess.TimeoutExpired: r = subprocess.CompletedProcess([], 1, '', 'timeout')
    L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []; h = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])] if L and L[0].startswith('R ') else None
    ok = bool(h) and is_valid(p, h); d = dict(k=k, what=what, idx=idx, secs=secs, seed=seed, len=len(h) if ok else None, prog=h if ok else None, err=r.stderr[-200:])
    with lock: print(k, what, seed, 'length', d['len'], d['err'], flush=True); LOG.open('a').write(json.dumps(d) + '\n')
def cones(p, g):   # helper -> number of targets (of p) whose cone holds it
    r = list(p.starts) + [None] * (48 - len(p.starts)); D = {}
    for o, i, j, d in g:
        v = apply_op(o, r[i], r[j])
        if v not in D and v not in p.starts: D[v] = r[i], r[j]
        r[d] = v
    c = collections.Counter()
    for t in p.targets:
        s = set(); q = [t]
        while q:
            v = q.pop()
            if v in D and v not in s: s.add(v); q += D[v]
        c.update(s)
    return c
def show():
    B = read_submission('data/best.csv'); R = [json.loads(l) for l in LOG.open()]; Z = collections.defaultdict(list); top = lambda c, n, lo: [v for v, _ in sorted(c.items(), key=lambda x: (-x[1], x[0])) if v >= lo][:n]
    for k in K:
        T = set(P[k].targets); S = [r for r in R if r['k'] == k and r['what'] != 'full']; U = [r for r in R if r['k'] == k and r['what'] == 'full']; b = set(cones(P[k], B[k])) - T; a = collections.Counter(); m = collections.Counter()
        assert all(r['prog'] for r in S + U), k
        for r in S:
            s = sorted(T); c = cones(replace(P[k], targets=tuple(s[i] for i in r['idx'])), r['prog']); [c.pop(t, None) for t in T]; a.update(c); m.update(c.keys())
        f = [cones(P[k], r['prog']) for r in U]; [[c.pop(t, None) for t in T] for c in f]
        print(k, 'bank', len(B[k]), 'plain', [r['len'] for r in U], 'subsets', [r['len'] for r in S], '| helpers in 2+ subset runs', sum(x > 1 for x in m.values()), 'of them >= 1000:', sum(m[v] > 1 for v in m if v >= 1000), 'in 3+:', sum(m[v] > 2 for v in m if v >= 1000))
        for lo in (0, 1000):
            for n in (10, 20, 40):
                x = len(set(top(a, n, lo)) & b) / n; y = [len(set(top(c, n, lo)) & b) / n for c in f]; Z[lo, n].append((x, st.mean(y))); print(f'   values >= {lo}, top {n}: in the bank: subsets {x:.0%} plain', ' '.join(f'{v:.0%}' for v in y), '| subsets top also in plain run 1:', f'{len(set(top(a, n, lo)) & set(f[0])) / n:.0%}', '| plain 2 top in plain 1:', f'{len(set(top(f[1], n, lo)) & set(f[0])) / n:.0%}' if len(f) > 1 else '')
    for q, v in Z.items(): print('mean, values >= %d, top %d: subsets %.1f %% plain %.1f %%, higher on %d of %d' % (*q, 100 * st.mean(x for x, _ in v), 100 * st.mean(y for _, y in v), sum(x > y for x, y in v), len(v)))
if sys.argv[1] == 'one': run((K[0], 's0', subsets(K[0])[0], 5, 1)); sys.exit()
if sys.argv[1] == 'run':
    D = {(r['k'], r['what'], r['seed']) for r in map(json.loads, LOG.open())} if LOG.exists() else set()
    J = [(k, 'full', list(range(32)), int(960 * scale), z) for z in (1, 2) for k in K] + [(k, f's{i}', x, int(80 * scale), 1) for i in range(12) for k in K for x in [subsets(k)[i]]]
    with ThreadPoolExecutor(4) as e: list(e.map(run, [j for j in J if (j[0], j[1], j[4]) not in D]))
show()
