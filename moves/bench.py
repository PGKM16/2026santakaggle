"""Bench for new engine moves on independent puzzles cut to K targets (cuts and neutral start as in experiments/bridge_size.py of adoring-maxwell).
  python3 moves/bench.py run  --ids 0281,0318 --seeds 100-115 --secs 150 --exe bin/gcrelay --cfg "" --arm control [--K 10] [--jobs 4]
  python3 moves/bench.py show ARM1 ARM2 ...
Final sets go to runs/moves/sets.jsonl (local, they contain the targets); the shortest program is replayed with santa.core before it counts. Log: moves/runs.jsonl, finished runs are skipped."""
import argparse, csv, json, os, random, re, statistics as st, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R)); csv.field_size_limit(10**9)
from santa.core import load_puzzles, replay, values_of
LOG = R / 'moves/runs.jsonl'; W = R / 'runs/moves'; W.mkdir(parents=True, exist_ok=True); lock = threading.Lock()
BASE = 'deep=1 h=1 M=200 shi=20 slo=0.08 shr=0.03 plan=7 n=8 seg=24 k=2 rlim=-9999 rpl=2'
def cut(p, K):
    T = list(p.targets); random.Random(p.id).shuffle(T); return replace(p, id=f'{p.id}_{K}', targets=tuple(sorted(T[:K])))
def chain(p):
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
def write_puzzle(p, f):
    with open(f, 'w', newline='') as h: w = csv.writer(h); w.writerow(['id', 'starting_values', 'targets', 'value_limit', 'registers']); w.writerow([p.id, json.dumps(list(p.starts)), json.dumps(list(p.targets)), p.limit, 48])
def one(p, seed, secs, exe, cfg, arm, prog=None, env=None):
    g = prog or chain(p); assert replay(p, g) == len(g); t = W / f'{arm}_{p.id}_{secs}_{seed}'; write_puzzle(p, f'{t}.csv'); Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.out').unlink(missing_ok=True)
    Path(f'{t}.cfg').write_text(f'a {BASE} {cfg}\n'); Path(f'{t}.jobs').write_text(f'J {p.id} {secs} {seed} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g)); t0 = time.time()
    o = subprocess.run([exe, '--puzzles', f'{t}.csv', '--best', f'{t}.best', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--repair', str(max(3, secs // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'],
                       capture_output=True, text=True, cwd=R, env={**os.environ, **(env or {})}); Path(f'{t}.log').write_text(o.stdout + o.stderr); o = o.stdout
    sets = [list(map(int, l.split()[2:])) for l in o.splitlines() if l.startswith('FSET')]; L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []; h = None
    if L and L[0].startswith('R '): h = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    try: n = replay(p, h) if h else None
    except (ValueError, TypeError): n = None; print('INVALID', t, flush=True)
    low = [[int(x.split('/')[0]) for x in l.split('len')[1].split()] for l in o.splitlines() if 'POP s' in l]
    shr = [int(x) for x in re.findall(r'SHR n \d+ end \d+ shrink (\d+)', o)]; short = min(map(len, sets)) if sets else min([min(low[-1])] + shr) if low else None   # bin/gcpop prints no sets: lengths of the final copies and of the best shrink
    return dict(arm=arm, k=p.id, seed=seed, secs=secs, cfg=cfg, start=len(g), set=short, len=n, low=[min(x) for x in low], ends=low[-1] if low else None, wall=round(time.time() - t0, 1), sets=sorted(sets, key=len), prog=h)
def seeds(s): return [i for x in s.split(',') for i in (range(int(x.split('-')[0]), int(x.split('-')[-1]) + 1))]
def load(): return [json.loads(l) for l in open(LOG)] if LOG.exists() else []
if __name__ == '__main__':
    if sys.argv[1] == 'run':
        q = argparse.ArgumentParser(); q.add_argument('cmd'); q.add_argument('--ids'); q.add_argument('--seeds'); q.add_argument('--secs', type=int, default=150); q.add_argument('--exe', default='bin/gcrelay'); q.add_argument('--cfg', default=''); q.add_argument('--arm'); q.add_argument('--K', type=int, default=10); q.add_argument('--jobs', type=int, default=4); a = q.parse_args()
        CF = R / 'runs/moves/cuts.csv'; P = {**load_puzzles(R / 'data/puzzles.csv'), **(load_puzzles(CF) if CF.exists() else {})}; D = {(r['arm'], r['k'], r['seed'], r['secs']) for r in load()}
        J = [(P.get(f'scored_{i}_{a.K}') or cut(P['scored_' + i], a.K), s) for s in seeds(a.seeds) for i in a.ids.split(',')]; J = [(p, s) for p, s in J if (a.arm, p.id, s, a.secs) not in D]
        def f(x):
            r = one(x[0], x[1], a.secs, a.exe, a.cfg, a.arm)
            S = r.pop('sets')
            with lock:
                with open(W / 'sets.jsonl', 'a') as h: h.write(json.dumps([r['arm'], r['k'], r['seed'], r['secs'], S]) + '\n')
                with open(LOG, 'a') as h: h.write(json.dumps(r) + '\n')
                print(r['arm'], r['k'], r['seed'], 'set', r['set'], 'program', r['len'], 'wall', r['wall'], flush=True)
        with ThreadPoolExecutor(a.jobs) as e: list(e.map(f, J))
    else:
        L = load(); G = {}; [G.setdefault(r['arm'], {}).__setitem__((r['k'], r['seed'], r['secs']), r['set']) for r in L]
        for m in sys.argv[2:]:
            K = sorted({k for k, _, _ in G[m]}); print(m, {k: (min(v), round(st.mean(v), 2), max(v), len(v)) for k in K for v in [[x for (q, *_), x in G[m].items() if q == k]]})
            c = sys.argv[2]
            if m != c: d = [G[m][x] - G[c][x] for x in G[m] if x in G[c]]; print('  minus', c, 'n', len(d), 'mean %+.2f se %.2f' % (st.mean(d), st.stdev(d) / len(d)**.5) if len(d) > 1 else d)
