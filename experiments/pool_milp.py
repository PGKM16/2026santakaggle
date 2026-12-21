"""Exp 15: candidate-pool MILP (column generation). Exact optimisation instead of annealing.
Pool U = values of every program lineage we hold for the puzzle (+ bridges). Every recipe a o b = v inside U is
enumerated; HiGHS solves min #values s.t. every target is built, each chosen value has a chosen recipe whose
operands are chosen, no cyclic support (lazy cuts). Warm-started from the best program, so the answer is never
worse. Column generation: after each solve, add "bridges" = values w one op away from the pool (w = a o b) such
that some needed value v (target or shared) = x o w with x in the pool, i.e. alternative 2-op routes; re-solve.
The optimum is scheduled into 48 registers and replayed by the referee.

usage: python experiments/pool_milp.py ID1,ID2,.. [ROUNDS] [SECS_PER_SOLVE]
"""
import csv, sys, time, collections
from pathlib import Path
import highspy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, needed_recipes, recipes_of, replay, apply_op
from santa.schedule import schedule

csv.field_size_limit(1 << 30)
import os
SOLVER = os.environ.get('SOLVER', 'cpsat')
D = 'data/raw/santa-2026-dag-lns-programs/'
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
LIN = {'best': B}
for name, f in (('20nov', D + 'frontier_20nov.csv'), ('22nov', D + 'frontier_22nov.csv'), ('dag_ours', D + 'our_programs.csv'),
                ('public', D + 'public_frontier.csv'), ('sota', 'data/raw/santa-2026-sota-portfolio-programs/best_programs.csv')):
    try: LIN[name] = read_submission(f)
    except Exception as e: print('skip', name, e)


def lineage_values(p, k):
    U = set(p.starts); seen = set()
    for name, L in LIN.items():
        prog = L.get(k)
        if not prog: continue
        try: replay(p, prog)
        except Exception: continue
        vs = frozenset(needed_recipes(p, recipes_of(p, prog)))
        if vs in seen: continue
        seen.add(vs); U |= vs
    return U, len(seen)


def recipes_in(U, S):
    L = sorted(U); H = set(L); out = []
    for i, a in enumerate(L):
        for b in L[i:]:
            for op, v, x, y in (('+', a + b, a, b), ('-', b - a, b, a), ('*', a * b, a, b)):
                if v in H and v not in S and v != x and v != y: out.append((v, op, x, y))
            q = b // a
            if b % a == 0 and q in H and q not in S and q not in (a, b): out.append((q, '/', b, a))
    return out


def inv(t, a, lim):
    out = []
    if t > a: out.append(t - a)
    if t + a <= lim: out.append(t + a)
    if a > t: out.append(a - t)
    if t % a == 0: out.append(t // a)
    if t * a <= lim: out.append(t * a)
    if a % t == 0: out.append(a // t)
    return out


def bridges(p, X, need, U, cap=6000):
    """values w = a o b (a, b in X) with some needed v (target or shared) = x o w (x in X), w not in U.
    Returns new values and exactly two recipes per use: w = a o b, v = x o w."""
    lim = p.limit; Xl = sorted(X); d1 = {}
    for i, a in enumerate(Xl):
        for b in Xl[i:]:
            for op, v, l, r in (('+', a + b, a, b), ('-', b - a, b, a), ('*', a * b, a, b), ('/', b // a, b, a)):
                if op == '/' and b % a: continue
                if 1 <= v <= lim and v not in U and v not in d1: d1[v] = (op, l, r)
    new, rec = set(), set()
    for v in need:
        for x in Xl:
            for w in inv(v, x, lim):
                if w not in d1 or w == v: continue
                for op in '+-*/':
                    for l, r in ((x, w), (w, x)):
                        if apply_op(op, l, r) == v: rec.add((v, op, l, r))
                new.add(w); op, l, r = d1[w]; rec.add((w, op, l, r))
        if len(new) > cap: break
    return new, rec


def solve(p, U, warm, time_limit, extra=()):
    """MILP with Miller-Tucker-Zemlin ordering (no cycles possible): position q_v in [0, nV];
    a chosen recipe r for v from operand o forces q_v >= q_o + 1."""
    S = set(p.starts); R = sorted(set(recipes_in(U, S)) | set(extra))
    U = U | {r[0] for r in extra}
    vals = sorted(U - S); vi = {v: i for i, v in enumerate(vals)}; nV, nR = len(vals), len(R)
    h = highspy.Highs(); h.setOptionValue('output_flag', False); h.setOptionValue('time_limit', float(time_limit))
    h.setOptionValue('threads', 1); h.setOptionValue('mip_rel_gap', 0.0)
    inf = highspy.kHighsInf; M = float(nV + 1)
    # columns: x_v [0,nV), y_r [nV, nV+nR), q_v [nV+nR, 2nV+nR)
    nC = 2 * nV + nR
    lo = np.zeros(nC); hi = np.ones(nC); hi[nV + nR:] = M
    h.addVars(nC, lo, hi)
    h.changeColsCost(nV, np.arange(nV, dtype=np.int32), np.ones(nV))
    h.changeColsIntegrality(nV + nR, np.arange(nV + nR, dtype=np.int32), np.ones(nV + nR, dtype=np.uint8))
    for t in set(p.targets) - S: h.changeColBounds(vi[t], 1, 1)
    into = collections.defaultdict(list)
    for r, (v, op, a, b) in enumerate(R):
        into[v].append(r)
        for o in {a, b}:
            if o in S: continue
            h.addRow(-inf, 0, 2, np.array([nV + r, vi[o]], dtype=np.int32), np.array([1.0, -1.0]))      # y_r <= x_o
            # q_v - q_o - M*y_r >= 1 - M
            h.addRow(1 - M, inf, 3, np.array([2 * 0 + nV + nR + vi[v], nV + nR + vi[o], nV + r], dtype=np.int32), np.array([1.0, -1.0, -M]))
    for v in vals:
        idx = [vi[v]] + [nV + r for r in into[v]]
        h.addRow(-inf, 0, len(idx), np.array(idx, dtype=np.int32), np.array([1.0] + [-1.0] * len(into[v])))
    ri = {(v, op, a, b): r for r, (v, op, a, b) in enumerate(R)}
    # warm start: best DAG in its program order
    x0 = np.zeros(nC); order = list(warm)
    for pos, v in enumerate(order):
        op, a, b = warm[v]; x0[vi[v]] = 1; x0[nV + nR + vi[v]] = pos + 1
        key = (v, op, a, b) if (v, op, a, b) in ri else (v, op, b, a)
        if key in ri: x0[nV + ri[key]] = 1
    sol0 = highspy.HighsSolution(); sol0.col_value = list(x0); sol0.value_valid = True; h.setSolution(sol0)
    h.run()
    info = h.getInfo(); sol = h.getSolution().col_value
    X = {vals[i] for i in range(nV) if sol[i] > 0.5}; Y = [R[r] for r in range(nR) if sol[nV + r] > 0.5]
    have = set(S); chosen = {}; changed = True
    while changed:
        changed = False
        for (v, op, a, b) in Y:
            if v not in have and a in have and b in have and v in X: have.add(v); chosen[v] = (op, a, b); changed = True
    if X - have: return None, nR, 0, None
    return chosen, nR, 0, info.mip_gap


def solve_cpsat(p, U, warm, time_limit, extra=(), workers=4):
    """CP-SAT: x_v, y_r booleans, position q_v; y_r => operands chosen and earlier; chosen v => some recipe."""
    from ortools.sat.python import cp_model
    S = set(p.starts); R = sorted(set(recipes_in(U, S)) | set(extra))
    U = U | {r[0] for r in extra}
    vals = sorted(U - S); nV, nR = len(vals), len(R)
    m = cp_model.CpModel()
    x = {v: m.NewBoolVar('') for v in vals}; q = {v: m.NewIntVar(1, nV, '') for v in vals}
    y = [m.NewBoolVar('') for _ in R]
    for t in set(p.targets) - S: m.Add(x[t] == 1)
    into = collections.defaultdict(list)
    for r, (v, op, a, b) in enumerate(R):
        into[v].append(y[r]); m.AddImplication(y[r], x[v])
        for o in {a, b}:
            if o in S: continue
            m.AddImplication(y[r], x[o]); m.Add(q[v] >= q[o] + 1).OnlyEnforceIf(y[r])
    for v in vals: m.AddBoolOr([x[v].Not()] + into[v])
    m.Minimize(sum(x.values()))
    ri = {(v, op, a, b): r for r, (v, op, a, b) in enumerate(R)}
    pos = {v: i + 1 for i, v in enumerate(warm)}
    for v in vals: m.AddHint(x[v], v in warm); m.AddHint(q[v], pos.get(v, nV))
    hinted = set()
    for v, (op, a, b) in warm.items():
        key = (v, op, a, b) if (v, op, a, b) in ri else (v, op, b, a)
        if key in ri: hinted.add(ri[key])
    for r in range(nR): m.AddHint(y[r], r in hinted)
    sv = cp_model.CpSolver(); sv.parameters.max_time_in_seconds = time_limit; sv.parameters.num_workers = workers; sv.parameters.repair_hint = True
    st = sv.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None, nR, 0, None
    chosen = {}; have = set(S); Y = [R[r] for r in range(nR) if sv.Value(y[r])]; X = {v for v in vals if sv.Value(x[v])}
    changed = True
    while changed:
        changed = False
        for (v, op, a, b) in Y:
            if v not in have and a in have and b in have and v in X: have.add(v); chosen[v] = (op, a, b); changed = True
    if X - have: return None, nR, 0, None
    bound = sv.BestObjectiveBound()
    return chosen, nR, 0, (len(chosen) - bound) / max(1, len(chosen))


def run(k, rounds, secs):
    p = P[k]; S = set(p.starts); t0 = time.time()
    best = needed_recipes(p, recipes_of(p, B[k])); L0 = len(B[k])
    U, nlin = lineage_values(p, k)
    log = [f"{k}: best {L0}, lineages {nlin}, |U| {len(U)}"]
    warm = best; cur = len(best); extra = set()
    for rd in range(rounds + 1):
        if rd > 0:
            X = set(warm) | S
            serves = collections.Counter()
            for t in set(p.targets) - S:
                st, seen = [t], set()
                while st:
                    v = st.pop()
                    if v in seen or v in S: continue
                    seen.add(v); st += [warm[v][1], warm[v][2]]
                serves.update(seen)
            need = [v for v in warm if v in set(p.targets) or serves[v] >= 2]
            new, rec = bridges(p, X, need, U | {r[0] for r in extra}); extra |= rec
            log.append(f"  round {rd}: +{len(new)} bridges, {len(rec)} recipes")
        chosen, nR, cuts, gap = (solve_cpsat if SOLVER == 'cpsat' else solve)(p, U, warm, secs, extra)
        if chosen is None: log.append(f"  solve failed (cuts {cuts})"); break
        log.append(f"    recipes {nR}, cuts {cuts}, MILP {len(chosen)} (gap {gap:.3f})  {time.time() - t0:.0f}s")
        if len(chosen) < cur: warm = chosen; cur = len(chosen)
    prog = schedule(p, warm, tries=64) if cur < L0 else None
    ok = None
    if prog:
        try: ok = replay(p, prog)
        except Exception as e: ok = f'replay error {e}'
    log.append(f"  RESULT {k}: {L0} -> {cur} ({cur - L0:+d}); scheduled {len(prog) if prog else None}, referee {ok}")
    return k, L0, cur, prog, '\n'.join(log)


def main():
    ids = sys.argv[1].split(','); rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 2; secs = float(sys.argv[3]) if len(sys.argv) > 3 else 120
    from multiprocessing import Pool
    with Pool(1 if SOLVER == 'cpsat' else min(4, len(ids))) as pool:
        for k, L0, cur, prog, log in pool.imap_unordered(lambda_run, [(k, rounds, secs) for k in ids]):
            print(log, flush=True)
            if prog and len(prog) < L0:
                Path('runs').mkdir(exist_ok=True)
                import json
                with open('runs/pool_milp_found.csv', 'a', newline='') as f: csv.writer(f).writerow([k, json.dumps(prog)])


def lambda_run(a): return run(*a)


if __name__ == '__main__':
    main()
