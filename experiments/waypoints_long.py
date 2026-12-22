"""Exp 25: long waypoint test. 3 separately built starts per puzzle (pairwise overlap <= 10 %), SEEDS slow-cooling runs from
each. A waypoint is a non-target value found from >= 2 DIFFERENT starts and absent from all start programs, so it cannot be
a leftover. Best known programs are only used for the comparison at the end.
usage: python experiments/waypoints_long.py run|show ENGINE_DIR [SECS=600] [SEEDS=2]"""
import sys, csv, json, itertools, subprocess, collections, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes, is_valid
IDS = ['scored_0174', 'scored_0549', 'scored_0076', 'scored_0576']
mode, E = sys.argv[1:3]; SECS, SEEDS = (list(map(int, sys.argv[3:])) + [600, 2][len(sys.argv) - 3:])
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); csv.field_size_limit(1 << 30)
S = collections.defaultdict(list)
for r in csv.DictReader(open(E + '/starts.csv')):
    if r['id'] in IDS and is_valid(P[r['id']], json.loads(r['program'])): S[r['id']].append(json.loads(r['program']))
V = lambda k, g: set(needed_recipes(P[k], recipes_of(P[k], g))) - set(P[k].targets)
T = f'runs/waylong_{SECS}'; Path(T + '_ck').mkdir(parents=True, exist_ok=True)
jobs = {f'{k}_a{a}s{s}': (k, a, s) for s in range(SEEDS) for a in range(3) for k in IDS}
if mode == 'run':
    with open(T + '.puz', 'w') as f, open(T + '.jobs', 'w') as h:
        f.write('id,starting_values,targets,value_limit,registers\n')
        for n, (k, a, s) in jobs.items():
            p, g = P[k], S[k][a]
            f.write(f'{n},"{json.dumps(p.starts)}","{json.dumps(p.targets)}",{p.limit},48\n')
            h.write(f'J {n} {SECS} {10 * a + s + 1} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    Path(T + '.out').unlink(missing_ok=True)
    subprocess.run(['bin/gcg', '--puzzles', T + '.puz', '--best', 'data/best.csv', '--jobs', T + '.jobs', '--threads', '4', '--secs', str(SECS), '--cyc', str(SECS),
                    '--repair', str(max(2, SECS // 20)), '--rb', '0.5', '--cfg', E + '/engine/anneal.cfg', '--ckdir', T + '_ck', '--out', T + '.out'], stdout=open(T + '.log', 'w'), stderr=subprocess.STDOUT)
L = Path(T + '.out').read_text().split('\n'); R = {}
for i, l in enumerate(L):
    if l.startswith('R '):
        _, n, _, m = l.split(); g = [[o, int(b), int(c), int(d)] for o, b, c, d in map(str.split, L[i + 1:i + 1 + int(m)])]
        if n in jobs and is_valid(P[jobs[n][0]], g): R[n] = g
print(f'{len(R)}/{len(jobs)} runs valid')
for k in IDS:
    rs = [(jobs[n][1], len(g), V(k, g)) for n, g in R.items() if jobs[n][0] == k]
    if len({a for a, *_ in rs}) < 2: continue
    ref = V(k, B[k]); s0 = set().union(*(V(k, g) for g in S[k])); by = collections.defaultdict(set)
    for a, _, v in rs:
        for x in v - s0: by[x].add(a)
    W = {x for x, a in by.items() if len(a) >= 2}; one = set(by) - W; big = lambda A: {x for x in A if x >= 1 << 14}
    diff = [len(x[2] & y[2]) / min(len(x[2]), len(y[2])) for x, y in itertools.combinations(rs, 2) if x[0] != y[0]]
    same = [len(x[2] & y[2]) / min(len(x[2]), len(y[2])) for x, y in itertools.combinations(rs, 2) if x[0] == y[0]]
    sh = lambda A: f'{len(A & ref)}/{len(A)}'
    print(f"{k} best known {len(B[k])} starts {[len(g) for g in S[k]]} runs {[(f'a{a}', n) for a, n, _ in rs]}\n"
          f"   overlap: different starts {st.mean(diff):.2f} (max {max(diff):.2f})" + (f", same start {st.mean(same):.2f}" if same else '') +
          f"; kept from own start {st.mean(len(v & V(k, S[k][a])) / len(v) for a, _, v in rs):.2f}; overlap with best known {[round(len(v & ref) / len(v), 2) for _, _, v in rs]}\n"
          f"   in best known: waypoints {sh(W)} (>14 bit {sh(big(W))}), from one start only {sh(one)} (>14 bit {sh(big(one))})")
