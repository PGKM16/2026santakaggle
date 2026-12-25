"""Exp 39: population cooling (bin/gcpop, plan=7 in tools/build_drift.py) against independent slow coolings with the same total time.
Starts from the bank program (judge by "ends": len may just be the start). With --rough 1 the puzzles in starts.csv start from their public rough program
instead (exp 39); until 25 Dec 06:15 UTC that was always so, which spoiled some later runs (PLAN.md, exp 49). Results in runs/pop.jsonl; finished runs are skipped on restart; new bests go into data/best.csv.
usage: python experiments/pop_cool.py SECS "arm=n=8 seg=24 k=2;arm2=..." SEED [--ids a,b] [--jobs 4] [--limit SECS]"""
import argparse, csv, json, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, write_submission, is_valid
q = argparse.ArgumentParser(); q.add_argument('secs', type=int); q.add_argument('arms'); q.add_argument('seed', type=int); q.add_argument('--jobs', type=int, default=4); q.add_argument('--limit', type=float, default=1e9); q.add_argument('--rough', type=int, default=0); q.add_argument('--start', help='JSON list of {id, prog}: own start programs instead of the bank')
q.add_argument('--ids', default='0012,0054,0076,0148,0154,0275,0294,0332'); a = q.parse_args(); T0 = time.time()
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); csv.field_size_limit(1 << 30); S = {}
for r in csv.DictReader(open('data/raw/slow-cooling/starts.csv')) if a.rough else []: S.setdefault(r['id'], json.loads(r['program']))
S.update({x['id']: x['prog'] for x in json.load(open(a.start))} if a.start else {}); assert all(is_valid(P[k], [list(o) for o in g]) for k, g in S.items() if a.start)
LOG = Path('runs/pop.jsonl'); T = Path('runs/pop_tmp'); T.mkdir(parents=True, exist_ok=True); lock = threading.Lock(); ARM = dict(x.split('=', 1) for x in a.arms.split(';'))
D = {(r['k'], r['arm'], r['secs'], r['seed']): r for r in map(json.loads, LOG.open())} if LOG.exists() else {}
def run(j):
    k, arm = j; key = (k, arm, a.secs, a.seed)
    if key in D or time.time() - T0 + a.secs > a.limit: return
    g = S.get(k) or B[k]; t = T / f'{k}_{arm}_{a.secs}_{a.seed}'; Path(f'{t}.cfg').write_text(f'{arm} deep=1 h=1 M=200 shi=40 slo=0.01 shr=0.03 plan=7 {ARM[arm]}\n'); Path(f'{t}.out').unlink(missing_ok=True)
    Path(f'{t}.jobs').write_text(f'J {k} {a.secs} {a.seed} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    o = subprocess.run(['bin/gcpop', '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(a.secs), '--cyc', str(a.secs), '--repair', str(max(3, a.secs // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True).stdout
    Path(f'{t}.log').write_text(o); L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []; h = None
    if L and L[0].startswith('R '): h = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    n = len(h) if h and is_valid(P[k], h) else None; e = [[int(x.split('/')[0]) for x in l.split('len')[1].split()] for l in o.split('\n') if 'POP s' in l]
    r = dict(k=k, arm=arm, secs=a.secs, seed=a.seed, len=n, set=min(e[-1]) if e else None, ends=e[-1] if e else None, curve=e, cfg=ARM[arm])
    with lock:
        D[key] = r
        with LOG.open('a') as f: f.write(json.dumps(r) + '\n')
        print(k, arm, 'program', n, 'ends', r['ends'], 'bank', len(B[k]), flush=True)
        M = read_submission('data/best.csv')
        if n and n < len(M[k]): M[k] = h; write_submission('data/best.csv', P, M); print('** NEW BEST', k, '->', n, flush=True)
J = [('scored_' + i, arm) for arm in ARM for i in a.ids.split(',')]
with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(run, J))
for arm in ARM:
    R = [D[k, x, a.secs, a.seed] for k, x in J if x == arm and (k, x, a.secs, a.seed) in D]
    if R: print(arm, len(R), 'runs, mean excess %.2f %% (value sets %.2f %%)' % tuple(100 * sum((r[f] or r['set'] + 9) / len(B[r['k']]) - 1 for r in R) / len(R) for f in ('len', 'set')))
