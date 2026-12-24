"""Exp 43, step 2: grow the target set while cooling, against plain cooling of all K = 30 targets for the same 600 s (runs/bridge.jsonl).
Stages 10 -> 20 -> 30 targets (nested subsets of bridge_size.py), 60 / 180 / 360 s. Stage 1 cools from shi = 20; later stages start from
the previous solution plus neutral base-32 chains for the new targets and are reheated only to --his. Log: runs/bridge_grow.jsonl
usage: python experiments/bridge_grow.py run [--his 6,2,0.7] [--seeds 1,2] [--stages 10:60,20:180,30:360] [--limit S] | show"""
import argparse, csv, json, math, random, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, is_valid
from bounds.surrogate import thr
q = argparse.ArgumentParser(); q.add_argument('cmd', choices=['run', 'show']); q.add_argument('--his', default='6,2,0.7'); q.add_argument('--seeds', default='1,2'); q.add_argument('--stages', default='10:60,20:180,30:360'); q.add_argument('--ids', default='0281,0765,0318,0481'); q.add_argument('--jobs', type=int, default=4); q.add_argument('--limit', type=float, default=1e9); a = q.parse_args()
P = load_puzzles('data/puzzles.csv'); LOG = Path('runs/bridge_grow.jsonl'); W = Path('runs/grow_tmp'); W.mkdir(parents=True, exist_ok=True); T0 = time.time(); lock = threading.Lock()
ST = [tuple(map(int, x.split(':'))) for x in a.stages.split(',')]; TOT = sum(s for _, s in ST)
D = {(r['k'], r['hi'], r['seed'], r['stages']): r for r in map(json.loads, LOG.open())} if LOG.exists() else {}
def order(k): T = list(P[k].targets); random.Random(k).shuffle(T); return T
def chain(s, ts):   # leaves the start registers alone
    one = 47; o = [['/', 0, 0, one]]; reg = {1: one}; c = s
    for d in range(2, 33): reg[d] = s + d - 1; o.append(['+', reg[d - 1], one, reg[d]])
    assert s + 31 < 47
    for t in ts:
        h = []
        while t: h.append(t % 32); t //= 32
        x = reg[h[-1]]
        for d in h[-2::-1]:
            o.append(['*', x, reg[32], c]); x = c
            if d: o.append(['+', c, reg[d], c])
    return o
def cool(p, g, secs, seed, hi, t):
    assert is_valid(p, g), p.id
    with open(f'{t}.csv', 'w', newline='') as f: w = csv.writer(f); w.writerow(['id', 'starting_values', 'targets', 'value_limit', 'registers']); w.writerow([p.id, json.dumps(list(p.starts)), json.dumps(list(p.targets)), p.limit, 48])
    Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.out').unlink(missing_ok=True)
    Path(f'{t}.cfg').write_text(f'q8 deep=1 h=1 M=200 shi={hi} slo=0.08 shr=0.03 plan=7 n=8 seg=24 k=2\n'); Path(f'{t}.jobs').write_text(f'J {p.id} {secs} {seed} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    r = subprocess.run(['bin/gcpop', '--puzzles', f'{t}.csv', '--best', f'{t}.best', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--repair', str(max(3, secs // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True)
    L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []; h = None
    if L and L[0].startswith('R '): h = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    return (h if h and is_valid(p, h) else None), [[int(x.split('/')[0]) for x in l.split('len')[1].split()] for l in r.stdout.split('\n') if 'POP s' in l]
def run(j):
    k, hi, seed = j
    if (k, hi, seed, a.stages) in D or time.time() - T0 + TOT * 1.1 > a.limit: return
    T = order(k); g = []; n0 = 0; sets = []; lows = []; s = len(P[k].starts)
    for i, (K, secs) in enumerate(ST):
        p = replace(P[k], id=f'{k}_{K}', targets=tuple(sorted(T[:K]))); g = chain(s, T[n0:K]) + g; n0 = K
        g, e = cool(p, g, secs, seed, 20 if i == 0 else hi, W / f'{k}_{hi}_{seed}_{len(ST)}_{K}')
        if not g: print('no program', j, K, flush=True); return
        sets.append(min(e[-1])); lows.append([min(x) for x in e])
    K = ST[-1][0]; th = thr(K, K * math.log2(9 * 10 ** (len(str(T[0])) - 1)), len(set(P[k].starts)))
    d = dict(k=k, hi=hi, seed=seed, stages=a.stages, sets=sets, set=sets[-1], len=len(g), thr=round(th, 1), low=lows)
    with lock:
        D[k, hi, seed, a.stages] = d; print({x: d[x] for x in ('k', 'hi', 'seed', 'sets', 'thr')}, flush=True)
        with LOG.open('a') as f: f.write(json.dumps(d) + '\n')
if a.cmd == 'run':
    with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(run, [('scored_' + i, h, z) for z in map(int, a.seeds.split(',')) for h in map(float, a.his.split(',')) for i in a.ids.split(',')]))
K = ST[-1][0]; C = {(r['k'], r['seed']): r['set'] for r in map(json.loads, open('runs/bridge.jsonl')) if r['K'] == K and r['secs'] == TOT}
for st, h in sorted({(x[3], x[1]) for x in D}):
    R = [r for r in D.values() if r['hi'] == h and r['stages'] == st]; d = [r['set'] - C[r['k'], r['seed']] for r in R if (r['k'], r['seed']) in C]
    print(st, 'reheat', h, len(R), 'runs set/thr %.3f' % (sum(r['set'] / r['thr'] for r in R) / len(R)), 'minus plain:', d, 'mean %.2f' % (sum(d) / len(d)) if d else '')
