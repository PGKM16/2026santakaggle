"""Test bench for new search moves on independent puzzles: four 12-digit puzzles cut to 10 targets (docs/INDEPENDENT_DESIGN.md, part 3 B).
Needs only data/puzzles.csv, santa/, data/roomtest_adoring.jsonl (baseline: 16 seeds of 150 s) and an engine binary with the gcpop command line.
files: write the cut puzzles and their start programs to runs/bench/ and check them against the md5 sums below.
run:   python3 experiments/bench_cuts.py run --exe bin/gcpop --name plain [--opt "g=0.3 wsel=1"] [--seeds 31-46] [--secs 150] [--jobs 4]
show:  every arm in runs/bench/log.jsonl against the baseline (150 s arms only are comparable)."""
import argparse, collections, csv, hashlib, json, random, statistics as st, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, is_valid
KNOWN = {'scored_0281': 63, 'scored_0318': 63, 'scored_0481': 64, 'scored_0765': 67}   # shortest valid programs, 26 Dec 03:29 UTC (runs of 1500 s; before that 65 64 67 70)
MD5 = {'scored_0281': ['77c7d8dfbab0', 'c2a681ca2b54'], 'scored_0318': ['e4bb78675e29', 'd59d5885576d'], 'scored_0481': ['83834f4ff43f', '013c790f97e6'], 'scored_0765': ['4643c83e0b85', 'a137c9c24f7f']}   # first 12 digits: puzzle file, start program
q = argparse.ArgumentParser(); q.add_argument('cmd', choices=['files', 'run', 'show']); q.add_argument('--exe', default='bin/gcpop'); q.add_argument('--name', default='plain'); q.add_argument('--opt', default=''); q.add_argument('--seeds', default='31-46'); q.add_argument('--secs', type=int, default=150); q.add_argument('--jobs', type=int, default=4); a = q.parse_args()
P = load_puzzles('data/puzzles.csv'); W = Path('runs/bench'); W.mkdir(parents=True, exist_ok=True); LOG = W / 'log.jsonl'; lock = threading.Lock()
def cut(k, K=10): T = list(P[k].targets); random.Random(k).shuffle(T); return replace(P[k], id=f'{k}_{K}', targets=tuple(sorted(T[:K])))
def chain(p):   # neutral start as in bridge_size.py: base-32 digits of every target, nothing from a known solution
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
C = {}
for k in KNOWN:
    p = cut(k); g = chain(p); assert is_valid(p, g), k; f = W / f'{p.id}.csv'
    with f.open('w', newline='') as h: w = csv.writer(h); w.writerow(['id', 'starting_values', 'targets', 'value_limit', 'registers']); w.writerow([p.id, json.dumps(list(p.starts)), json.dumps(list(p.targets)), p.limit, 48])
    (W / f'{p.id}.start').write_text(''.join('%s %d %d %d\n' % tuple(x) for x in g)); C[k] = p, g
    m = [hashlib.md5((W / f'{p.id}{e}').read_bytes()).hexdigest()[:12] for e in ('.csv', '.start')]
    if MD5: assert m == MD5[k], (k, m)
    if a.cmd == 'files': print(repr(k), ':', m, ',')
def run(j):
    k, z = j; p, g = C[k]; t = W / f'{p.id}_{a.name}_{a.secs}_{z}'
    Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.out').unlink(missing_ok=True); Path(f'{t}.cfg').write_text(f'q8 deep=1 h=1 M=200 shi=20 slo=0.08 shr=0.03 plan=7 n=8 seg=24 k=2 {a.opt}\n')
    Path(f'{t}.jobs').write_text(f'J {p.id} {a.secs} {z} {len(g)}\n' + (W / f'{p.id}.start').read_text())
    r = subprocess.run([a.exe if '/' in a.exe else './' + a.exe, '--puzzles', str(W / f'{p.id}.csv'), '--best', f'{t}.best', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(a.secs), '--cyc', str(a.secs), '--repair', str(max(3, a.secs // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True)
    L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []; h = None
    if L and L[0].startswith('R '): h = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    e = [[int(x.split('/')[0]) for x in l.split('len')[1].split()] for l in r.stdout.split('\n') if 'POP s' in l]; ok = bool(h) and is_valid(p, h)
    d = dict(k=k, name=a.name, opt=a.opt, secs=a.secs, seed=z, set=min(e[-1]) if e else None, len=len(h) if ok else None, low=[min(x) for x in e], prog=h if ok else None, err=r.stderr[-200:])
    with lock: print(k, a.name, z, 'set', d['set'], 'program', d['len'], d['err'], flush=True); LOG.open('a').write(json.dumps(d) + '\n')
if a.cmd == 'run':
    lo, hi = (a.seeds.split('-') * 2)[:2]; D = {(r['k'], r['name'], r['opt'], r['secs'], r['seed']) for r in map(json.loads, LOG.open())} if LOG.exists() else set()
    with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(run, [(k, z) for z in range(int(lo), int(hi) + 1) for k in C if (k, a.name, a.opt, a.secs, z) not in D]))
if a.cmd != 'files':
    B = collections.defaultdict(list); A = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in map(json.loads, open('data/roomtest_adoring.jsonl')): B[r['k']].append(r['set'])
    for r in map(json.loads, LOG.open()) if LOG.exists() else []: 
        if r['set']: A[r['name'], r['opt'], r['secs']][r['k']].append(r['set'])
    print('baseline', {k[-4:]: (len(v), min(v), round(st.mean(v), 1)) for k, v in B.items()})
    for n, G in A.items():
        d = [st.mean(v) - st.mean(B[k]) for k, v in G.items()]; se = sum(st.variance(B[k]) / len(B[k]) + st.variance(B[k]) / len(v) for k, v in G.items()) ** .5 / len(G)
        print(n, {k[-4:]: (len(v), min(v), round(st.mean(v), 1)) for k, v in G.items()}, 'mean against baseline %+.2f (se %.2f)' % (st.mean(d), se), 'at or below the best known:', sum(x <= KNOWN[k] for k, v in G.items() for x in v))
