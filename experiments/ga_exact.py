"""Exact recombination of two or more value sets with CP-SAT: all triangles a+b=c, a*b=c among the union are allowed, not only the recipes used.
 mode core : old bank -> present bank pairs: smallest edit (values added + dropped) of the OLD program that already saves >= 1 instruction,
             i.e. how much of the observed difference is essential and how much neutral drift
 mode mix  : min length over the union of the present bank, the old bank and all pool programs of the puzzle (crossover of public lineages)
usage: python experiments/ga_exact.py core|mix N SECS_PER_PUZZLE [OFFSET]   -> runs/ga_exact_MODE.jsonl"""
import json, random, sys, collections
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ortools.sat.python import cp_model
from santa.core import load_puzzles, read_submission, needed_recipes, recipes_of
P = load_puzzles('data/puzzles.csv'); V = lambda k, g: list(needed_recipes(P[k], recipes_of(P[k], g)))
def triangles(U):
    S = set(U); vs = sorted(S); T = []
    for i, a in enumerate(vs):
        for b in vs[i:]:
            if a + b in S: T.append((a, b, a + b))
            if a > 1 and a * b in S: T.append((a, b, a * b))
    return T
def solve(k, U, A, secs, edit, H=None):
    """edit=False: min |set|; edit=True: min symmetric difference to A subject to |set| <= |A| - 1"""
    st = set(P[k].starts); U = set(U) | st; tg = set(P[k].targets) - st; m = cp_model.CpModel(); x = {v: 1 if v in st or v in tg else m.new_bool_var('') for v in U}
    lev = {v: 0 if v in st else m.new_int_var(1, len(U), '') for v in U}; D = collections.defaultdict(list)
    for a, b, c in triangles(U):
        for v, p, q in ((c, a, b), (a, b, c), (b, a, c)) if a != b else ((c, a, b),):
            if v in st: continue
            d = m.new_bool_var(''); D[v].append(d)
            for y in (p, q):
                if y in st: continue
                m.add_implication(d, x[y]) if type(x[y]) is not int else None; m.add(lev[v] >= lev[y] + 1).only_enforce_if(d)
    for v in U - st - {1}: m.add_bool_or(D[v] + ([x[v].Not()] if type(x[v]) is not int else [])) if D[v] or type(x[v]) is not int else None
    # 1 = x / x is always available, so it needs no derivation
    H = set(H) if H else None; fr = [v for v in U if type(x[v]) is not int]; size = sum(x[v] for v in fr) + len(tg); A = set(A)
    for v in fr: m.add_hint(x[v], v in (H or A))
    if edit: m.add(size <= len(A) - 1); m.minimize(sum((1 - x[v]) if v in A else x[v] for v in fr))
    else: m.minimize(size)
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = secs; s.parameters.num_workers = 1; r = s.solve(m)
    if r not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return s.status_name(r), None, None, s.best_objective_bound
    return s.status_name(r), int(s.objective_value), [v for v in U - st if type(x[v]) is int or s.value(x[v])], s.best_objective_bound
def job(z):
    mode, k, A, U, secs, H = z; r = solve(k, U, A, secs, mode == 'core', H); assert r[0] != 'INFEASIBLE', k; return dict(k=k, a=len(A), union=len(set(U)), status=r[0], obj=r[1], bound=r[3], S=r[2])
if __name__ == '__main__':
    mode, N, secs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); off = int(sys.argv[4]) if len(sys.argv) > 4 else 0; B = read_submission('data/best.csv'); O = read_submission('runs/bank_124127.csv'); ids = sorted(k for k in P if len(P[k].targets) >= 28); J = []
    pool = collections.defaultdict(list)
    if mode == 'mix':
        for l in open('runs/pool.jsonl'): r = json.loads(l); pool[r['k']].append(r['p'])
    else: ids = [k for k in ids if len(B[k]) < len(O[k])]
    random.Random(7).shuffle(ids)
    for k in ids[off:off + N]:
        b, o = V(k, B[k]), V(k, O[k]); U = set(b) | set(o)
        for g in pool[k]: U |= set(V(k, g))
        J.append((mode, k, o if mode == 'core' else b, sorted(U), secs, b))
    R = []
    with ProcessPoolExecutor(4) as ex, open(f'runs/ga_exact_{mode}.jsonl', 'a') as f:
        for r in ex.map(job, J):
            R.append(r); f.write(json.dumps(r) + '\n'); f.flush(); full = '' if mode == 'mix' else f"full difference {len(set(V(r['k'], O[r['k']])) ^ set(V(r['k'], B[r['k']])))}"
            print(r['k'], 'from', r['a'], 'union', r['union'], r['status'], 'obj', r['obj'], 'bound', r['bound'], full, '** SHORTER' if mode == 'mix' and r['obj'] and r['obj'] < r['a'] else '', flush=True)
