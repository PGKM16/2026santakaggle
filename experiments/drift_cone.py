"""E21: equal-length drift (bin/gcw, E18) alternated with the cone-rebuild search (bin/cone, E20). Per puzzle and round: drift D seconds from the current
program (the walk's last placeable equal-length program comes back), then search every cone with >= FMIN helpers that is new or whose kept values changed
by >= 3 since it was last searched. Shorter programs are checked by the referee and kept.
usage: python experiments/drift_cone.py BANK.csv IDS_FILE OUT.jsonl [--rounds 6] [--drift 10] [--fmin 5] [--jobs 3] [--h5 1] [--merge] [--fast [--frac 0.35]]   (--fast: bin/conefast, exp 35)"""
import argparse, collections, json, subprocess, sys, time, zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from santa.core import load_puzzles, read_submission, write_submission, recipes_of, needed_recipes, is_valid
from santa.warm import warm_schedule
from santa.schedule import schedule
from private_cones import cones
q = argparse.ArgumentParser(); q.add_argument('bank'); q.add_argument('ids'); q.add_argument('out'); q.add_argument('--rounds', type=int, default=6); q.add_argument('--drift', type=float, default=10)
q.add_argument('--fmin', type=int, default=5); q.add_argument('--jobs', type=int, default=3); q.add_argument('--h5', type=int, default=1); q.add_argument('--merge', action='store_true')
q.add_argument('--cfg', default='plan=5 rhs=0.2 bt=0.0004 shr=0 warm=2 to=1'); q.add_argument('--fast', action='store_true'); q.add_argument('--frac', type=float, default=0.35); q.add_argument('--seed', type=int, default=1); a = q.parse_args()
P = load_puzzles('data/puzzles.csv'); B = read_submission(a.bank); ids = Path(a.ids).read_text().strip().split(','); T = Path('runs/dc_tmp'); T.mkdir(parents=True, exist_ok=True)
def drift(k, prog, sd):
    t = T / f'{k}_{sd}'; Path(f'{t}.cfg').write_text(f'c deep=1 h=1 M=200 shi=40 slo=0.01 {a.cfg}\n'); Path(f'{t}.jobs').write_text(f'J {k} {a.drift} {sd} {len(prog)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in prog))
    Path(f'{t}.out').unlink(missing_ok=True)
    subprocess.run(['bin/gcp', '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(a.drift), '--cyc', str(a.drift), '--repair', '1', '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True)
    L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []
    g = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])] if L and L[0].startswith('R ') else None
    return g if g is not None and is_valid(P[k], g) and len(g) <= len(prog) else prog
def cone_jobs(k, prog, seen):
    p = P[k]; R, C = cones(p, prog); us = collections.defaultdict(set); out = []
    for v, r in R.items():
        for o in r[1:]: us[o].add(v)
    for X, c in C.items():
        if len(c) < a.fmin: continue
        d, st = set(), [X]
        while st:
            for u in us[st.pop()]:
                if u not in d: d.add(u); st.append(u)
        keep = (set(R) | set(p.starts)) - c - {X} - d; key = (X, frozenset(c))
        if key in seen and len(keep ^ seen[key]) < 6: continue
        seen[key] = keep; out.append((X, f"J {k} {X} {len(c)} {p.limit} {len(keep)} {len(d)}\n{' '.join(map(str, sorted(keep)))}\n{' '.join(map(str, sorted(d)))}\n"))
    return R, C, out
def search(k, R, C, jobs, prog, tag):
    if not jobs: return None, 0
    f, o = T / f'{tag}.jobs', T / f'{tag}.out'; f.write_text(''.join(j for _, j in jobs)); o.unlink(missing_ok=True)
    subprocess.run(['bin/conefast', str(f), str(o), str(a.frac), str(zlib.crc32(tag.encode()))] if a.fast else ['bin/cone4', str(f), str(o), str(a.h5)], capture_output=True, text=True); L = o.read_text().split('\n') if o.exists() else []; best = None; i = 0
    while i < len(L):
        w = L[i].split(); i += 1
        if not w or w[0] != 'H': continue
        X = int(w[2]); steps = []
        while i < len(L) and L[i] and L[i][0].isdigit(): v, op, x, y = L[i].split(); steps.append((int(v), op, int(x), int(y))); i += 1
        rec = {v: r for v, r in R.items() if v not in C[X] and v != X}
        for v, op, x, y in steps: rec[v] = (op, x, y)
        rec = needed_recipes(P[k], rec)
        for sd in range(20):
            g = warm_schedule(P[k], prog, rec, noise=0.3 * sd, seed=sd)
            if g is not None and is_valid(P[k], g) and len(g) < len(prog) and (best is None or len(g) < len(best)): best = g; break
    return best, len(jobs)
def work(k):
    cur = B[k]; seen = {}; log = []; t0 = time.time()
    for r in range(a.rounds):
        if r: cur2 = drift(k, cur, a.seed * 1000 + r)
        else: cur2 = cur
        moved = len(set(needed_recipes(P[k], recipes_of(P[k], cur2))) ^ set(needed_recipes(P[k], recipes_of(P[k], cur)))) // 2
        R, C, jobs = cone_jobs(k, cur2, seen); g, n = search(k, R, C, jobs, cur2, f'{k}_{r}')
        log.append(dict(round=r, moved=moved, searched=n, max_cone=max(map(len, C.values())), found=len(g) if g else None))
        cur = g if g else cur2
        if g: print(k, 'round', r, len(B[k]), '->', len(g), flush=True)
    rec = dict(k=k, old=len(B[k]), new=len(cur), secs=round(time.time() - t0), cfg=a.cfg, drift=a.drift, rounds=log, p=cur if len(cur) < len(B[k]) else None)
    with open(a.out, 'a') as f: f.write(json.dumps(rec) + '\n')
    print(k, len(B[k]), '->', len(cur), [(x['moved'], x['searched'], x['max_cone'], x['found']) for x in log], f"{rec['secs']} s", flush=True)
    return k, cur
with ThreadPoolExecutor(a.jobs) as ex: res = dict(ex.map(work, ids))
print('improved', sum(len(res[k]) < len(B[k]) for k in ids), 'of', len(ids), 'saved', sum(len(B[k]) - len(res[k]) for k in ids))
if a.merge:
    M = read_submission('data/best.csv'); n = 0
    for k, g in res.items():
        if len(g) < len(M[k]) and is_valid(P[k], g): M[k] = g; n += 1
    write_submission('data/best.csv', P, M); print('merged', n, 'bank', sum(map(len, M.values())))
