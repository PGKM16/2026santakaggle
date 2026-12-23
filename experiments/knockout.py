"""Exp 37: knockout with hot slow cooling. Every puzzle gets one short hot run (shi=40, forgets its start), only those that come closest to our best
program get the next, longer run. A final set shorter than data/best.csv that fits 48 registers is checked by the referee and merged at once.
Pool: big puzzles (>= 28 targets) with >= MINR instructions per target whose best program needs at most PEAK registers at once.
Finished runs are skipped on restart (runs/knockout.jsonl).
usage: python experiments/knockout.py STAGES [--minr 3.5] [--peak 45] [--jobs 4] [--limit SECS] [--tag a]     STAGES e.g. 220:0,900:40,3600:12  (seconds:puzzles kept, 0 = all)"""
import argparse, json, re, subprocess, sys, threading, time, zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, write_submission, is_valid, recipes_of, needed_recipes, values_of
q = argparse.ArgumentParser(); q.add_argument('stages'); q.add_argument('--minr', type=float, default=3.5); q.add_argument('--peak', type=int, default=45)
q.add_argument('--jobs', type=int, default=4); q.add_argument('--limit', type=float, default=1e9); q.add_argument('--tag', default='a'); a = q.parse_args(); T0 = time.time()
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); LOG = Path('runs/knockout.jsonl'); T = Path('runs/ko_tmp'); T.mkdir(parents=True, exist_ok=True); lock = threading.Lock()
def peak(p, g):   # most values needed at the same time
    R = needed_recipes(p, recipes_of(p, g)); pos = {v: 0 for v in p.starts}
    for v in values_of(p, g):
        if v in R and v not in pos: pos[v] = len(pos)
    n = len(pos) + 1; last = {v: n for v in p.targets}
    for v, r in R.items():
        for o in r[1:]: last[o] = max(last.get(o, 0), pos[v])
    ev = sorted([(pos[v], 1) for v in pos if v in last] + [(last[v], -1) for v in pos if v in last]); c = m = 0
    for _, d in ev: c += d; m = max(m, c)
    return m
pool = [k for k in P if len(P[k].targets) >= 28 and len(B[k]) / len(P[k].targets) >= a.minr and peak(P[k], B[k]) <= a.peak]
D = {(r['k'], r['secs'], r['tag']): r for r in map(json.loads, LOG.open())} if LOG.exists() else {}
def run(k, secs):
    key = (k, secs, a.tag)
    if key in D: return D[key]
    if time.time() - T0 + secs > a.limit: return None
    g = B[k]; t = T / f'{k}_{secs}_{a.tag}'; sd = zlib.crc32(str(key).encode()) % 100000; Path(f'{t}.cfg').write_text('c deep=1 h=1 M=200 shi=40 slo=0.01 shr=0.03\n')
    Path(f'{t}.jobs').write_text(f'J {k} {secs} {sd} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g)); Path(f'{t}.out').unlink(missing_ok=True)
    o = subprocess.run(['bin/gcg', '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--repair', str(max(3, secs // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True).stdout
    m = re.search(r'ends (\d+)', o)
    if not m: print(k, 'no result:', o[-200:], flush=True); return None
    L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []; n = None
    if L and L[0].startswith('R '):
        h = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
        if is_valid(P[k], h): n = len(h)
    r = dict(k=k, secs=secs, tag=a.tag, seed=sd, bank=len(g), end=int(m[1]), placed=n)
    with lock:
        D[key] = r
        with LOG.open('a') as f: f.write(json.dumps(r) + '\n')
        if n and n < len(g):
            M = read_submission('data/best.csv')
            if n < len(M[k]): M[k] = h; write_submission('data/best.csv', P, M); print('** NEW BEST', k, len(g), '->', n, 'bank', sum(map(len, M.values())), flush=True)
        elif int(m[1]) < len(g): print('   ', k, 'set of', m[1], 'below', len(g), 'but no 48-register program', flush=True)
    return r
gap = lambda r: (r['end'] - r['bank']) / r['bank']
print('pool', len(pool), flush=True); cur = pool
for st in a.stages.split(','):
    secs, keep = map(int, st.split(':'))
    if keep: cur = cur[:keep]
    with ThreadPoolExecutor(a.jobs) as ex: R = list(ex.map(lambda k: run(k, secs), cur))
    miss = sum(r is None for r in R); R = sorted([r for r in R if r], key=gap)
    if not R: break
    print(f'stage {secs} s: {len(R)} runs, {miss} missing, mean excess {100 * sum(map(gap, R)) / len(R):.2f} %, equal {sum(r["end"] == r["bank"] for r in R)}, shorter {sum(r["end"] < r["bank"] for r in R)}, {time.time() - T0:.0f} s', flush=True)
    print('  closest:', *[f"{r['k'][7:]}:{r['bank']}{r['end'] - r['bank']:+d}" for r in R[:15]], flush=True)
    if miss: break
    cur = [r['k'] for r in R]
