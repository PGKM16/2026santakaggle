"""Room test for structured and mixed puzzles: four of each, cut to 10 targets, neutral start, unchanged q8. Same method as experiments/bench_cuts.py (adoring-maxwell), which covers independent puzzles.
Which puzzles: fixed random draw among those with 24+ targets and largest target of 11-13 digits (structured) or main decade 10^11 (mixed).
Which targets (IDX = positions in the sorted target list; no puzzle data in this file):
  structured: the 10 targets that share most helpers in the bank program of 26 Dec (greedy, from every first target), so the pattern stays in the cut.
  mixed: random draw, share of special targets (outside the main decade) as in the full puzzle.
data/room_bank_cuts.jsonl: the bank program of 26 Dec cut down to the same 10 targets (dead code removed) = a known length, not an optimum.
files: write cuts and starts to runs/room/ and check md5.   run: PYTHONPATH=. python3 experiments/bench_room.py run --exe bin/gcpop --name plain [--opt "g=0.3"] [--seeds 1-16] [--secs 150] [--jobs 4]
show: every arm of runs/room/log.jsonl by puzzle and against data/room_baseline.jsonl (150 s, seeds 1-16).
--size 20 (exp M22): the four structured puzzles cut to 20 targets (data/room20_cuts.jsonl, made by experiments/room20_make.py), log runs/room20/log.jsonl, baseline data/room20_baseline.jsonl.
--size 20r / full (exp M23): the same four with 20 targets by random draw / all targets (made by experiments/room_full_make.py), logs runs/room20r, runs/roomfull."""
import argparse, collections, csv, hashlib, json, statistics as st, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, is_valid
IDX = {'scored_0801': [0, 1, 2, 3, 4, 5, 6, 7, 8, 9], 'scored_0732': [2, 3, 4, 5, 7, 12, 13, 14, 16, 20], 'scored_0767': [1, 7, 8, 10, 11, 12, 14, 15, 16, 24], 'scored_0144': [0, 1, 2, 3, 4, 6, 8, 10, 21, 30], 'scored_0861': [4, 6, 7, 9, 15, 17, 18, 22, 23, 27], 'scored_0934': [1, 2, 3, 8, 11, 16, 17, 22, 23, 24], 'scored_0782': [4, 7, 10, 12, 14, 17, 18, 22, 24, 28], 'scored_0201': [5, 6, 7, 8, 12, 14, 16, 19, 24, 27]}   # IDX
MD5 = {'scored_0801': ['7001be7787ea', 'ef435dc92965'], 'scored_0732': ['778725628dde', 'ef9fbfbe0c01'], 'scored_0767': ['649e5bbf8142', '083437d4fd09'], 'scored_0144': ['f0a5c1742518', '3ccf99388cd2'], 'scored_0861': ['1f9000d0651b', '6d21658095bb'], 'scored_0934': ['abe46b395b4e', '9e1a332c5d1f'], 'scored_0782': ['f0616cfaa648', 'a5285d4dd0d0'], 'scored_0201': ['694466862f19', '8c781383d60a']}   # MD5: first 12 digits of puzzle file, start program
MD5_X = {'20': {'scored_0801': ['7ca1af8e88c1', '528081a2212d'], 'scored_0732': ['df89dd601e7c', '4f6e525474e2'], 'scored_0767': ['3f8bcd22fee4', '0d6b37ef8f39'], 'scored_0144': ['0ba5ca1ff4b8', 'fc316502ced9']}, '20r': {'scored_0801': ['7ee7177c71df', 'c9e0b1abc34a'], 'scored_0732': ['e888565df1b6', '626425cadadd'], 'scored_0767': ['e750e5a739fb', '3bd5747e7067'], 'scored_0144': ['5fa6a12c2f84', '30b04e8a7822']}, 'full': {'scored_0801': ['cfb5acb80cef', '67c28bd08e64'], 'scored_0732': ['066d66a1390a', '1cfe7829bd23'], 'scored_0767': ['299cab801e2a', 'fc284abc0404'], 'scored_0144': ['5cf5f0a842ec', '0d47129b74cd']}}   # MD5_X
FAM = {k: 'structured' if i < 4 else 'mixed' for i, k in enumerate(IDX)}
q = argparse.ArgumentParser(); q.add_argument('cmd', choices=['files', 'run', 'show']); q.add_argument('--exe', default='bin/gcpop'); q.add_argument('--name', default='plain'); q.add_argument('--opt', default=''); q.add_argument('--seeds', default='1-16'); q.add_argument('--secs', type=int, default=150); q.add_argument('--jobs', type=int, default=4); q.add_argument('--ks', default=''); q.add_argument('--size', choices=['10', '20', '20r', 'full'], default='10'); a = q.parse_args()
CUTS = Path('data/room_bank_cuts.jsonl' if a.size == '10' else f'data/room{a.size}_cuts.jsonl')
if a.size != '10': IDX = {r['k']: r['idx'] for r in map(json.loads, CUTS.open())}; MD5 = MD5_X.get(a.size)
P = load_puzzles('data/puzzles.csv'); W = Path('runs/room' if a.size == '10' else f'runs/room{a.size}'); W.mkdir(parents=True, exist_ok=True); LOG = W / 'log.jsonl'; BASE = Path('data/room_baseline.jsonl' if a.size == '10' else f'data/room{a.size}_baseline.jsonl'); lock = threading.Lock()
def cut(k): s = sorted(P[k].targets); return replace(P[k], id=f'{k}_{a.size}', targets=tuple(s[i] for i in IDX[k]))
def chain(p):   # neutral start: base-32 digits of every target, nothing from a known solution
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
KN = {r['k']: r['p'] for r in map(json.loads, CUTS.open())}; C = {}
for k in IDX:
    p = cut(k); g = chain(p); assert len(p.targets) == len(IDX[k]) and is_valid(p, g) and is_valid(p, KN[k]), k; f = W / f'{p.id}.csv'
    with f.open('w', newline='') as h: w = csv.writer(h); w.writerow(['id', 'starting_values', 'targets', 'value_limit', 'registers']); w.writerow([p.id, json.dumps(list(p.starts)), json.dumps(list(p.targets)), p.limit, 48])
    (W / f'{p.id}.start').write_text(''.join('%s %d %d %d\n' % tuple(x) for x in g)); C[k] = p, g
    m = [hashlib.md5((W / f'{p.id}{e}').read_bytes()).hexdigest()[:12] for e in ('.csv', '.start')]
    if MD5: assert m == MD5[k], (k, m)
    if a.cmd == 'files': print(repr(k), ':', m, ',', '# start', len(g), 'bank cut', len(KN[k]))
def run(j):
    k, z = j; p, g = C[k]; t = W / f'{p.id}_{a.name}_{a.secs}_{z}'
    Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.out').unlink(missing_ok=True); Path(f'{t}.cfg').write_text(f'q8 deep=1 h=1 M=200 shi=20 slo=0.08 shr=0.03 plan=7 n=8 seg=24 k=2 {a.opt}\n')
    Path(f'{t}.jobs').write_text(f'J {p.id} {a.secs} {z} {len(g)}\n' + (W / f'{p.id}.start').read_text())
    r = subprocess.run([a.exe if '/' in a.exe else './' + a.exe, '--puzzles', str(W / f'{p.id}.csv'), '--best', f'{t}.best', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(a.secs), '--cyc', str(a.secs), '--repair', str(max(3, a.secs // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True)
    Path(f'{t}.log').write_text(r.stdout)
    L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []; h = None
    if L and L[0].startswith('R '): h = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    e = [[int(x.split('/')[0]) for x in l.split('len')[1].split()] for l in r.stdout.split('\n') if 'POP s' in l]; ok = bool(h) and is_valid(p, h)
    d = dict(k=k, name=a.name, opt=a.opt, secs=a.secs, seed=z, set=min(e[-1]) if e else None, len=len(h) if ok else None, low=[min(x) for x in e], prog=h if ok else None, err=r.stderr[-200:])
    with lock: print(k, a.name, z, 'set', d['set'], 'program', d['len'], d['err'], flush=True); LOG.open('a').write(json.dumps(d) + '\n')
if a.cmd == 'run':
    lo, hi = (a.seeds.split('-') * 2)[:2]; D = {(r['k'], r['name'], r['opt'], r['secs'], r['seed']) for r in map(json.loads, LOG.open())} if LOG.exists() else set()
    with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(run, [(k, z) for z in range(int(lo), int(hi) + 1) for k in C if (not a.ks or k[-4:] in a.ks.split(',')) and (k, a.name, a.opt, a.secs, z) not in D]))
if a.cmd != 'files':
    best = lambda r: min(x for x in (r['set'], r['len']) if x)   # the final repair sometimes shortens the set by 1
    A = collections.defaultdict(lambda: collections.defaultdict(list)); B = collections.defaultdict(list)
    for r in map(json.loads, LOG.open()) if LOG.exists() else []:
        if r['set'] or r['len']: A[r['name'], r['opt'], r['secs']][r['k']].append(best(r))
    for r in map(json.loads, BASE.open()) if BASE.exists() else []: B[r['k']].append(best(r))
    for n, G in A.items():
        print(n)
        for k, v in G.items():
            b = min(v); c = v.count(b); print(f'  {FAM[k]:10} {k[-4:]} runs {len(v)} best {b} mean {st.mean(v):.1f} worst {max(v)} at best {c}', 'floor-like' if c >= 3 else 'room-like' if c <= 1 else 'between', '| bank cut', len(KN[k]), 'engine shorter by', len(KN[k]) - b, f'| against baseline {st.mean(v) - st.mean(B[k]):+.2f}' if B[k] else '')
