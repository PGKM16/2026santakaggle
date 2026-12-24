"""P29 bench report. usage: python experiments/bench_report.py NAME [BASE_ARM=base] [--exclude 0003,0129,...]
--exclude: puzzles a move was screened on; the decision uses the report WITHOUT them (with them only for reference).
Reads runs/gc_runs.jsonl (written by gc_arms.py --bench data/bench.csv). Differences are paired (same puzzle, start, seed)
and given in % of the frozen reference length `ref` of data/bench.csv; + = worse than the base arm.
set  = size of the final value set (every run, ignores registers); prog = program length, pairs where both arms placed.
Noise: within-puzzle SD of the base arm over seeds; MDE = smallest true mean difference found with 80 % power at 5 %
(two-sided) by n pairs = 2.8 * sd(paired differences) / sqrt(n).
Machine speed: mean engine adds per run and arm. Protocol for a new arm: run it together with "base2=" (plain engine again, a
few puzzles) in the same call; base2 vs base shows whether the machine still runs at the speed of the stored baseline."""
import csv, json, sys, math, statistics as st, collections
ex = set()
if '--exclude' in sys.argv:
    i = sys.argv.index('--exclude'); ex = {x if x.startswith('scored_') else 'scored_' + x for x in sys.argv[i + 1].split(',')}; del sys.argv[i:i + 2]
name = sys.argv[1]; base = sys.argv[2] if len(sys.argv) > 2 else 'base'
BEN = {r['id']: r for r in csv.DictReader(open('data/bench.csv')) if r['id'] not in ex}
if ex: print('excluded (screened on):', ' '.join(sorted(ex)))
D = collections.defaultdict(dict)
for l in open('runs/gc_runs.jsonl'):
    r = json.loads(l)
    if r['name'] == name and r['k'] in BEN: D[r['k'], r['s'], r['seed']][r['arm']] = r
ref = lambda k: int(BEN[k]['ref'])
pc = lambda k, v: 100 * v / ref(k)
def fmt(v):
    if len(v) < 2: return f'n {len(v)}'
    m, se = st.mean(v), st.stdev(v) / len(v) ** .5
    return f'{m:+.2f} (se {se:.2f}, n {len(v)}, better/equal/worse {sum(x < 0 for x in v)}/{sum(x == 0 for x in v)}/{sum(x > 0 for x in v)})'
arms = list(dict.fromkeys(a for d in D.values() for a in d))
print(f'{name}: {len({k for k, _, _ in D})} puzzles, {len(D)} (puzzle, start, seed) cells, arms {arms}')
# base noise
for what, f in (('set', lambda r: r['set']), ('prog', lambda r: r['len'] if r['placed'] else None)):
    sds, ex = [], []
    for k in BEN:
        v = [pc(k, f(d[base])) for (kk, _, _), d in D.items() if kk == k and base in d and f(d[base]) is not None]
        ex += [x - 100 for x in v]
        if len(v) >= 2: sds.append(st.stdev(v))
    if sds:
        sw = math.sqrt(st.mean(s * s for s in sds)); n = len(ex)
        print(f'base {what}: excess over ref {st.mean(ex):+.2f} %, within-puzzle SD over seeds {sw:.2f} pp -> '
              f'expected MDE for {n} pairs ~ {2.8 * math.sqrt(2) * sw / math.sqrt(n):.2f} pp (no shared noise assumed)')
for a in arms:
    v = [d[a]['adds'] for d in D.values() if a in d and d[a].get('adds')]
    if v: print(f'adds per run, {a}: {st.mean(v):,.0f} (n {len(v)})')
unpl = sum(not d[base]['placed'] for d in D.values() if base in d)
print(f'base runs without a 48-register program: {unpl}')
for a in arms:
    if a == base: continue
    R = [(k, d[a], d[base]) for (k, _, _), d in D.items() if a in d and base in d]
    if not R: continue
    if all(x.get('adds') is None and x['set'] == x['len'] for _, x, _ in R): print(f'\n({a}: not a gcg variant, no set size: judge by prog)')
    ds = [pc(k, x['set'] - y['set']) for k, x, y in R]; dp = [pc(k, x['len'] - y['len']) for k, x, y in R if x['placed'] and y['placed']]
    mde = 2.8 * st.stdev(ds) / len(ds) ** .5 if len(ds) > 1 else float('nan')
    print(f'\n{a} vs {base}:  set {fmt(ds)}  MDE {mde:.2f} pp\n{"":{len(a) + 6}}prog {fmt(dp)}  unplaced {sum(not x["placed"] for _, x, _ in R)}')
    for fam, src in (('independent', 'fleongg'), ('independent', 'horner'), ('mixed', 'fleongg'), ('structured', 'fleongg')):
        v = [pc(k, x['set'] - y['set']) for k, x, y in R if BEN[k]['family'] == fam and BEN[k].get('start', 'fleongg') == src]
        if v: print(f'    {fam:12s} {src:8s} set {fmt(v)}')
    nb = [(k, x['len']) for k, x, _ in R if x['placed'] and x['len'] < ref(k)]
    if nb: print('    shorter than ref:', nb)
