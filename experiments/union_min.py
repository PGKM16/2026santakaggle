"""E24 crossover (variant of smallest_change.py): from the union of the values of two programs of the same puzzle choose the SMALLEST derivable set
(CP-SAT; registers ignored). A set shorter than both programs is written to runs/union_sets/ID.json for placement (tools/repair_sets.py).
Output one json line per puzzle: id, old, new length, out (values dropped), in (values added), proven, groups.
usage: python experiments/smallest_change.py OLD.csv NEW.csv IDS_FILE OUT.jsonl [SECS=30] [JOBS=1]"""
import collections, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from ortools.sat.python import cp_model
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes
P = load_puzzles('data/puzzles.csv'); A = read_submission(sys.argv[1]); B = read_submission(sys.argv[2]); SECS = float(sys.argv[5]) if len(sys.argv) > 5 else 30
def recipes(U, S):
    L = sorted(U); H = set(L); out = collections.defaultdict(set)
    for i, a in enumerate(L):
        for b in L[i:]:
            if a + b in H: out[a + b].add((a, b))
            if a * b in H and a > 1: out[a * b].add((a, b))
            if b - a in H and b - a not in (a, b) or b - a == a and a in H: out[b - a].add((a, b))
            if a > 1 and b % a == 0 and b // a in H and b // a != b: out[b // a].add((a, b))
            if a == b and 1 in H: out[1].add((a, a))
    return {v: [r for r in R if v not in r] for v, R in out.items() if v not in S}
def run(k):
    p = P[k]; S = set(p.starts); a = needed_recipes(p, recipes_of(p, A[k])); b = needed_recipes(p, recipes_of(p, B[k])); a_, b_ = set(a) - S, set(b) - S; U = a_ | b_
    R = recipes(U | S, S); m = cp_model.CpModel(); x = {v: m.NewBoolVar('') for v in U}; n = len(U); q = {v: m.NewIntVar(1, n, '') for v in U}
    for v in set(p.targets) - S: m.Add(x[v] == 1)
    hint = {v: i + 1 for i, v in enumerate(b)}
    for v in U:
        ys = []
        for r in R.get(v, []):
            y = m.NewBoolVar(''); ys.append(y); m.AddHint(y, v in b_ and r == tuple(sorted(r)) and tuple(sorted(b[v][1:])) in (r, tuple(sorted((v, r[0]))), tuple(sorted((v, r[1])))) )
            for o in set(r) - S: m.AddImplication(y, x[o]); m.Add(q[v] >= q[o] + 1).OnlyEnforceIf(y)
        m.AddBoolOr(ys + [x[v].Not()]); m.AddHint(x[v], v in b_); m.AddHint(q[v], hint.get(v, 1))
    m.Add(sum(x.values()) <= min(len(a_), len(b_))); m.Minimize(sum(x.values()))
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = SECS; s.parameters.num_workers = 1; st = s.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return dict(k=k, status=s.StatusName(st), full=[len(a_ - b_), len(b_ - a_)])
    X = {v for v in U if s.Value(x[v])}; new = X - a_; gone = a_ - X; ch = new | gone; par = {v: v for v in ch}
    def f(z):
        while par[z] != z: z = par[z]
        return z
    for v in X | a_:   # linked through recipes among the changed values, or through one unchanged neighbour is not counted
        for r in R.get(v, []):
            g = [z for z in (v, *r) if z in ch]
            for z in g[1:]: par[f(z)] = f(g[0])
    c = collections.Counter(f(v) for v in ch)
    return dict(k=k, status=s.StatusName(st), old=len(a_), blen=len(b_), new=len(X), set=sorted(X) if len(X) < min(len(a_), len(b_)) else None, out=sorted(gone), **{'in': sorted(new)}, bound=s.BestObjectiveBound(), full=[len(a_ - b_), len(b_ - a_)], groups=sorted(c.values(), reverse=True), secs=round(s.WallTime(), 1))
if __name__ == '__main__':
    ids = Path(sys.argv[3]).read_text().strip().split(','); O = Path(sys.argv[4]); done = {json.loads(l)['k'] for l in O.open()} if O.exists() else set(); jobs = int(sys.argv[6]) if len(sys.argv) > 6 else 1
    with ProcessPoolExecutor(jobs) as ex:
        for r in ex.map(run, [k for k in ids if k not in done]):
            with O.open('a') as f: f.write(json.dumps(r) + '\n')
            print(r['k'], r['status'], 'sizes old/other/union-min', r.get('old'), r.get('blen'), r.get('new'), 'out/in', len(r.get('out', [])), len(r.get('in', [])), 'full', r['full'], 'groups', r.get('groups', [])[:5], r.get('secs'), flush=True)
