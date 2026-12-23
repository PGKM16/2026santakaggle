"""E25: register-aware crossover. From the union of the values of several programs of one puzzle choose a derivable subset AND an order such that
no step needs more than 48 registers; minimise the number of values (= instructions). CP-SAT:
  x[v] chosen, y[v,r] recipe r of v (operands chosen and earlier), pos[v] its step (all different), live interval [pos[v], end[v]) with
  end[v] >= pos[u] for every chosen user u (the user may write into v's register), end[v] >= pos[v] + 1; start values live [0, end[s]);
  cumulative over all intervals <= registers. An interval layout with overlap <= 48 always has a register assignment, so the model is exact.
Hint: the shortest parent program. Output: a valid program, checked by the referee, as json lines in runs/union_sched.jsonl (merge with tools/merge_side.py).
usage: python experiments/union_sched.py ID[,ID..] SECS BANK1.csv BANK2.csv [BANK3.csv ...] [--workers 1]"""
import json, sys, time
from pathlib import Path
from ortools.sat.python import cp_model
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes, is_valid, values_of
from santa.place import all_recipes
from santa.warm import _assign
args = [x for x in sys.argv[1:] if not x.startswith('--')]; W = int(sys.argv[sys.argv.index('--workers') + 1]) if '--workers' in sys.argv else 1
if '--workers' in sys.argv: args.remove(str(W))
ids = args[0].split(','); SECS = float(args[1]); banks = [read_submission(f) for f in args[2:]]; P = load_puzzles('data/puzzles.csv')
def run(k):
    p = P[k]; S = list(dict.fromkeys(p.starts)); Sset = set(S); progs = [b[k] for b in banks]; best = min(progs, key=len)
    U = set().union(*(set(needed_recipes(p, recipes_of(p, g))) - Sset for g in progs)); opts = all_recipes(p, U)
    n = len(U); H = n + 2; m = cp_model.CpModel(); x = {v: m.NewBoolVar('') for v in U}
    pos = {v: m.NewIntVar(1, H, '') for v in U}; end = {v: m.NewIntVar(1, H + 1, '') for v in U}; endS = {s: m.NewIntVar(1, H + 1, '') for s in S}
    ys = {}
    for t in set(p.targets) - Sset: m.Add(x[t] == 1)
    for v in U:
        lst = []
        for r in opts[v]:
            y = m.NewBoolVar(''); lst.append(y); ys[(v, r)] = y
            for o in set(r[1:]):
                if o in Sset: m.Add(endS[o] >= pos[v]).OnlyEnforceIf(y)
                else: m.AddImplication(y, x[o]); m.Add(pos[o] + 1 <= pos[v]).OnlyEnforceIf(y); m.Add(end[o] >= pos[v]).OnlyEnforceIf(y)
        m.AddBoolOr(lst + [x[v].Not()]); m.Add(sum(lst) == 1).OnlyEnforceIf(x[v])
        m.Add(end[v] >= pos[v] + 1)
    iv = [m.NewOptionalIntervalVar(pos[v], m.NewIntVar(1, H, ''), end[v], x[v], '') for v in U]
    m.AddNoOverlap([m.NewOptionalFixedSizeIntervalVar(pos[v], 1, x[v], '') for v in U])
    ivS = [m.NewIntervalVar(0, m.NewIntVar(1, H + 1, ''), endS[s], '') for s in S]
    m.AddCumulative(iv + ivS, [1] * (len(iv) + len(ivS)), p.registers)
    m.Add(sum(x.values()) <= len(best) - int(__import__("os").environ.get("US_GAP", "1"))); m.Minimize(sum(x.values()))
    # hint: the shortest parent, in its own order and recipes
    hv = values_of(p, best); first = {}
    for i, v in enumerate(hv): first.setdefault(v, i + 1)
    hr = needed_recipes(p, recipes_of(p, best))
    for v in U:
        m.AddHint(x[v], v in hr)
        if v in hr: m.AddHint(pos[v], first[v])
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = SECS; s.parameters.num_workers = W; t0 = time.time(); st = s.Solve(m)
    res = dict(k=k, status=s.StatusName(st), union=n, parents=[len(g) for g in progs], bound=s.BestObjectiveBound() if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None, secs=round(time.time() - t0))
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        X = [v for v in U if s.Value(x[v])]; order = sorted(X, key=lambda v: s.Value(pos[v])); rec = {}
        for (v, r), y in ys.items():
            if v in X and s.Value(y): rec[v] = r
        users = {v: set() for v in S + X}
        for v, (_, a_, b_) in rec.items(): users[a_].add(v); users[b_].add(v)
        g = _assign(p, order, rec, users); ok = g is not None and is_valid(p, g)
        res.update(n=len(X), placed=ok, p=g if ok and len(g) < len(best) else None)
    print(k, res['status'], 'union', n, 'parents', res['parents'], '->', res.get('n'), 'valid' if res.get('placed') else '', 'bound', res['bound'], f"{res['secs']} s", flush=True)
    with open('runs/union_sched.jsonl', 'a') as f: f.write(json.dumps(res, separators=(',', ':')) + '\n')
for k in ids: run(k)
