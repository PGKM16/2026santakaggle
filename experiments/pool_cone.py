"""E22: pooled two-step cone rebuild (the shape of the leader's wins, E20/E21). Per program:
  (1) equal-length alternatives: for each target w and each upper part U of its private cone (cone minus a part closed under operands, 1-4 values),
      all rebuilds of w with |U| new helpers from the other values (bin/cone2, shared tables, K per job). Shorter ones are taken at once.
  (2) for each value X with a private cone of >= 5: pool = new values of the alternatives that X could use (they read nothing of X's cone, X or its
      descendants and remove nothing of X's cone); rebuild X with one helper fewer than its cone from the other values plus the pool (bin/cone).
  (3) a hit = the alternatives whose values it uses (each equal length) + the X rebuild (one shorter): apply, place keeping the old order, referee.
usage: python experiments/pool_cone.py BANK.csv IDS_FILE OUT.jsonl [--jobs 3] [--rounds 3] [--pool 120] [--K 30] [--merge] [--all_w 0] [--drift SECS] [--limit SECS]
  --drift D (exp 38): an equal-length drift of D seconds (bin/gcp, E18 walk) before every round, so each round searches a different program of the same length;
  no early stop, every shorter program goes into data/best.csv at once. --limit: start no new puzzle or round after SECS."""
import argparse, collections, json, random, subprocess, sys, threading, time, zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from santa.core import load_puzzles, read_submission, write_submission, recipes_of, needed_recipes, is_valid
from santa.warm import warm_schedule
from santa.schedule import schedule
from santa.place import place as anneal_place
from tools.repair_sets import repair as engine_repair
from private_cones import cones
q = argparse.ArgumentParser(); q.add_argument('bank'); q.add_argument('ids'); q.add_argument('out'); q.add_argument('--jobs', type=int, default=3); q.add_argument('--rounds', type=int, default=3)
q.add_argument('--pool', type=int, default=120); q.add_argument('--K', type=int, default=30); q.add_argument('--umax', type=int, default=4); q.add_argument('--fmin', type=int, default=5)
q.add_argument('--merge', action='store_true'); q.add_argument('--all_w', type=int, default=0, help='1: also non-target values as w'); q.add_argument('--tag', default='pc'); q.add_argument('--seed', type=int, default=1); q.add_argument('--rep', type=float, default=90, help='seconds of engine repair for a hit no quick placer fits')
q.add_argument('--xparts', type=int, default=0, help='1: (E27) the receiving side may be any value X with a private cone: rebuild an upper part of its cone (1..xumax values) with one fewer, using the pool'); q.add_argument('--xumax', type=int, default=5)
q.add_argument('--release', type=int, default=0, help='1: (E28) X may also take over a shared operand v whose only other user u gets an equal-length alternative without v'); q.add_argument('--rmin', type=int, default=3)
q.add_argument('--joint', type=int, default=0, help='1: (E29) joint rebuild of X and the other user u of a shared operand v, u built from X\'s new helpers'); q.add_argument('--jmin', type=int, default=4); q.add_argument('--jK', type=int, default=400); q.add_argument('--jh5', type=int, default=0, help='1: also 5-helper rebuilds of X in joint jobs (~100 s per job)')
q.add_argument('--batch', type=int, default=0, help='E30: >0: instead of a random cap, split the pool into batches of this size for the tables; the 5-helper engine gets the whole pool as leaf-only values (JL jobs)')
q.add_argument('--drift', type=float, default=0); q.add_argument('--limit', type=float, default=1e9); a = q.parse_args(); T00 = time.time(); LOCK = threading.Lock()
P = load_puzzles('data/puzzles.csv'); B = read_submission(a.bank); ids = Path(a.ids).read_text().strip().split(','); T = Path('runs/pc_tmp'); T.mkdir(parents=True, exist_ok=True)
if a.drift and Path(a.out).exists():                    # restart: skip puzzles this pass (tag) has already finished
    fin = {r['k'] for r in map(json.loads, Path(a.out).open()) if r['tag'] == a.tag}; ids = [k for k in ids if k not in fin]
def users(R):
    us = collections.defaultdict(set)
    for v, r in R.items():
        for o in r[1:]: us[o].add(v)
    return us
def descf(us):
    memo = {}
    def d(v):
        if v not in memo:
            out, st = set(), [v]
            while st:
                for u in us[st.pop()]:
                    if u not in out: out.add(u); st.append(u)
            memo[v] = out
        return memo[v]
    return d
def upper_parts(R, c, umax=None):
    """U = c - D for every D closed under operands inside c (D stays, U is rebuilt), 1 <= |U| <= umax."""
    m = sorted(c); out = set()
    if len(m) > 12: return out
    for mask in range(1 << len(m)):
        D = {m[i] for i in range(len(m)) if mask >> i & 1}
        if any(o in c and o not in D for y in D for o in R[y][1:]): continue
        U = frozenset(c - D)
        if 1 <= len(U) <= (umax or a.umax): out.add(U)
    return out
def parse(path):
    L = path.read_text().split('\n') if path.exists() else []; res = []; i = 0
    while i < len(L):
        w = L[i].split(); i += 1
        if not w or w[0] != 'H': continue
        st = []
        while i < len(L) and L[i] and L[i][0].isdigit(): v, op, x, y = L[i].split(); st.append((int(v), op, int(x), int(y))); i += 1
        res.append((w[1], int(w[2]), int(w[3]), int(w[4]), st))
    return res
def place(p, prog, rec, save=None):
    for sd in range(10):
        g = warm_schedule(p, prog, rec, noise=0.3 * sd, seed=sd)
        if g is not None and is_valid(p, g): return g
    for sd in range(4):                                    # order + recipe annealing (santa/place.py)
        g = anneal_place(p, prog, rec, iters=60000, seed=sd)
        if g is not None and is_valid(p, g): return g
    g = schedule(p, rec, tries=200, seed=1)
    if g is not None and is_valid(p, g): return g
    if a.rep > 0:                                          # the engine's repair walk (tools/repair_sets.py)
        g, _ = engine_repair(p.id, prog, [sorted(rec)], a.rep, tmp=f'runs/rep_tmp/{save or p.id}')
        if g is not None and is_valid(p, g) and len(g) <= len(rec): return g
    if save:                                               # a shorter value set without a 48-register program: keep it for a later repair
        Path('runs/pc_unfit').mkdir(exist_ok=True); Path(f'runs/pc_unfit/{save}.json').write_text(json.dumps({str(v): x for v, x in rec.items()}))
    return None
def invs(t, a, L):
    """all b with t = a op b or t = b op a (1 <= b <= L)"""
    out = {t - a, a - t, t + a, t * a}
    if t % a == 0: out.add(t // a)
    if a % t == 0: out.add(a // t)
    return {b for b in out if 1 <= b <= L}
def mk(v, a_, b_):
    """a recipe (op, x, y) with v = x op y, or None"""
    for x, y in ((a_, b_), (b_, a_)):
        if x + y == v: return ('+', x, y)
        if x - y == v: return ('-', x, y)
        if x * y == v: return ('*', x, y)
        if y and x % y == 0 and x // y == v: return ('/', x, y)
    return None
def bridge(u, K, H, L, C1K, extra):
    """steps that rebuild u from K (old values) and H (new helpers of X) with <= extra new values; at least one H value used. None if none."""
    KH = K | H
    for y in H:                                            # u = y op b, b in K or H
        for b in invs(u, y, L):
            if b in KH: return [(u, *mk(u, y, b))]
    if extra < 1: return None
    for y in H:                                            # u = y op t, t in C1(K) (t = k op k')
        for t in invs(u, y, L):
            if t in C1K and t not in KH: return [(t, *C1K[t]), (u, *mk(u, y, t))]
    for a_ in K:                                           # u = a op t, t = y op k
        for t in invs(u, a_, L):
            if t in KH: continue
            for y in H:
                for k2 in invs(t, y, L):
                    if k2 in KH: return [(t, *mk(t, y, k2)), (u, *mk(u, a_, t))]
    return None
def joint(k, p, prog, R, C, us, desc, base, S, alts, rng, st, rnd):
    """E29: X (cone c) and the only other user u of a shared operand v of c are rebuilt together; u's new recipe uses X's new helpers.
    Frees c + v + cone(v) + cone(u); costs X's helpers + <= 1 extra value for u."""
    txt = []; info = {}
    for X, c in C.items():
        if len(c) < a.jmin or X in S: continue
        dX = desc(X); cX = c | {X}
        for v in sorted({o for y in cX for o in R[y][1:]} - c - S - dX - {X}):
            O = us[v] - cX
            if len(O) != 1: continue
            u = next(iter(O))
            if u in S or u in c: continue
            du = desc(u); cv = c | {v} | C.get(v, set()); cu = C.get(u, set()) - cv; removed = cv | cu; nfree = len(removed)
            if X in du or v in du: continue
            bad = removed | {X, u} | dX | du
            ok = [al for al in alts if al['w'] not in (X, u) and al['w'] not in removed and not (al['U'] & bad) and not (al['ops'] & bad) and not (al['new'] & bad)]
            pool = set().union(*(al['new'] for al in ok)) - base if ok else set()
            if len(pool) > a.pool: pool = set(rng.sample(sorted(pool), a.pool))
            keep = (base - removed - {X, u} - dX - du) | pool; F = dX | du | removed | {u}
            tg = f'j{len(info)}'; info[tg] = (X, v, u, removed, ok, pool, keep)
            txt.append(f"J {tg} {X} {nfree} {p.limit} {len(keep)} {len(F)}\n{' '.join(map(str, sorted(keep)))}\n{' '.join(map(str, sorted(F)))}\n")
    st['joint'] = len(info)
    if not info: return None
    fj, oj = T / f'{a.tag}_{k}_{rnd}_J.jobs', T / f'{a.tag}_{k}_{rnd}_J.out'; fj.write_text(''.join(txt)); oj.unlink(missing_ok=True); tj = time.time()
    subprocess.run(['bin/cone5', str(fj), str(oj), str(a.jh5), '0', str(a.jK)], capture_output=True); st['tJ'] = round(time.time() - tj)
    c1 = {}; nb = 0
    for tg, X, f, h, steps in parse(oj):
        X, v, u, removed, ok, pool, keep = info[tg]; H = {z[0] for z in steps} - {X}; extra = len(removed) - 1 - len(H)
        if extra < 0: continue
        if tg not in c1:                                     # C1 of the old values usable by u
            K0 = sorted(keep - pool); d = {}
            for i, x in enumerate(K0):
                for y in K0[i:]:
                    for t, r in ((x + y, ('+', x, y)), (y - x, ('-', y, x)), (x * y, ('*', x, y)), (y // x if y % x == 0 else 0, ('/', y, x))):
                        if 1 <= t <= p.limit and t not in d: d[t] = r
            c1[tg] = d
        Ku = keep | ({X} if X not in desc(u) else set())
        bs = bridge(u, Ku, H, p.limit, c1[tg], extra)
        if bs is None: continue
        nb += 1; allst = list(steps) + bs; used = {o for z in allst for o in z[2:]} & pool; chosen = []; cover = set()
        for al in sorted(ok, key=lambda al: -len(al['new'] & used)):
            if not (al['new'] & used - cover): continue
            if any(b['w'] == al['w'] for b in chosen) or al['U'] & ({o for z in allst for o in z[2:]} | set().union(*(b['ops'] for b in chosen))): continue
            chosen.append(al); cover |= al['new']
        if used - cover: continue
        rec = dict(R)
        for al in chosen:
            for x in al['U']: rec.pop(x, None)
            for x, op, y, z in al['steps']: rec[x] = (op, y, z)
        for x in removed: rec.pop(x, None)
        for x, op, y, z in allst: rec[x] = (op, y, z)
        try: rec = needed_recipes(p, rec)
        except KeyError: continue
        if len(rec) >= len(R): continue
        st['jhit'] = st.get('jhit', 0) + 1
        g = place(p, prog, rec, save=f'{k}_{len(rec)}_{tg}')
        if g is not None and len(g) < len(prog): st['applied'] += 1; st['moves'] = ['joint', len(removed), len(H), len(bs)]; return g
    st['bridges'] = nb
    return None
def cover_search(used, ok, sops, chosen, budget=2000):
    """supplying alternatives that together make every value of used, pairwise compatible (distinct w, no alternative removes an operand
    of the rebuild or of another chosen alternative); None if there is none within budget tries"""
    cnt = [0]
    def compat(al, ch):
        if any(b['w'] == al['w'] for b in ch): return False
        if al['U'] & (sops | set().union(*(b['ops'] for b in ch))): return False
        return not any(b['U'] & al['ops'] for b in ch)
    def rec(ch, cov):
        left = used - cov
        if not left: return ch
        cnt[0] += 1
        if cnt[0] > budget: return None
        u = min(left, key=lambda v: sum(v in al['new'] for al in ok))
        for al in sorted((al for al in ok if u in al['new']), key=lambda al: -len(al['new'] & left)):
            if compat(al, ch):
                r = rec(ch + [al], cov | al['new'])
                if r is not None: return r
        return None
    return rec(list(chosen), set().union(*(b['new'] for b in chosen)) if chosen else set())
def one_round(k, prog, rnd):
    p = P[k]; S = set(p.starts); TT = set(p.targets); R = needed_recipes(p, recipes_of(p, prog)); _, C = cones(p, None, R); us = users(R); desc = descf(us)
    base = set(R) | S; st = dict(wjobs=0, alts=0, X=0, pool=0, hits=0, applied=0); t0 = time.time()
    relc = collections.defaultdict(set)                    # E28: u -> shared operands v that u alone keeps from joining some X's cone
    if a.release:
        for X, c in C.items():
            if len(c) < a.rmin or X in S: continue
            dX = desc(X); cX = c | {X}
            for v in {o for y in cX for o in R[y][1:]} - c - S - dX - {X}:
                O = us[v] - cX
                if len(O) == 1 and C.get(next(iter(O))): relc[next(iter(O))].add(v)
    W = [w for w in R if C[w] and (w in TT or a.all_w or w in relc)]; jobs = []; txt = []
    for w in W:                                            # tables per w (without w and its descendants); each job excludes only its part U
        dw = desc(w); Us = upper_parts(R, C[w])
        if not Us: continue
        bw = base - dw - {w}; txt.append(f"B {k} {p.limit} {len(bw)}\n{' '.join(map(str, sorted(bw)))}\n")
        for U in Us:
            for v in [None] + sorted(relc.get(w, ())):     # with v: alternatives that do not use v (release jobs)
                if v in U: continue
                E = U | ({v} if v else set()); F = dw | E; jobs.append((w, U)); txt.append(f"Q {len(jobs) - 1} {w} {len(U)} {p.limit} {len(E)} {len(F)}\n{' '.join(map(str, sorted(E)))}\n{' '.join(map(str, sorted(F)))}\n")
    st['wjobs'] = len(jobs); fa, oa = T / f'{a.tag}_{k}_{rnd}_A.jobs', T / f'{a.tag}_{k}_{rnd}_A.out'; fa.write_text(''.join(txt)); oa.unlink(missing_ok=True)
    subprocess.run(['bin/cone4', str(fa), str(oa), '0', '1', str(a.K)], capture_output=True)
    alts = []
    for tg, w, f, h, steps in parse(oa):
        w_, U = jobs[int(tg)]; new = {s[0] for s in steps if s[0] != w_}; ops = {o for s in steps for o in s[2:]}
        if h < len(U):                                     # shorter rebuild of w: take it
            rec = {v: x for v, x in R.items() if v not in U}
            for v, op, x, y in steps: rec[v] = (op, x, y)
            g = place(p, prog, needed_recipes(p, rec))
            if g is not None and len(g) < len(prog): st['direct'] = True; return g, st
            continue
        alts.append(dict(w=w_, U=U, steps=steps, new=new, ops=ops))
    st['alts'] = len(alts); st['tA'] = round(time.time() - t0); rng = random.Random(a.seed * 7919 + rnd); xj = []; info = {}; spec = {}
    for X, c in sorted(C.items(), key=lambda z: -len(z[1])):
        if len(c) < a.fmin: continue
        dX = desc(X); bad = c | {X} | dX
        ok = [al for al in alts if al['w'] != X and al['w'] not in c and not (al['U'] & bad) and not (al['ops'] & bad) and not (al['new'] & bad)]
        pool = set().union(*(al['new'] for al in ok)) - base if ok else set()
        if not pool: continue
        st['X'] += 1; st['pool'] += len(pool); Fx = ' '.join(map(str, sorted(dX | c)))
        if a.batch:                                         # E30: every pool value is in the tables of one batch and a leaf in all
            pl = sorted(pool); rng.shuffle(pl); chunks = [set(pl[i:i + a.batch]) for i in range(0, len(pl), a.batch)]
        else:
            if len(pool) > a.pool: pool = set(rng.sample(sorted(pool), a.pool)); st['cut'] = True
            chunks = [pool]
        for ch in chunks:
            keep = (base - c - {X} - dX) | ch; tg = f'x{len(xj)}'; info[tg] = (X, c, ok, pool); leaves = sorted(pool - ch); spec[tg] = (X, c, keep, dX | c, leaves)
            jl = f"J {tg} {X} {len(c)} {p.limit} {len(keep)} {len(dX | c)}\n{' '.join(map(str, sorted(keep)))}\n{Fx}\n"
            six = None if len(c) < 6 else (jl if not leaves else f"JL {tg} {X} {len(c)} {p.limit} {len(keep)} {len(dX | c)} {len(leaves)}\n{' '.join(map(str, sorted(keep)))}\n{Fx}\n{' '.join(map(str, leaves))}\n")
            xj.append((len(c), jl, six))
    if a.release:                                           # E28: release a shared operand v of X's cone (seen in 3 of 4 leader wins we missed: 0287, 0321, 0403)
        nr = 0
        for X, c in C.items():
            if len(c) < a.rmin or X in S: continue
            dX = desc(X); cX = c | {X}
            for v in sorted({o for y in cX for o in R[y][1:]} - c - S - dX - {X}):
                O = us[v] - cX
                if len(O) != 1: continue
                u = next(iter(O)); cv = c | {v} | C.get(v, set()); bad = cv | {X} | dX
                rel = next((al for al in alts if al['w'] != X and al['w'] not in cv and (al['w'] == u or u in al['U']) and v not in al['ops'] and v not in al['U']
                            and not (al['U'] & bad) and not (al['ops'] & bad) and not (al['new'] & bad)), None)
                if rel is None: continue
                ok = [al for al in alts if al['w'] != X and al['w'] not in cv and not (al['U'] & bad) and not (al['ops'] & bad) and not (al['new'] & bad)]
                pool = (set().union(*(al['new'] for al in ok)) - base) | rel['new']
                if len(pool) > a.pool: pool = set(rng.sample(sorted(pool - rel['new']), max(0, a.pool - len(rel['new'])))) | rel['new']
                keep = (base - cv - {X} - dX) | pool; tg = f'r{len(info)}'; info[tg] = (X, cv, ok, pool, rel); nr += 1
                jl = f"J {tg} {X} {len(cv)} {p.limit} {len(keep)} {len(dX | cv)}\n{' '.join(map(str, sorted(keep)))}\n{' '.join(map(str, sorted(dX | cv)))}\n"; xj.append((len(cv), jl, jl if len(cv) >= 6 else None))
        st['rel'] = nr
    if a.joint:
        g = joint(k, p, prog, R, C, us, desc, base, S, alts, rng, st, rnd)
        if g is not None: return g, st
    xp = []                                                 # E27: upper parts of any value's cone, rebuilt with one value fewer from base + pool
    if a.xparts:
        for X, c in C.items():
            if not c or X in S: continue
            dX = desc(X); bad = c | {X} | dX
            ok = [al for al in alts if al['w'] != X and al['w'] not in c and not (al['U'] & bad) and not (al['ops'] & bad) and not (al['new'] & bad)]
            pool = set().union(*(al['new'] for al in ok)) - base if ok else set()
            if not pool: continue
            if len(pool) > a.pool: pool = set(rng.sample(sorted(pool), a.pool))
            Us = [U for U in upper_parts(R, c, a.xumax) if not (U == c and len(c) >= a.fmin)]
            if not Us: continue
            bx = (base - {X} - dX) | pool; bt = 'b' if max(map(len, Us)) <= 3 else 'B'   # b: cone5 without the C2 table (enough for <= 2 new helpers)
            xp.append(f"{bt} {k} {p.limit} {len(bx)}\n{' '.join(map(str, sorted(bx)))}\n")
            for U in Us:
                tg = f'p{len(info)}'; info[tg] = (X, set(U), ok, pool); F = dX | set(U) | {X}
                xp.append(f"Q {tg} {X} {len(U)} {p.limit} {len(U)} {len(F)}\n{' '.join(map(str, sorted(U)))}\n{' '.join(map(str, sorted(F)))}\n"); st['xparts'] = st.get('xparts', 0) + 1
    if not xj and not xp: return None, st
    fb, ob = T / f'{a.tag}_{k}_{rnd}_B.jobs', T / f'{a.tag}_{k}_{rnd}_B.out'; fb.write_text(''.join(j for _, j, _ in xj)); ob.unlink(missing_ok=True)
    if xj: subprocess.run(['bin/cone4', str(fb), str(ob), '0', '0'], capture_output=True)   # <= 4 new helpers, all cones
    if xp:
        fx = T / f'{a.tag}_{k}_{rnd}_P.jobs'; fx.write_text(''.join(xp)); tx = time.time()
        subprocess.run(['bin/cone5', str(fx), str(ob), '0', '0'], capture_output=True); st['tP'] = round(time.time() - tx)
    f6 = ''.join(x for _, _, x in xj if x)
    if f6:                                                 # 5 new helpers: bin/conefast (engine session, src/conefast.cpp), all old values (FRAC 1.0)
        f6p = T / f'{a.tag}_{k}_{rnd}_B6.jobs'; o6 = T / f'{a.tag}_{k}_{rnd}_B6.out'; f6p.write_text(f6); o6.unlink(missing_ok=True)
        subprocess.run(['bin/conefast', str(f6p), str(o6), '1.0', str(a.seed), '0', '1'], capture_output=True)
        if o6.exists():
            with ob.open('a') as f: f.write(o6.read_text())
    st['tB'] = round(time.time() - t0) - st['tA']
    def apply_hits(ob):
        retry = {}
        for tg, X, f, h, steps in parse(ob):
            X, c, ok, pool = info[tg][:4]; forced = info[tg][4] if len(info[tg]) > 4 else None; st['hits'] += 1
            used = {o for s in steps for o in s[2:]} & pool; sops = {o for s in steps for o in s[2:]}
            chosen = cover_search(used, ok, sops, [forced] if forced else [])   # E30: search over combinations (the greedy order failed on 0069)
            if chosen is None and tg in spec and tg.count('r') < 2:            # E30: retry without the old values the needed supplying moves remove
                conf = set().union(*(al['U'] for al in ok if al['new'] & used)) & sops
                if conf: retry.setdefault(tg, set()).update(conf)
            if chosen is None:
                st['nocover'] = st.get('nocover', 0) + 1; Path('runs/pc_nocover').mkdir(exist_ok=True)
                Path(f'runs/pc_nocover/{k}_{tg}_{st["nocover"]}.json').write_text(json.dumps({'used': sorted(used), 'sops': sorted(sops), 'steps': steps, 'alts': [{x: sorted(al[x]) if isinstance(al[x], (set, frozenset)) else al[x] for x in ('w', 'U', 'ops', 'new')} for al in ok if al['new'] & used]}))
                continue
            rec = dict(R)
            for al in chosen:
                for v in al['U']: rec.pop(v, None)
                for v, op, x, y in al['steps']: rec[v] = (op, x, y)
            for v in c: rec.pop(v, None)
            for v, op, x, y in steps: rec[v] = (op, x, y)
            try: rec = needed_recipes(p, rec)
            except KeyError: continue
            g = place(p, prog, rec, save=f'{k}_{len(rec)}_{tg}')
            if g is None: st['unfit'] = st.get('unfit', 0) + 1
            if g is not None and len(g) < len(prog): st['applied'] += 1; st['moves'] = [len(al['U']) for al in chosen] + [f, h]; return g, st
        if retry:                                              # one more engine pass on the conflicted jobs; their hits go through the same apply step
            rj, r6 = [], []
            for tg, conf in retry.items():
                X, c, keep, F, leaves = spec[tg]; keep = keep - conf; nt = f'{tg}r{len(conf)}'; info[nt] = info[tg]; spec[nt] = (X, c, keep, F, leaves)
                hd = f"{nt} {X} {len(c)} {p.limit} {len(keep)} {len(F)}"; ks, fs = ' '.join(map(str, sorted(keep))), ' '.join(map(str, sorted(F)))
                rj.append(f"J {hd}\n{ks}\n{fs}\n")
                if len(c) >= 6: r6.append(f"JL {hd} {len(leaves)}\n{ks}\n{fs}\n{' '.join(map(str, leaves))}\n" if leaves else f"J {hd}\n{ks}\n{fs}\n")
            st['retry'] = st.get('retry', 0) + len(rj); fr, orr = T / f'{a.tag}_{k}_{rnd}_R.jobs', T / f'{a.tag}_{k}_{rnd}_R.out'; orr.unlink(missing_ok=True)
            fr.write_text(''.join(rj)); subprocess.run(['bin/cone4', str(fr), str(orr), '0', '0'], capture_output=True)
            if r6:
                f6p, o6 = T / f'{a.tag}_{k}_{rnd}_R6.jobs', T / f'{a.tag}_{k}_{rnd}_R6.out'; f6p.write_text(''.join(r6)); o6.unlink(missing_ok=True)
                subprocess.run(['bin/conefast', str(f6p), str(o6), '1.0', str(a.seed), '0', '1'], capture_output=True)
                if o6.exists():
                    with orr.open('a') as f_: f_.write(o6.read_text())
            return apply_hits(orr)
        return None, st
    return apply_hits(ob)
def drift(k, prog, sd):                                    # as in drift_cone.py: another program of the same length (or shorter), or prog itself
    t = T / f'{a.tag}_{k}_{sd}_d'; Path(f'{t}.cfg').write_text('c deep=1 h=1 M=200 shi=40 slo=0.01 plan=5 rhs=0.2 bt=0.0004 shr=0 warm=2 to=1\n')
    Path(f'{t}.jobs').write_text(f'J {k} {a.drift} {sd} {len(prog)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in prog)); o = Path(f'{t}.out'); o.unlink(missing_ok=True)
    subprocess.run(['bin/gcp', '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(a.drift), '--cyc', str(a.drift), '--repair', '1', '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', str(o)], capture_output=True)
    L = o.read_text().split('\n') if o.exists() else []; g = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])] if L and L[0].startswith('R ') else None
    return g if g is not None and is_valid(P[k], g) and len(g) <= len(prog) else prog
def store(k, g):
    with LOCK:
        M = read_submission('data/best.csv')
        if len(g) < len(M[k]) and is_valid(P[k], g): old = len(M[k]); M[k] = g; write_submission('data/best.csv', P, M); print('** NEW BEST', k, old, '->', len(g), 'bank', sum(map(len, M.values())), flush=True)
def work(k):
    cur = B[k]; t0 = time.time(); log = []
    for r in range(a.rounds):
        if time.time() - T00 > a.limit: break
        if a.drift:
            d = drift(k, cur, a.seed * 1000 + zlib.crc32(k.encode()) % 1000 + r); mv = len(set(recipes_of(P[k], d)) - set(recipes_of(P[k], cur))); win = len(d) < len(cur); cur = d
            if win: store(k, cur)
        g, st = one_round(k, cur, r); log.append(st)
        if a.drift: st['moved'] = mv
        if g is None:
            if a.drift: continue
            break
        if a.drift: store(k, g)
        cur = g; print(k, 'round', r, len(B[k]), '->', len(g), st, flush=True)
    if not log: return k, cur
    rec = dict(k=k, tag=a.tag, old=len(B[k]), new=len(cur), secs=round(time.time() - t0), rounds=log, p=cur if len(cur) < len(B[k]) else None)
    with open(a.out, 'a') as f: f.write(json.dumps(rec, separators=(',', ':')) + '\n')
    print(k, len(B[k]), '->', len(cur), f'{rec["secs"]} s', log[-1], flush=True)
    return k, cur
with ThreadPoolExecutor(a.jobs) as ex: res = dict(ex.map(work, ids))
print('improved', sum(len(res[k]) < len(B[k]) for k in ids), 'of', len(ids), 'saved', sum(len(B[k]) - len(res[k]) for k in ids), flush=True)
if a.merge:
    M = read_submission('data/best.csv'); n = 0
    for k, g in res.items():
        if len(g) < len(M[k]) and is_valid(P[k], g): M[k] = g; n += 1
    write_submission('data/best.csv', P, M); print('merged', n, 'bank', sum(map(len, M.values())))
