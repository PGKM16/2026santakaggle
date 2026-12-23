"""E24b: place crossover sets. For a puzzle where the smallest derivable subset of the union of two programs is shorter than both (union_min.py),
list up to N different minimum subsets (CP-SAT, each new one must differ from all earlier ones) and try to place each into 48 registers:
order+recipe annealing (santa/place.py), then the engine repair (tools/repair_sets.py, REP s). A valid shorter program goes to runs/union_place_progs.jsonl (merge later with tools/merge_side.py: other scripts rewrite data/best.csv).
usage: python experiments/union_place.py A.csv B.csv ID[,ID..] [N=15] [REP=30] [--extra C.csv ...]"""
import json, sys, time
from pathlib import Path
from ortools.sat.python import cp_model
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from santa.core import load_puzzles, read_submission, write_submission, recipes_of, needed_recipes, is_valid
from santa.place import place, all_recipes
from tools.repair_sets import repair
from union_min import recipes
P = load_puzzles('data/puzzles.csv'); banks = [read_submission(f) for f in sys.argv[1:3]] + [read_submission(f) for f in sys.argv[sys.argv.index('--extra') + 1:]] if '--extra' in sys.argv else [read_submission(f) for f in sys.argv[1:3]]
ids = sys.argv[3].split(','); N = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4][0].isdigit() else 15; REP = float(sys.argv[5]) if len(sys.argv) > 5 and sys.argv[5][0].isdigit() else 30
for k in ids:
    p = P[k]; S = set(p.starts); M = read_submission('data/best.csv'); sets = [set(needed_recipes(p, recipes_of(p, b[k]))) - S for b in banks]; U = set().union(*sets)
    R = recipes(U | S, S); m = cp_model.CpModel(); x = {v: m.NewBoolVar('') for v in U}; n = len(U); q = {v: m.NewIntVar(1, n, '') for v in U}
    for v in set(p.targets) - S: m.Add(x[v] == 1)
    for v in U:
        ys = []
        for r in R.get(v, []):
            if not set(r) <= U | S: continue
            y = m.NewBoolVar(''); ys.append(y)
            for o in set(r) - S: m.AddImplication(y, x[o]); m.Add(q[v] >= q[o] + 1).OnlyEnforceIf(y)
        m.AddBoolOr(ys + [x[v].Not()])
    best = len(M[k]); m.Add(sum(x.values()) <= best - 1); t0 = time.time(); found = 0; done = False
    for i in range(N):
        s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = 30; s.parameters.num_workers = 1; st = s.Solve(m)
        if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): print(k, 'no more sets after', i, s.StatusName(st), flush=True); break
        X = {v for v in U if s.Value(x[v])}; found += 1; m.Add(sum(1 - x[v] for v in X) >= 1)   # next one differs
        opts = all_recipes(p, X); rec = {}; known = set(S); left = set(X); go = True
        while left and go:
            go = False
            for v in sorted(left):
                o = sorted(x_ for x_ in opts[v] if all(z in known for z in x_[1:]))
                if o: rec[v] = o[0]; known.add(v); left.discard(v); go = True
        g = None
        for sd in range(2):
            g = place(p, M[k], rec, iters=60000, seed=sd, opts={v: set(z) for v, z in opts.items()})
            if g is not None and is_valid(p, g): break
            g = None
        how = 'anneal'
        if g is None and REP > 0: g, _ = repair(k, M[k], [sorted(X)], REP, tmp=f'runs/rep_tmp/u_{k}_{i}'); how = 'engine'
        ok = g is not None and is_valid(p, g) and len(g) < best
        print(k, 'set', i, 'size', len(X), 'placed' if ok else 'unfit', how if ok else '', f'{time.time() - t0:.0f} s', flush=True)
        if ok:
            with open('runs/union_place_progs.jsonl', 'a') as f: f.write(json.dumps(dict(k=k, n=len(g), p=g)) + '\n')
            print(k, 'FOUND', best, '->', len(g), flush=True); done = True; break
    with open('runs/union_place.jsonl', 'a') as f: f.write(json.dumps(dict(k=k, sets=found, placed=done, secs=round(time.time() - t0))) + '\n')
