"""E31: rebuild private cones with bin/rb (recursive search with products of composite values and sums of table values).
For every value X of a program whose private cone c has >= FMIN helpers: ask bin/rb for a rebuild of X with <= |c| - 1 new helpers from the
rest of the program (c and X's descendants forbidden); each hit is replayed into a recipe set and placed in 48 registers. Wins go to
data/best.csv at once (re-read under a lock) and to OUT. Optional --drift: start from an equal-length program first (as pool_cone).
usage: python experiments/rb_cone.py BANK IDS_FILE OUT [--jobs 4] [--fmin 4] [--fmax 6] [--peel 2] [--K 20] [--rounds 1]"""
import argparse, collections, json, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from santa.core import load_puzzles, read_submission, write_submission, recipes_of, needed_recipes, is_valid
from santa.warm import warm_schedule
from santa.schedule import schedule
from santa.place import place as anneal_place
from private_cones import cones
q = argparse.ArgumentParser(); q.add_argument('bank'); q.add_argument('ids'); q.add_argument('out')
q.add_argument('--jobs', type=int, default=4); q.add_argument('--fmin', type=int, default=4); q.add_argument('--fmax', type=int, default=6)
q.add_argument('--peel', type=int, default=2); q.add_argument('--K', type=int, default=20); q.add_argument('--rounds', type=int, default=3)
q.add_argument('--tag', default='rbc'); q.add_argument('--store', type=int, default=1)
q.add_argument('--drift', type=float, default=0, help='>0: also rebuild the new cones of N equal-length variants (bin/gcp drift of this many seconds each)')
q.add_argument('--cf', type=int, default=0, help='1: also bin/conefast on the jobs with f >= 6 (5+ helpers; together with rb 93 %% of the bank\'s 5-helper constructions, E31)')
q.add_argument('--rbskip', type=int, default=0, help='1: conefast only'); q.add_argument('--cfmin', type=int, default=6, help='conefast on jobs with f >= this')
q.add_argument('--ndrift', type=int, default=4); q.add_argument('--seed', type=int, default=1); q.add_argument('--limit', type=float, default=1e9, help='stop starting puzzles after this many wall seconds')
a = q.parse_args()
P = load_puzzles('data/puzzles.csv'); B = read_submission(a.bank); ids = Path(a.ids).read_text().replace('\n', ',').strip(',').split(',')
T = Path('runs/rb_tmp'); T.mkdir(parents=True, exist_ok=True); LOCK = threading.Lock()
def parse(path):
    res, cur = [], None
    for l in (path.read_text().split('\n') if path.exists() else []):
        w = l.split()
        if not w: continue
        if w[0] == 'H': cur = (w[1], int(w[2]), int(w[3]), int(w[4]), []); res.append(cur)
        elif w[0][0].isdigit() and cur: cur[4].append((int(w[0]), w[1], int(w[2]), int(w[3])))
    return res
def place(p, prog, rec):
    for sd in range(8):
        g = warm_schedule(p, prog, rec, noise=0.3 * sd, seed=sd)
        if g is not None and is_valid(p, g): return g
    for sd in range(3):
        g = anneal_place(p, prog, rec, iters=60000, seed=sd)
        if g is not None and is_valid(p, g): return g
    g = schedule(p, rec, tries=200, seed=1)
    return g if g is not None and is_valid(p, g) else None
def one_round(k, prog, rnd, st, seen=None, skip=False):
    p = P[k]; S = set(p.starts); R = needed_recipes(p, recipes_of(p, prog)); _, C = cones(p, None, R)
    us = collections.defaultdict(set)
    for v, x in R.items():
        for o in x[1:]: us[o].add(v)
    def desc(v):
        out, stk = set(), [v]
        while stk:
            for u in us[stk.pop()]:
                if u not in out: out.add(u); stk.append(u)
        return out
    base = set(R) | S; jobs = []; info = {}
    for X, c in C.items():
        if not a.fmin <= len(c) <= a.fmax or X in S: continue
        if seen is not None:                                # drift: only cones not searched before
            sig = (X, frozenset(c))
            if sig in seen: continue
            seen.add(sig)
            if skip: continue
        dX = desc(X); keep = base - c - {X} - dX; F = dX | c; tg = f'j{len(info)}'; info[tg] = (X, c)
        jobs.append(f"J {tg} {X} {len(c)} {p.limit} {len(keep)} {len(F)}\n{' '.join(map(str, sorted(keep)))}\n{' '.join(map(str, sorted(F)))}\n")
    st['jobs'] = st.get('jobs', 0) + len(jobs)
    if not jobs: return None
    fj, fo = T / f'{a.tag}_{k}_{rnd}.jobs', T / f'{a.tag}_{k}_{rnd}.out'; fj.write_text(''.join(jobs)); fo.unlink(missing_ok=True)
    if not a.rbskip: subprocess.run(['bin/rb', str(fj), str(fo), str(a.peel), str(a.K)], capture_output=True)
    j6 = ''.join(j for j in jobs if int(j.split()[3]) >= a.cfmin)
    if a.cf and j6:
        f6, o6 = T / f'{a.tag}_{k}_{rnd}_cf.jobs', T / f'{a.tag}_{k}_{rnd}_cf.out'; f6.write_text(j6); o6.unlink(missing_ok=True)
        subprocess.run(['bin/conefast', str(f6), str(o6), '1.0', '1', '0', '1'], capture_output=True)
        if o6.exists():
            with fo.open('a') as f_: f_.write(o6.read_text())
    for tg, X, f, h, steps in parse(fo):
        st['hits'] = st.get('hits', 0) + 1; X, c = info[tg]
        rec = dict(R)
        for v in c: rec.pop(v, None)
        for v, op, x, y in steps: rec[v] = (op, x, y)
        try: rec = needed_recipes(p, rec)
        except KeyError: continue
        if len(rec) >= len(R): continue
        g = place(p, prog, rec)
        if g is None: st['unfit'] = st.get('unfit', 0) + 1; continue
        if len(g) < len(prog): st['applied'] = st.get('applied', 0) + 1; return g
    return None
def store(k, g):
    if not a.store: return
    with LOCK:
        M = read_submission('data/best.csv')
        if len(g) < len(M[k]) and is_valid(P[k], g): old = len(M[k]); M[k] = g; write_submission('data/best.csv', P, M); print('** NEW BEST', k, old, '->', len(g), 'bank', sum(map(len, M.values())), flush=True)
def drift(k, prog, sd):                                    # as in pool_cone.py: another program of the same length (or shorter), or prog itself
    t = T / f'{a.tag}_{k}_{sd}_d'; Path(f'{t}.cfg').write_text('c deep=1 h=1 M=200 shi=40 slo=0.01 plan=5 rhs=0.2 bt=0.0004 shr=0 warm=2 to=1\n')
    Path(f'{t}.jobs').write_text(f'J {k} {a.drift} {sd} {len(prog)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in prog)); o = Path(f'{t}.out'); o.unlink(missing_ok=True)
    subprocess.run(['bin/gcp', '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(a.drift), '--cyc', str(a.drift), '--repair', '1', '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', str(o)], capture_output=True)
    L = o.read_text().split('\n') if o.exists() else []; g = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])] if L and L[0].startswith('R ') else None
    return g if g is not None and is_valid(P[k], g) and len(g) <= len(prog) else prog
T00 = time.time()
def work_drift(k):                                         # E31b: new 6-7 cones of drifted programs
    cur = B[k]; t0 = time.time(); st = {}; seen = set()
    if time.time() - T00 > a.limit: return k, cur
    one_round(k, cur, 'b', st, seen, skip=True)            # the bank program's own cones were searched in E31
    for r in range(a.ndrift):
        d = drift(k, cur, a.seed * 1000 + r); st['moved'] = st.get('moved', 0) + len(set(map(tuple, d)) ^ set(map(tuple, cur)))
        if len(d) < len(cur): cur = d; store(k, cur); st['drift_win'] = st.get('drift_win', 0) + 1
        g = one_round(k, d, f'd{r}', st, seen)
        if g is not None and len(g) < len(cur): cur = g; store(k, cur); print(k, 'drift', r, len(B[k]), '->', len(cur), st, flush=True)
    rec = dict(k=k, tag=a.tag, old=len(B[k]), new=len(cur), secs=round(time.time() - t0), st=st, p=cur if len(cur) < len(B[k]) else None)
    with LOCK:
        with open(a.out, 'a') as f: f.write(json.dumps(rec, separators=(',', ':')) + '\n')
    print(k, len(B[k]), '->', len(cur), f'{rec["secs"]} s', st, flush=True)
    return k, cur
def work(k):
    if a.drift: return work_drift(k)
    cur = B[k]; t0 = time.time(); st = {}
    for r in range(a.rounds):
        g = one_round(k, cur, r, st)
        if g is None: break
        cur = g; store(k, cur); print(k, 'round', r, len(B[k]), '->', len(cur), st, flush=True)
    rec = dict(k=k, tag=a.tag, old=len(B[k]), new=len(cur), secs=round(time.time() - t0), st=st, p=cur if len(cur) < len(B[k]) else None)
    with LOCK:
        with open(a.out, 'a') as f: f.write(json.dumps(rec, separators=(',', ':')) + '\n')
    print(k, len(B[k]), '->', len(cur), f'{rec["secs"]} s', st, flush=True)
    return k, cur
with ThreadPoolExecutor(a.jobs) as ex: res = dict(ex.map(work, ids))
print('improved', sum(len(res[k]) < len(B[k]) for k in res), 'of', len(res), 'saved', sum(len(B[k]) - len(res[k]) for k in res))
