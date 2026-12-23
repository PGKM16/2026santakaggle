"""E21: free a shared helper, then rebuild the cone. For a value X with private cone c (3-5 helpers) and a helper u that X's cone reads and only one
other value w uses: (A) rebuild w without u, X's cone or X, with at most f_w new helpers (equal length; f_w = w's private cone), or rewire it (f_w = 0);
then u (and what only u needed) becomes private to X: cone f' > f. (B) rebuild X with at most f' - 1 new helpers -> one instruction shorter.
Both steps are exact searches by bin/cone. Shorter programs are placed keeping the old order (santa/warm.py) and checked by the referee.
usage: python experiments/free_cone.py BANK.csv IDS_FILE|class5 OUT.csv [--jobs 4] [--rounds 3] [--merge] [--fmin 3]"""
import argparse, collections, json, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from santa.core import load_puzzles, read_submission, write_submission, recipes_of, needed_recipes, is_valid
from santa.warm import warm_schedule
from santa.schedule import schedule
from private_cones import cones
from eff_cones import alt_recipes, norm
q = argparse.ArgumentParser(); q.add_argument('bank'); q.add_argument('ids'); q.add_argument('out'); q.add_argument('--jobs', type=int, default=4); q.add_argument('--rounds', type=int, default=3)
q.add_argument('--merge', action='store_true'); q.add_argument('--fmin', type=int, default=3); q.add_argument('--fmax', type=int, default=5); q.add_argument('--tag', default='fc'); q.add_argument('--mode', default='new', help='new: an equal-length rebuild of a small-cone value w (targets first) adds new values, then every cone >= 5 is searched again; free: free a shared helper (see above)'); q.add_argument('--h5', type=int, default=0); q.add_argument('--wmax', type=int, default=4); q.add_argument('--targets_only', type=int, default=1); a = q.parse_args()
P = load_puzzles('data/puzzles.csv'); B = read_submission(a.bank)
ids = [k for k in P if len(P[k].targets) >= 28 and len(B[k]) / len(P[k].targets) >= 5] if a.ids == 'class5' else Path(a.ids).read_text().strip().split(',')
T = Path('runs/fc_tmp'); T.mkdir(parents=True, exist_ok=True); LOG = Path('runs/free_cone.jsonl')
def users(R):
    us = collections.defaultdict(set)
    for v, r in R.items():
        for o in r[1:]: us[o].add(v)
    return us
def desc(us, v):
    d, st = set(), [v]
    while st:
        for u in us[st.pop()]:
            if u not in d: d.add(u); st.append(u)
    return d
def job(tag, X, f, L, keep, forb): return f"J {tag} {X} {f} {L} {len(keep)} {len(forb)}\n{' '.join(map(str, sorted(keep)))}\n{' '.join(map(str, sorted(forb)))}\n"
def run_cone(name, txt, h5, slack):
    f, o = T / f'{name}.jobs', T / f'{name}.out'; f.write_text(txt); o.unlink(missing_ok=True)
    if txt: subprocess.run(['bin/cone', str(f), str(o), str(h5), str(slack)], capture_output=True, text=True)
    L = o.read_text().split('\n') if o.exists() else []; hits = {}; i = 0
    while i < len(L):
        w = L[i].split(); i += 1
        if not w or w[0] != 'H': continue
        st = []
        while i < len(L) and L[i] and L[i][0].isdigit(): v, op, x, y = L[i].split(); st.append((int(v), op, int(x), int(y))); i += 1
        hits[w[1]] = (int(w[4]), st)
    return hits
def one_round(k, prog, r):
    p = P[k]; S = set(p.starts); keepT = S | set(p.targets); R = needed_recipes(p, recipes_of(p, prog)); _, C = cones(p, None, R); us = users(R); alts = None
    tri = []; st = dict(triples=0, rewire=0, wsearch=0, wok=0, grew=0, xsearch=0, xok=0)
    for X, c in C.items():
        if not a.fmin <= len(c) <= a.fmax: continue
        for u in sorted({o for y in c | {X} for o in R[y][1:]}):
            if u in keepT or u in c or u == X: continue
            W = us[u] - c - {X}
            if len(W) == 1: tri.append((X, u, next(iter(W))))
    st['triples'] = len(tri); stepB = []; jobsA = []; info = {}
    for i, (X, u, w) in enumerate(tri):
        c = C[X]; dw = desc(us, w); bad = c | {u, X} | dw
        if not C[w]:                                       # rewire: another recipe from existing values
            if alts is None: alts = alt_recipes(p, R)
            alt = next((x for x in sorted(alts[w]) if x != norm(R[w]) and not set(x[1:]) & bad), None)
            if alt: st['rewire'] += 1; stepB.append((X, u, w, [(w, *alt)]))
            continue
        keep = (set(R) | S) - C[w] - {w} - bad; tg = f'{k}#{i}'; info[tg] = (X, u, w); jobsA.append(job(tg, w, len(C[w]), p.limit, keep, bad))
    st['wsearch'] = len(jobsA)
    for tg, (h, steps) in run_cone(f'{a.tag}_{k}_{r}_A', ''.join(jobsA), 0, 1).items():
        X, u, w = info[tg]; stepB.append((X, u, w, steps)); st['wok'] += 1
    jobsB = []; infoB = {}
    for i, (X, u, w, steps) in enumerate(stepB):
        rec = {v: x for v, x in R.items() if v not in C[w]}
        for v, op, x, y in steps: rec[v] = (op, x, y)
        try: rec = needed_recipes(p, rec)
        except KeyError: continue
        _, C2 = cones(p, None, rec)
        if X not in C2 or len(C2[X]) <= len(C[X]): continue
        st['grew'] += 1; us2 = users(rec); d2 = desc(us2, X); keep = (set(rec) | S) - C2[X] - {X} - d2; tg = f'{k}#{i}'
        infoB[tg] = (rec, C2[X], X, w, len(C2[X])); jobsB.append((len(C2[X]), job(tg, X, len(C2[X]), p.limit, keep, d2)))
    st['xsearch'] = len(jobsB); best = None
    for h5 in (0, 1):                                      # cheap shapes for all first, the 5-helper shapes only where f' >= 6
        txt = ''.join(j for f, j in jobsB if h5 == 0 or f >= 6)
        if not txt: continue
        for tg, (h, steps) in run_cone(f'{a.tag}_{k}_{r}_B{h5}', txt, h5, 0).items():
            rec, cX, X, w, f2 = infoB[tg]; st['xok'] += 1; rec3 = {v: x for v, x in rec.items() if v not in cX}
            for v, op, x, y in steps: rec3[v] = (op, x, y)
            rec3 = needed_recipes(p, rec3); g = None
            for sd in range(30):
                g = warm_schedule(p, prog, rec3, noise=0.3 * sd, seed=sd)
                if g is not None and is_valid(p, g): break
                g = None
            if g is None: g = schedule(p, rec3, tries=200, seed=1)
            if g is not None and is_valid(p, g) and len(g) < len(prog) and (best is None or len(g) < len(best[0])): best = (g, dict(X=X, w=w, f=f2, h=h, rec_len=len(rec3)))
            elif g is None: st.setdefault('unfit', 0); st['unfit'] += 1
        if best: break
    return best, st
def place(p, prog, rec3):
    for sd in range(30):
        g = warm_schedule(p, prog, rec3, noise=0.3 * sd, seed=sd)
        if g is not None and is_valid(p, g): return g
    g = schedule(p, rec3, tries=200, seed=1)
    return g if g is not None and is_valid(p, g) else None
def round_new(k, prog, r):
    p = P[k]; S = set(p.starts); T_ = set(p.targets); R = needed_recipes(p, recipes_of(p, prog)); _, C = cones(p, None, R); us = users(R)
    st = dict(wsearch=0, wok=0, xsearch=0, xok=0, unfit=0)
    W = [w for w in R if 1 <= len(C[w]) <= a.wmax and (w in T_ or not a.targets_only)]
    jobsA = []
    for i, w in enumerate(W):
        dw = desc(us, w); keep = (set(R) | S) - C[w] - {w} - dw; jobsA.append(job(f'{k}#{i}', w, len(C[w]), p.limit, keep, dw | C[w]))
    st['wsearch'] = len(jobsA); best = None; jobsB = []; infoB = {}
    for tg, (h, steps) in run_cone(f'{a.tag}_{k}_{r}_A', ''.join(jobsA), 0, 1).items():
        w = W[int(tg.split('#')[1])]; rec = {v: x for v, x in R.items() if v not in C[w]}
        for v, op, x, y in steps: rec[v] = (op, x, y)
        try: rec = needed_recipes(p, rec)
        except KeyError: continue
        if h < len(C[w]):                                  # already shorter
            g = place(p, prog, rec)
            if g is not None and len(g) < len(prog): return (g, dict(w=w, direct=True)), st
            continue
        st['wok'] += 1; _, C2 = cones(p, None, rec); us2 = users(rec); N = set(rec) - set(R)
        for X, c in C2.items():
            if len(c) < 5 or (len(c) >= 6 and not a.h5) or X == w: continue
            d2 = desc(us2, X); keep = (set(rec) | S) - c - {X} - d2
            if not N & keep: continue
            tg2 = f'{tg}_{len(jobsB)}'; infoB[tg2] = (rec, c, X, w); jobsB.append(job(tg2, X, len(c), p.limit, keep, d2))
    st['xsearch'] = len(jobsB)
    for tg, (h, steps) in run_cone(f'{a.tag}_{k}_{r}_B', ''.join(jobsB), a.h5, 0).items():
        rec, cX, X, w = infoB[tg]; st['xok'] += 1; rec3 = {v: x for v, x in rec.items() if v not in cX}
        for v, op, x, y in steps: rec3[v] = (op, x, y)
        rec3 = needed_recipes(p, rec3); g = place(p, prog, rec3)
        if g is None: st['unfit'] += 1; continue
        if len(g) < len(prog) and (best is None or len(g) < len(best[0])): best = (g, dict(X=X, w=w, f=len(cX), h=h))
    return best, st
def work(k):
    cur = B[k]; t0 = time.time(); log = []
    for r in range(a.rounds):
        best, st = (round_new if a.mode == 'new' else one_round)(k, cur, r); log.append(st)
        if not best: break
        g, d = best; st['found'] = len(g); st.update(d); cur = g; print(k, 'round', r, len(B[k]), '->', len(g), d, flush=True)
    with LOG.open('a') as f: f.write(json.dumps(dict(k=k, tag=a.tag, old=len(B[k]), new=len(cur), secs=round(time.time() - t0), rounds=log, p=cur if len(cur) < len(B[k]) else None), separators=(',', ':')) + '\n')
    print(k, len(B[k]), '->', len(cur), f'{time.time() - t0:.0f} s', log[0], flush=True)
    return k, cur
with ThreadPoolExecutor(a.jobs) as ex: res = dict(ex.map(work, ids))
out = dict(B); out.update(res); write_submission(a.out, P, out)
print('improved', sum(len(res[k]) < len(B[k]) for k in ids), 'of', len(ids), 'saved', sum(len(B[k]) - len(res[k]) for k in ids))
if a.merge:
    M = read_submission('data/best.csv'); n = 0
    for k, g in res.items():
        if len(g) < len(M[k]) and is_valid(P[k], g): M[k] = g; n += 1
    write_submission('data/best.csv', P, M); print('merged', n, 'bank', sum(map(len, M.values())))
