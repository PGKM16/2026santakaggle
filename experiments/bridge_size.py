"""Exp 43, question 1: does hot cooling fall behind on independent puzzles because of the number of targets?
Independent puzzles are cut to K of their targets (nested random subsets) and cooled (bin/gcpop, arm q8 of exp 40) for several times.
Yardstick: length / thr, thr = closed-form first-moment threshold of the bounds session (bounds/surrogate.py) for K uniform targets.
Start = neutral base-32 chains, so nothing comes from the bank; puzzles with 12-digit targets only (longer ones exceed the engine's 512 values). Finished runs are skipped on restart. Log: runs/bridge.jsonl
usage: python experiments/bridge_size.py run [--n 4] [--ks 10,15,20,30] [--secs 150,600] [--seeds 1,2] [--jobs 4] [--limit S]
       python experiments/bridge_size.py show"""
import argparse, csv, json, math, random, subprocess, sys, threading, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, is_valid
from bounds.surrogate import thr
q = argparse.ArgumentParser(); q.add_argument('cmd', choices=['run', 'show']); q.add_argument('--n', type=int, default=4); q.add_argument('--ks', default='10,15,20,30'); q.add_argument('--secs', default='150,600'); q.add_argument('--seeds', default='1,2'); q.add_argument('--jobs', type=int, default=4); q.add_argument('--limit', type=float, default=1e9); q.add_argument('--log', default='runs/bridge.jsonl'); a = q.parse_args()
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); LOG = Path(a.log); T0 = time.time(); lock = threading.Lock(); W = Path('runs/bridge_tmp'); W.mkdir(parents=True, exist_ok=True)
D = {(r['k'], r['K'], r['secs'], r['seed']): r for r in map(json.loads, LOG.open())} if LOG.exists() else {}
def bits(p): return len(p.targets) * math.log2(9 * 10 ** (len(str(p.targets[0])) - 1))
def cut(k, K):
    T = list(P[k].targets); random.Random(k).shuffle(T); return replace(P[k], id=f'{k}_{K}', targets=tuple(sorted(T[:K])))
def chain(p):   # neutral start: every target written digit by digit in base 32, nothing taken from a known solution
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
    k, K, secs, seed = j
    if j in D or time.time() - T0 + secs * 1.1 > a.limit: return
    p = cut(k, K); g = chain(p); t = W / f'{p.id}_{secs}_{seed}'; assert is_valid(p, g)
    with open(f'{t}.csv', 'w', newline='') as f: w = csv.writer(f); w.writerow(['id', 'starting_values', 'targets', 'value_limit', 'registers']); w.writerow([p.id, json.dumps(list(p.starts)), json.dumps(list(p.targets)), p.limit, 48])
    Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.out').unlink(missing_ok=True)
    Path(f'{t}.cfg').write_text('q8 deep=1 h=1 M=200 shi=20 slo=0.08 shr=0.03 plan=7 n=8 seg=24 k=2\n'); Path(f'{t}.jobs').write_text(f'J {p.id} {secs} {seed} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    r = subprocess.run(['bin/gcpop', '--puzzles', f'{t}.csv', '--best', f'{t}.best', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--repair', str(max(3, secs // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True)
    o = r.stdout; L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []; h = None
    if L and L[0].startswith('R '): h = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    e = [[int(x.split('/')[0]) for x in l.split('len')[1].split()] for l in o.split('\n') if 'POP s' in l]
    d = dict(k=k, K=K, secs=secs, seed=seed, set=min(e[-1]) if e else None, len=len(h) if h and is_valid(p, h) else None, thr=round(thr(K, bits(p), len(set(p.starts))), 1), ends=e[-1] if e else None, start=len(g), low=[min(x) for x in e], err=r.stderr[-200:])
    with lock:
        D[j] = d; print(d, flush=True)
        with LOG.open('a') as f: f.write(json.dumps(d) + '\n')
if a.cmd == 'run':
    F = {r['id']: r for r in csv.DictReader(open('runs/bounds.csv'))}; ks = sorted(k for k in P if F[k]['family'] == 'independent' and len(P[k].targets) >= 30); random.Random(43).shuffle(ks)
    pick = [next(k for k in ks[i:] if len(str(P[k].targets[0])) == d) for i, d in zip(range(0, 10 * a.n, 10), [12] * a.n)]; print(pick, flush=True)
    with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(run, [(k, K, s, z) for s in map(int, a.secs.split(',')) for z in map(int, a.seeds.split(',')) for K in map(int, a.ks.split(',')) for k in pick]))
G = defaultdict(list)
for r in D.values():
    if r['set']: G[r['K'], r['secs']].append(r)
print('K   secs runs  set/thr  spread between runs of one puzzle'); 
for (K, s), R in sorted(G.items()):
    x = [r['set'] / r['thr'] for r in R]; y = defaultdict(list); [y[r['k']].append(r['set']) for r in R]
    print(K, s, len(R), '%.3f' % (sum(x) / len(x)), {k[7:]: (sorted(v), next(r['thr'] for r in R if r['k'] == k)) for k, v in y.items()})
