"""Exp 43, step 3: grow the target set while cooling on FULL independent puzzles (12-digit targets), paired with plain cooling of equal total time.
plain = all targets, q8 schedule (shi 20 -> slo 0.08); grow = 1/3, 2/3, all targets in 10 / 30 / 60 % of the time, reheat --hi after stage 1.
Both start from neutral base-32 chains. New bests go into data/best.csv. Log: runs/grow_full.jsonl, finished runs are skipped on restart.
`kaggle` compares grow runs with the plain q8 runs of exp 42 (2400 s) on the same puzzles.
usage: python experiments/grow_full.py run [--secs 2400] [--seed 1] [--hi 0.7] [--n 8] [--arms plain,grow] [--limit S] | show | kaggle"""
import argparse, json, random, sys, threading, time, csv
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
q = argparse.ArgumentParser(); q.add_argument('cmd', choices=['run', 'show', 'kaggle']); q.add_argument('--secs', type=int, default=2400); q.add_argument('--seed', type=int, default=1); q.add_argument('--hi', type=float, default=0.7); q.add_argument('--n', type=int, default=8); q.add_argument('--ids'); q.add_argument('--skip', type=int, default=0); q.add_argument('--arms', default='plain,grow'); q.add_argument('--jobs', type=int, default=4); q.add_argument('--limit', type=float, default=1e9); a = q.parse_args()
argv, sys.argv = sys.argv, ['x', 'show']; from experiments.bridge_grow import chain, cool, order; sys.argv = argv
from santa.core import load_puzzles, read_submission, write_submission, is_valid
P = load_puzzles('data/puzzles.csv'); LOG = Path('runs/grow_full.jsonl'); W = Path('runs/grow_full_tmp'); W.mkdir(parents=True, exist_ok=True); T0 = time.time(); lock = threading.Lock()
key = lambda r: (r['k'], r['arm'], r['hi'], r['secs'], r['seed'])
D = {key(r): r for r in map(json.loads, LOG.open())} if LOG.exists() else {}
def run(j):
    k, arm = j; kk = (k, arm, a.hi if arm == 'grow' else 0, a.secs, a.seed)
    if kk in D or time.time() - T0 + a.secs * 1.1 > a.limit: return
    T = order(k); N = len(T); s = len(P[k].starts); g = []; n0 = 0; sets = []; lows = []
    for i, (K, f) in enumerate([(N, 1)] if arm == 'plain' else [(round(N / 3), .1), (round(2 * N / 3), .3), (N, .6)]):
        p = P[k] if K == N else replace(P[k], id=f'{k}_{K}', targets=tuple(sorted(T[:K]))); g = chain(s, T[n0:K]) + g; n0 = K
        g, e = cool(p, g, round(a.secs * f), a.seed, a.hi if i else 20, W / f'{k}_{arm}_{a.hi}_{a.secs}_{a.seed}_{K}')
        if e: sets.append(min(e[-1])); lows.append([min(x) for x in e])
        if not g: break
    n = len(g) if g and is_valid(P[k], g) and K == N else None
    d = dict(k=k, arm=arm, hi=kk[2], secs=a.secs, seed=a.seed, sets=sets, set=sets[-1] if K == N else None, len=n, low=lows)
    with lock:
        D[kk] = d; M = read_submission('data/best.csv'); print({x: d[x] for x in ('k', 'arm', 'sets', 'len')}, 'bank', len(M[k]), flush=True)
        with LOG.open('a') as f: f.write(json.dumps(d) + '\n')
        if n and n < len(M[k]): M[k] = g; write_submission('data/best.csv', P, M); print('** NEW BEST', k, '->', n, flush=True)
if a.cmd == 'run':
    F = {r['id']: r for r in csv.DictReader(open('runs/bounds.csv'))}; used = {'scored_0281', 'scored_0765', 'scored_0318', 'scored_0481'}
    ks = sorted(k for k in P if F[k]['family'] == 'independent' and 25 <= len(P[k].targets) <= 34 and len(str(P[k].targets[0])) == 12 and k not in used); random.Random(44).shuffle(ks)
    with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(run, [(k, x) for k in (['scored_' + i for i in a.ids.split(',')] if a.ids else ks[a.skip:a.skip + a.n]) for x in a.arms.split(',')]))
B = read_submission('data/best.csv')
for sec, sd, hi in sorted({(r['secs'], r['seed'], r['hi']) for r in D.values() if r['arm'] == 'grow'}):
    R = [(r, D[r['k'], 'plain', 0, sec, sd]) for r in D.values() if (r['arm'], r['hi'], r['secs'], r['seed']) == ('grow', hi, sec, sd) and (r['k'], 'plain', 0, sec, sd) in D and r['set']]
    d = [g['set'] - p['set'] for g, p in R]
    if d: print(sec, 's seed', sd, 'reheat', hi, 'grow/plain/bank', [(g['k'][7:], g['set'], p['set'], len(B[g['k']])) for g, p in R], 'mean difference %.2f' % (sum(d) / len(d)), 'no program: grow %d plain %d' % (sum(not g['len'] for g, _ in R), sum(not p['len'] for _, p in R)))

if a.cmd == 'kaggle':
    import glob; C = {r['k']: min(r['ends']) for f in glob.glob('runs/kaggle/pop-a-?.jsonl') for r in map(json.loads, open(f))}
    R = [r for r in D.values() if r['arm'] == 'grow' and r['secs'] == a.secs and r['k'] in C and r['set']]; d = [r['set'] - C[r['k']] for r in R]
    import statistics as st
    if len(d) > 1: print([(r['k'][7:], r['set'], C[r['k']], len(B[r['k']])) for r in R]); print(len(d), 'puzzles, grow', a.secs, 's minus plain 2400 s: %.2f (se %.2f), better/equal/worse' % (st.mean(d), st.stdev(d) / len(d) ** .5), sum(x < 0 for x in d), sum(x == 0 for x in d), sum(x > 0 for x in d), 'no program', sum(not r['len'] for r in R))
