"""E20: cone rebuild. For every value X whose private cone (helpers only X needs) has >= FMIN values, ask bin/cone for a way to build X from the rest of
the program with fewer new helpers; apply the best hit per puzzle, fit it into 48 registers, check it with the referee, repeat on the new program.
usage: python experiments/cone_search.py BANK.csv IDS_FILE|big FMIN OUT.csv [--jobs 3] [--rounds 3] [--h5 1] [--merge] [--fast [--frac 0.35] [--seed 1]]   (--fast: bin/conefast)
  OUT.csv gets every puzzle of BANK with the shortest program found; --merge also writes shorter programs into data/best.csv."""
import argparse, collections, json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from santa.core import load_puzzles, read_submission, write_submission, recipes_of, needed_recipes, is_valid
from santa.schedule import schedule
from santa.warm import warm_schedule
from private_cones import cones
q = argparse.ArgumentParser(); q.add_argument('bank'); q.add_argument('ids'); q.add_argument('fmin', type=int); q.add_argument('out')
q.add_argument('--jobs', type=int, default=3); q.add_argument('--rounds', type=int, default=3); q.add_argument('--h5', type=int, default=1); q.add_argument('--merge', action='store_true')
q.add_argument('--fast', action='store_true'); q.add_argument('--frac', type=float, default=0.35); q.add_argument('--seed', type=int, default=1)
q.add_argument('--tag', default='cone'); q.add_argument('--slack', type=int, default=0); q.add_argument('--partial', type=int, default=0, help='1: also upper parts of cones: cone minus one member y and what only y needs, if >= FMIN values remain (y stays)'); q.add_argument('--only_partial', type=int, default=0); a = q.parse_args()
P = load_puzzles('data/puzzles.csv'); B = read_submission(a.bank); ids = [k for k in P if len(P[k].targets) >= 28] if a.ids == 'big' else Path(a.ids).read_text().strip().split(',')
T = Path('runs/cone_tmp'); T.mkdir(parents=True, exist_ok=True); LOG = Path('runs/cone.jsonl')
PART = {}
def jobs_of(k, prog):
    p = P[k]; R, C = cones(p, prog); us = collections.defaultdict(set)
    for v, r in R.items():
        for o in r[1:]: us[o].add(v)
    out = []
    for X, c in sorted(C.items(), key=lambda z: -len(z[1])):
        if len(c) < a.fmin: continue
        d, st = set(), [X]
        while st:
            for u in us[st.pop()]:
                if u not in d: d.add(u); st.append(u)
        keep = (set(R) | set(p.starts)) - c - {X} - d
        if not a.only_partial: out.append(f"J {k} {X} {len(c)} {p.limit} {len(keep)} {len(d)}\n{' '.join(map(str, sorted(keep)))}\n{' '.join(map(str, sorted(d)))}\n")
        if a.partial:
            for y in sorted(c):
                U = c - {y} - C[y]
                if len(U) < a.fmin: continue
                keepU = (set(R) | set(p.starts)) - U - {X} - d; PART[(k, X, len(U))] = U
                out.append(f"J {k} {X} {len(U)} {p.limit} {len(keepU)} {len(d | U)}\n{' '.join(map(str, sorted(keepU)))}\n{' '.join(map(str, sorted(d | U)))}\n")
    return R, C, out
def apply(k, prog, R, C, X, steps, f=None):
    rm = PART.get((k, X, f), C[X]) if f is not None and f != len(C[X]) else C[X]
    rec = {v: r for v, r in R.items() if v not in rm and v != X}
    for v, op, x, y in steps: rec[v] = (op, x, y)
    rec = needed_recipes(P[k], rec)
    for sd in range(20):
        g = warm_schedule(P[k], prog, rec, noise=0.0 if sd == 0 else 0.3 * sd, seed=sd)
        if g is not None and is_valid(P[k], g): return g
    for t in (64, 400):
        g = schedule(P[k], rec, tries=t, seed=len(rec))
        if g is not None and is_valid(P[k], g): return g
    return None
def run_chunk(i, txt):
    f, o = T / f'{a.tag}_{i}.jobs', T / f'{a.tag}_{i}.out'; f.write_text(txt); o.unlink(missing_ok=True)
    e = subprocess.run([*(['bin/conefast', str(f), str(o), str(a.frac), str(a.seed), str(a.slack)] if a.fast else ['bin/cone', str(f), str(o), str(a.h5), str(a.slack)])], capture_output=True, text=True).stderr
    return o.read_text() if o.exists() else '', e
cur = {k: B[k] for k in ids}; best = dict(B); t0 = time.time()
for rnd in range(a.rounds):
    J = {k: jobs_of(k, cur[k]) for k in ids}; flat = [(k, s) for k in ids for s in J[k][2]]
    if not flat: break
    chunks = ['' for _ in range(a.jobs * 4)]
    for i, (k, s) in enumerate(flat): chunks[i % len(chunks)] += s
    with ThreadPoolExecutor(a.jobs) as ex: res = list(ex.map(lambda z: run_chunk(*z), enumerate(chunks)))
    hits = collections.defaultdict(list); stats = []
    for out, err in res:
        stats += [l for l in err.split('\n') if ' X ' in l]; L = out.split('\n'); i = 0
        while i < len(L):
            w = L[i].split()
            if w and w[0] == 'H':
                h = int(w[4]); n = int(L[i + 1 : i + 200].__len__()); steps = []
                j = i + 1
                while j < len(L) and L[j] and L[j][0].isdigit(): v, op, x, y = L[j].split(); steps.append((int(v), op, int(x), int(y))); j += 1
                hits[w[1]].append((int(w[3]) - h, int(w[2]), steps, int(w[3]))); i = j
            else: i += 1
    better = 0
    for k, H in hits.items():
        R, C, _ = J[k]
        for gain, X, steps, fj in sorted(H, key=lambda z: -z[0]):
            g = apply(k, cur[k], R, C, X, steps, fj)
            if a.slack: print(k, 'X', X, 'f', len(C[X]), 'found h', len(C[X]) - gain, 'fits' if g is not None else 'does not fit', flush=True); continue
            if g is not None and len(g) < len(cur[k]):
                with LOG.open('a') as f: f.write(json.dumps(dict(k=k, tag=a.tag, round=rnd, old=len(cur[k]), new=len(g), X=X, f=fj, h=fj - gain)) + '\n')
                cur[k] = g; better += 1; break
            if g is None: print(k, 'hit for X', X, 'saves', gain, 'but does not fit 48 registers', flush=True)
    tot = sum(len(B[k]) - len(cur[k]) for k in ids)
    print(f'round {rnd}: {len(flat)} cones, {sum(map(len, hits.values()))} hits in {len(hits)} puzzles, {better} puzzles shorter, saved so far {tot}, {time.time() - t0:.0f} s', flush=True)
    sl = sorted(stats, key=lambda l: -float(l.split('|')[3].split()[0]))[:3]; print('  slowest:', *sl, sep='\n   ')
    if not better: break
for k in ids:
    if len(cur[k]) < len(best[k]): best[k] = cur[k]
write_submission(a.out, P, best); print('wrote', a.out, sum(map(len, best.values())))
if a.merge:
    M = read_submission('data/best.csv'); n = 0
    for k in ids:
        if len(cur[k]) < len(M[k]) and is_valid(P[k], cur[k]): M[k] = cur[k]; n += 1
    write_submission('data/best.csv', P, M); print('merged', n, 'puzzles into data/best.csv, bank', sum(map(len, M.values())))
