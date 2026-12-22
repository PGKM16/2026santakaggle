"""Reach check: can a search that adds one value at a time, and only values with >= 2 relations to the current set (one to build it, one to use it; the
rule of the slow-cooling engine), assemble the smallest known change? Old values stay, added values accumulate (the most generous case). When it gets
stuck, the smallest group of missing values that is mutually supported (each with >= 2 relations once the group is in) is added: its size = jump needed.
With a third argument PROFILE: after every step (singles, then each jump) the shortest set inside old + added values is solved exactly (CP-SAT), so the
profile shows how much longer the program is after each jump, relative to the old length.
usage: python experiments/reach_check.py OLD.csv SMALLEST.jsonl [PROFILE] [ID,ID,..]"""
import collections, itertools, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes
P = load_puzzles('data/puzzles.csv'); A = read_submission(sys.argv[1])
def triples(U):
    H = set(U); L = sorted(U); T = set()
    for i, a in enumerate(L):
        for b in L[i:]:
            if a + b in H: T.add(('+', a, b, a + b))
            if a > 1 and a * b in H: T.add(('*', a, b, a * b))
    return T
PROF = len(sys.argv) > 3; ONLY = set(sys.argv[4].split(',')) if len(sys.argv) > 4 else None
def shortest(p, V, must, T, secs=6):   # fewest values of V | must that build all targets and contain must (acyclic)
    from ortools.sat.python import cp_model
    U = V | must; S = set(p.starts); m = cp_model.CpModel(); x = {v: m.NewBoolVar('') for v in U - S}; q = {v: m.NewIntVar(1, len(U), '') for v in x}; R = collections.defaultdict(list)
    for t in T:
        for v in set(t[1:]) - S: R[v].append(set(t[1:]) - {v} if t[1] != t[2] or v == t[3] else {t[1], t[3]} - {v})
    for v in x:
        ys = []
        for r in R[v]:
            y = m.NewBoolVar(''); ys.append(y)
            for o in r - S: m.AddImplication(y, x[o]); m.Add(q[v] >= q[o] + 1).OnlyEnforceIf(y)
        if v in must or v in set(p.targets): m.AddBoolOr(ys); m.Add(x[v] == 1)
        else: m.AddBoolOr(ys + [x[v].Not()])
    done = set(S); n = 0; go = True   # hint: everything kept, in a derivable order
    while go:
        go = False
        for v in x:
            if v not in done and any(r <= done for r in R[v]): done.add(v); n += 1; m.AddHint(q[v], n); m.AddHint(x[v], 1); go = True
    m.Minimize(sum(x.values())); s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = secs; s.parameters.num_workers = 1; st = s.Solve(m)
    return int(s.ObjectiveValue()) if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None
rows = []
for l in open(sys.argv[2]):
    r = json.loads(l)
    if not r.get('in'): continue
    k = r['k']; p = P[k]
    if ONLY and k not in ONLY: continue
    prof = []; N0 = r['old']; V = set(needed_recipes(p, recipes_of(p, A[k]))) | set(p.starts); In = set(r['in']); T = triples(V | In); by = collections.defaultdict(list)
    for t in T:
        for v in set(t[1:]) & In: by[v].append(set(t[1:]))
    cur = set(V); miss = set(In); jumps = []; one = 0; snap = lambda: prof.append((lambda z: None if z is None else z - N0)(shortest(p, V, cur - V, {t for t in T if set(t[1:]) <= cur}))) if PROF else None; first = {v: sum(t - {v} <= V for t in by[v]) for v in In}
    ok = lambda v, S: sum(t <= S for t in by[v]) >= 2
    while miss:
        q = [v for v in miss if ok(v, cur | {v})]
        if q: cur |= set(q); miss -= set(q); one += len(q); continue
        snap(); done = False
        for n in range(2, 6):   # groups grown over shared relations
            nb = {v: {w for t in by[v] for w in t & miss} - {v} for v in miss}; seen = set()
            def grow(g):
                if len(g) == n: seen.add(g); return
                for w in set().union(*(nb[v] for v in g)) - g: grow(g | {w}) if (g | {w}) not in seen else None
            if len(miss) > 45 and n > 3: break
            for v in miss: grow(frozenset([v]))
            hit = next((g for g in seen if all(ok(v, cur | g) for v in g)), None)
            if hit: cur |= hit; miss -= hit; jumps.append(n); done = True; break
        if not done: jumps.append(99); break
    c = collections.Counter(min(x, 3) for x in first.values()); rows.append((r, one, jumps))
    print(k, r['status'], 'out/in', len(r['out']), len(In), '| relations with the old set 0/1/2/3+:', [c[i] for i in range(4)], '| added singly', one, 'jumps', jumps, 'length after each stage' if PROF else '', prof + [r['new'] - N0] if PROF else '', flush=True)
S = [x for x in rows if x[0]['status'] == 'OPTIMAL']
for n, R in (('all', rows), ('proven', S)):
    print(n, len(R), 'reachable by single additions only:', sum(not j for _, _, j in R), '| largest jump 2:', sum(bool(j) and max(j) == 2 for _, _, j in R), '3:', sum(bool(j) and max(j) == 3 for _, _, j in R), '4-5:', sum(bool(j) and 4 <= max(j) <= 5 for _, _, j in R), 'more:', sum(bool(j) and max(j) > 5 for _, _, j in R))
