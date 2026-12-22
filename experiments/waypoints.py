"""Exp 24: waypoints. Do independent slow-cooling runs agree on intermediate values, and does locking them help?
Phase 1: SEEDS runs per puzzle from a rough non-public start (fleongg starts.csv). Waypoint = non-target value present in
>= 2/3 of the runs. Compared with the best known program (never shown to the search).
Phase 2: reheat the best phase-1 program, equal time, new seeds: free | way (waypoints locked as extra targets) |
rand (same number of random other values of that program locked). Final length after unlocking and pruning.
Needs bin/gcg: g++ -O3 -march=x86-64-v4 -std=c++20 -pthread ENGINE_DIR/engine/gcg.cpp -o bin/gcg (dataset fleongg/santa-2026-slow-cooling-engine-and-programs)
usage: python experiments/waypoints.py ENGINE_DIR id,id,... [SECS=8] [SEEDS=6] [SEEDS2=3]"""
import sys, csv, json, random, subprocess, collections, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes, is_valid
E, ids = sys.argv[1], sys.argv[2].split(','); SECS, N1, N2 = (list(map(int, sys.argv[3:])) + [8, 6, 3][len(sys.argv) - 3:])
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); csv.field_size_limit(1 << 30)
R0 = {}
for r in csv.DictReader(open(E + '/starts.csv')):
    g = json.loads(r['program'])
    if r['id'] in ids and is_valid(P[r['id']], g): R0.setdefault(r['id'], g)
vals = lambda k, g: set(needed_recipes(P[k], recipes_of(P[k], g)))      # values in the cones of the real targets

def run(jobs, tag):                                                      # name -> (puzzle, seed, program, locked)
    with open(f'runs/{tag}.puz', 'w') as f, open(f'runs/{tag}.jobs', 'w') as h:
        f.write('id,starting_values,targets,value_limit,registers\n')
        for n, (k, s, g, lock) in jobs.items():
            p = P[k]; f.write(f'{n},"{json.dumps(p.starts)}","{json.dumps(list(p.targets) + sorted(lock))}",{p.limit},48\n')
            h.write(f'J {n} {SECS} {s} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    out = Path(f'runs/{tag}.out'); out.unlink(missing_ok=True)
    q = subprocess.run(['bin/gcg', '--puzzles', f'runs/{tag}.puz', '--best', 'data/best.csv', '--jobs', f'runs/{tag}.jobs', '--threads', '4', '--secs', str(SECS),
                        '--cyc', str(SECS), '--repair', '2', '--rb', '0.5', '--cfg', E + '/engine/anneal.cfg', '--out', str(out)], capture_output=True, text=True)
    L = out.read_text().split('\n'); res = {}
    for i, l in enumerate(L):
        if l.startswith('R '):
            _, n, _, m = l.split(); g = [[a, int(b), int(c), int(d)] for a, b, c, d in map(str.split, L[i + 1:i + 1 + int(m)])]
            if is_valid(P[jobs[n][0]], g): res[n] = g
    if len(res) < len(jobs): print('missing/invalid results:', len(jobs) - len(res), q.stderr[-200:])
    return res

ids = [k for k in ids if k in R0]
r1 = run({f'{k}_s{s}': (k, s, R0[k], ()) for k in ids for s in range(1, N1 + 1)}, 'way1')
jobs2 = {}; rng = random.Random(5)
print('puzzle | best known, start, phase-1 lengths | mids per run | waypoints (new vs start) | in best known: waypoints / once-only values / start values')
for k in ids:
    V = [(len(g), g, vals(k, g) - set(P[k].targets)) for n, g in r1.items() if n.startswith(k)]
    if len(V) < N1: print(k, 'incomplete'); continue
    cnt = collections.Counter(v for *_, s in V for v in s); W = {v for v, c in cnt.items() if c >= 2 * N1 / 3}
    ref = vals(k, B[k]) - set(P[k].targets); s0 = vals(k, R0[k]) - set(P[k].targets); once = {v for v, c in cnt.items() if c == 1}
    sh = lambda A: f'{len(A & ref)}/{len(A)}'
    big = {v for v in W if v >= 1 << 14}
    print(f"{k} | {len(B[k])} {len(R0[k])} {sorted(x[0] for x in V)} | {st.mean(len(x[2]) for x in V):.0f} | {len(W)} ({len(W - s0)}) | {sh(W)}, >14 bit {sh(big)} / {sh(once)} / {sh(s0)}", flush=True)
    _, g, m = min(V, key=lambda x: x[0]); way = W & m; rest = sorted(m - way); rnd = set(rng.sample(rest, min(len(way), len(rest))))
    for s in range(N2):
        for a, lock in (('free', ()), ('way', way), ('rand', rnd)): jobs2[f'{k}_{a}{s}'] = (k, 100 + s, g, lock)
if not N2: sys.exit()
r2 = run(jobs2, 'way2'); D = collections.defaultdict(list)
print('phase 2: final length after unlocking (mean / best) and best known')
for k in ids:
    o = {}
    for a in ('free', 'way', 'rand'):
        L = [len(vals(k, r2[n])) for n in jobs2 if n.startswith(f'{k}_{a}') and n in r2]
        if L: o[a] = L
    if len(o) < 3: continue
    print(k, 'ref', len(B[k]), 'from', len(jobs2[f'{k}_free0'][2]), {a: (round(st.mean(L), 1), min(L)) for a, L in o.items()}, 'locked', len(jobs2[f'{k}_way0'][3]), len(jobs2[f'{k}_rand0'][3]))
    for a in ('way', 'rand'): D[a].append(100 * (st.mean(o[a]) - st.mean(o['free'])) / len(B[k]))
for a, d in D.items(): print(f'{a} - free: {st.mean(d):+.2f} % of length (se {st.stdev(d) / len(d) ** .5:.2f}, n {len(d)})')
