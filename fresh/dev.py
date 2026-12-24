#!/usr/bin/env python3
"""dev.py SECS "NAME:args" ... : every arm on every development puzzle (4 at once), paired % over the bank.
Env: SEEDS=1,2  BIN per arm with bin=PATH as first token."""
import sys, json, subprocess, os, csv, shutil, tempfile, statistics as st
from concurrent.futures import ThreadPoolExecutor
W = os.environ.get('W', '/tmp/claude-0/s/086037040741/scratchpad/w'); H = os.path.dirname(os.path.abspath(__file__))
ids = open(W + '/' + os.environ.get('LIST', 'dev2.txt')).read().split(); secs = sys.argv[1]; seeds = os.environ.get('SEEDS', '1').split(',')
arms = [a.split(':', 1) for a in sys.argv[2:]]
csv.field_size_limit(1 << 30); PZ = {r['id']: (json.loads(r['starting_values']), json.loads(r['targets']), int(r['value_limit'])) for r in csv.DictReader(open(W + '/puzzles.csv'))}
TMP = tempfile.mkdtemp(dir=W); shutil.copy(H + '/triad', TMP + '/triad')  # snapshot: rebuilding during a run is safe
def valid(i, g):  # independent referee
    s, t, L = PZ[i]; r = dict(enumerate(s)); seen = set(s)
    for o, a, b, d in g:
        x, y = r[a], r[b]
        if o == '/' and x % y: return False
        v = {'+': x + y, '-': x - y, '*': x * y, '/': x // y}[o]
        if not 0 < v <= L or not 0 <= d < 48: return False
        r[d] = v; seen.add(v)
    return set(t) <= seen
bank = {i: len(json.load(open(f'{W}/bank_{i}.json'))) for i in ids}
def run(j):
    n, a, i, s = j; a = a.split(); b = TMP + '/triad'; out = f'{TMP}/{n}_{i}_{s}.json'
    if a and a[0].startswith('bin='): b = a.pop(0)[4:]
    f, sec = f'{W}/ds_{i}.json', secs
    while a and '=' in a[0]:  # per-arm start=PATTERN with {i} {s}, secs=N
        k, v = a.pop(0).split('=', 1); f, sec = (v.format(i=i, s=s), sec) if k == 'start' else (f, v)
    p = subprocess.run([b, '--puzzles', W + '/puzzles.csv', '--id', i, '--start', f, '--secs', sec, '--seed', s, '--out', out, *a], capture_output=True, text=True)
    try: d = json.loads(p.stdout.strip().split('\n')[-1])
    except Exception: print('FAIL', n, i, p.stderr[-200:]); return None
    if d['len']:
        g = json.load(open(out))
        if len(g) != d['len'] or not valid(i, g): print('INVALID PROGRAM', n, i); return None
    return n, i, s, d['len'], d['set'], d['start']
jobs = [(n, a, i, s) for s in seeds for i in ids for n, a in arms]
with ThreadPoolExecutor(4) as ex: R = [r for r in ex.map(run, jobs) if r]
T = {(r[0], r[1], r[2]): r for r in R}; pc = lambda x, i: 100 * (x / bank[i] - 1)
base = arms[0][0]
for n, a in arms:
    r = [x for x in R if x[0] == n]
    both = [(pc(x[4], x[1]) - pc(T[base, x[1], x[2]][4], x[1])) for x in r if (base, x[1], x[2]) in T]
    se = st.stdev(both) / len(both) ** .5 if len(both) > 1 else 0
    L = [pc(x[3], x[1]) for x in r if x[3]]
    print(f"{n:14s} set {st.mean(pc(x[4],x[1]) for x in r):+6.2f}%  prog {st.mean(L) if L else 0:+6.2f}% (none {sum(not x[3] for x in r)})  diff {st.mean(both) if both else 0:+.2f} se {se:.2f} | {a}", flush=True)
if os.environ.get('V'):
    for i in ids: print(i, bank[i], *(f"{n}:{T[n,i,seeds[0]][4]}" for n, _ in arms if (n, i, seeds[0]) in T), 'start', T[base, i, seeds[0]][5])
if os.environ.get('KEEP'): os.makedirs(os.environ['KEEP'], exist_ok=True); [shutil.copy(f'{TMP}/{f}', os.environ['KEEP']) for f in os.listdir(TMP) if f.endswith('.json')]
shutil.rmtree(TMP)
