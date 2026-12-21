"""Exp 9: exact union crossover. For a puzzle, take the union U of the value sets of several lineages, enumerate EVERY
recipe a∘b = v with a, b, v in U, and solve min Σ x_v s.t. targets selected, each selected value has a selected recipe
whose operands are selected, no cyclic support (lazy cuts). Then schedule into 48 registers and replay.

usage: python experiments/union_milp.py N [--ids a,b,...]
"""
import sys, time, random, collections
from pathlib import Path
import highspy
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, needed_recipes, recipes_of, replay
from santa.schedule import schedule

D = 'data/raw/santa-2026-dag-lns-programs/'
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
LINEAGES = {'best': B, '22nov': read_submission(D + 'frontier_22nov.csv'), '20nov': read_submission(D + 'frontier_20nov.csv')}


def recipes_in(U, starts, lim):
    """every (v, op, a, b) with a, b, v in U, v not a start"""
    S = set(starts); L = sorted(U); H = set(L); out = []
    for i, a in enumerate(L):
        for b in L[i:]:
            for op, v, x, y in (('+', a + b, a, b), ('-', b - a, b, a), ('*', a * b, a, b)):
                if v in H and v not in S and v != x and v != y: out.append((v, op, x, y))
            if b % a == 0 and b // a in H and b // a not in S and b // a not in (a, b): out.append((b // a, '/', b, a))
    return out


def solve_union(p, progs, time_limit=60):
    S = set(p.starts)
    U = set(S)
    for prog in progs:
        U |= set(needed_recipes(p, recipes_of(p, prog)))
    R = recipes_in(U, p.starts, p.limit)
    vals = sorted(U - S); vi = {v: i for i, v in enumerate(vals)}; nV, nR = len(vals), len(R)
    h = highspy.Highs(); h.setOptionValue('output_flag', False); h.setOptionValue('time_limit', float(time_limit))
    inf = highspy.kHighsInf
    # variables: x_v (0..nV-1), y_r (nV..nV+nR-1)
    for i in range(nV):
        h.addVar(0, 1); h.changeColCost(i, 1.0)
    for r in range(nR):
        h.addVar(0, 1)
    h.changeColsIntegrality(nV + nR, np.arange(nV + nR, dtype=np.int32), np.ones(nV + nR, dtype=np.uint8))
    for t in set(p.targets) - S:
        h.changeColBounds(vi[t], 1, 1)
    into = collections.defaultdict(list)
    for r, (v, op, a, b) in enumerate(R):
        into[v].append(r)
        for o in {a, b}:
            if o not in S:   # y_r <= x_o
                h.addRow(-inf, 0, 2, np.array([nV + r, vi[o]], dtype=np.int32), np.array([1.0, -1.0]))
    for v in vals:           # x_v <= Σ y_r
        idx = [vi[v]] + [nV + r for r in into[v]]
        h.addRow(-inf, 0, len(idx), np.array(idx, dtype=np.int32), np.array([1.0] + [-1.0] * len(into[v])))
    cuts = 0
    while True:
        h.run()
        sol = h.getSolution().col_value
        X = {vals[i] for i in range(nV) if sol[i] > 0.5}; Y = [R[r] for r in range(nR) if sol[nV + r] > 0.5]
        # forward closure from the starts through chosen recipes
        have = set(S); chosen = {}; changed = True
        while changed:
            changed = False
            for (v, op, a, b) in Y:
                if v not in have and a in have and b in have and v in X:
                    have.add(v); chosen[v] = (op, a, b); changed = True
        C = X - have
        if not C:
            return chosen, len(U), nR, cuts
        # cut: some value of C must get a recipe whose operands lie outside C
        enter = [nV + r for r, (v, op, a, b) in enumerate(R) if v in C and a not in C and b not in C]
        w = vi[next(iter(C))]
        idx = [w] + enter
        h.addRow(-inf, 0, len(idx), np.array(idx, dtype=np.int32), np.array([1.0] + [-1.0] * len(enter)))
        cuts += 1


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    ids = sys.argv[sys.argv.index('--ids') + 1].split(',') if '--ids' in sys.argv else None
    if not ids:
        ids = [k for k in sorted(P) if len(P[k].targets) >= 28]
        random.Random(5).shuffle(ids); ids = ids[:n]
    tot = collections.Counter()
    for k in ids:
        p = P[k]; t0 = time.time()
        rec, nU, nR, cuts = solve_union(p, [L[k] for L in LINEAGES.values()])
        prog = schedule(p, rec, tries=64)
        n_sched = replay(p, prog) if prog else None
        lens = {name: len(L[k]) for name, L in LINEAGES.items()}
        tag = 'BETTER' if len(rec) < len(B[k]) else ('equal' if len(rec) == len(B[k]) else '?')
        print(f"{k}: lineages {lens} |U| {nU} recipes {nR} cuts {cuts} -> union-opt {len(rec)} [{tag}] sched {n_sched} {time.time()-t0:.1f}s", flush=True)
        tot[tag] += 1; tot['gain'] += max(0, len(B[k]) - len(rec))
    print(dict(tot))


if __name__ == '__main__':
    main()
