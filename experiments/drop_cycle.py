"""Exp 43, step 4: drop-and-regrow cycles from the bank program. One cycle: drop a random part --fr of the targets, cool the rest mildly
(shi = --hi) for 1/3 of the cycle, add the dropped targets again as neutral base-32 chains, cool mildly for 2/3; accept if not longer.
overlap = share of the bank's values still present (1 = came back to the same program). --frs 0 = control, mild reheat without dropping. New bests go into data/best.csv. Log: runs/drop.jsonl
usage: python experiments/drop_cycle.py run [--fam independent] [--maxt 1e12] [--n 8] [--skip 0] [--frs 0.15,0.33,0.6] [--hi 0.7] [--cyc 120] [--cycles 5] [--seed 1] [--limit S] | show"""
import argparse, csv, json, random, sys, threading, time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
q = argparse.ArgumentParser(); q.add_argument('cmd', choices=['run', 'show']); q.add_argument('--fam', default='independent'); q.add_argument('--maxt', type=float, default=1e12, help='largest target allowed'); q.add_argument('--n', type=int, default=8); q.add_argument('--skip', type=int, default=0); q.add_argument('--frs', default='0.15,0.33,0.6'); q.add_argument('--hi', type=float, default=0.7); q.add_argument('--cyc', type=int, default=120); q.add_argument('--cycles', type=int, default=5); q.add_argument('--seed', type=int, default=1); q.add_argument('--jobs', type=int, default=4); q.add_argument('--limit', type=float, default=1e9); a = q.parse_args()
argv, sys.argv = sys.argv, ['x', 'show']; from experiments.bridge_grow import chain, cool; sys.argv = argv
from santa.core import load_puzzles, read_submission, write_submission, is_valid
P = load_puzzles('data/puzzles.csv'); LOG = Path('runs/drop.jsonl'); W = Path('runs/drop_tmp'); W.mkdir(parents=True, exist_ok=True); T0 = time.time(); lock = threading.Lock()
F = {r['id']: r for r in csv.DictReader(open('runs/bounds.csv'))}
D = {(r['k'], r['fr'], r['hi'], r['cyc'], r['seed'], r['i']): r for r in map(json.loads, LOG.open())} if LOG.exists() else {}
def values(p, g):
    R = dict(enumerate(p.starts)); V = set()
    for o, x, y, z in g:
        x, y = R[x], R[y]; R[z] = x + y if o == '+' else x - y if o == '-' else x * y if o == '*' else x // y; V.add(R[z])
    return V
def run(j):
    k, fr = j; p = P[k]; B = read_submission('data/best.csv'); g = B[k]; n0 = len(g); V0 = values(p, g); s = len(p.starts); rnd = random.Random(f'{k}{fr}{a.seed}')
    for i in range(a.cycles):
        drop = rnd.sample(list(p.targets), max(1, round(fr * len(p.targets))) if fr else 0)
        if (k, fr, a.hi, a.cyc, a.seed, i) in D: continue
        if time.time() - T0 + a.cyc * 1.2 > a.limit: return
        t = W / f'{k}_{fr}_{a.hi}_{a.cyc}_{a.seed}'; keep = tuple(x for x in p.targets if x not in drop)
        c1 = a.cyc // 3; h, e1 = cool(replace(p, id=k + '_d', targets=keep), g, c1, a.seed * 100 + i, a.hi, t); e = None
        h2 = None
        if h: h2, e = cool(p, chain(s, drop) + h, a.cyc - c1, a.seed * 100 + i, a.hi, t)
        n = len(h2) if h2 else None
        r = dict(k=k, fr=fr, hi=a.hi, cyc=a.cyc, seed=a.seed, i=i, bank=n0, cur=len(g), part=len(h) if h else None, len=n, set=min(e[-1]) if e else None, first=min(e[0]) if e else None, overlap=round(len(values(p, h2) & V0) / len(V0), 2) if h2 else None)
        if n and n <= len(g): g = h2
        with lock:
            D[k, fr, a.hi, a.cyc, a.seed, i] = r; print(r, flush=True)
            with LOG.open('a') as f: f.write(json.dumps(r) + '\n')
            M = read_submission('data/best.csv')
            if n and n < len(M[k]): M[k] = h2; write_submission('data/best.csv', P, M); print('** NEW BEST', k, '->', n, flush=True)
if a.cmd == 'run':
    ks = sorted(k for k in P if F[k]['family'] == a.fam and len(P[k].targets) >= 20 and len(P[k].starts) <= 14 and max(P[k].targets) < a.maxt); random.Random(45).shuffle(ks); print(len(ks), 'puzzles available', flush=True)
    with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(run, [(k, fr) for k in ks[a.skip:a.skip + a.n] for fr in map(float, a.frs.split(','))]))
G = defaultdict(list)
for r in D.values(): G[F[r['k']]['family'], r['hi'], r['cyc'], r['fr']].append(r)
for x, R in sorted(G.items()):
    ok = [r for r in R if r['len']]; d = [r['len'] - r['cur'] for r in ok]
    print(*x, len(R), 'cycles, no program', len(R) - len(ok), 'mean change %.2f' % (sum(d) / max(1, len(d))), 'shorter/equal/longer', sum(y < 0 for y in d), sum(y == 0 for y in d), sum(y > 0 for y in d), 'overlap %.2f' % (sum(r['overlap'] for r in ok) / max(1, len(ok))), 'equal length with overlap', sorted(r['overlap'] for r, y in zip(ok, d) if y <= 0))
