"""Decompose the smallest known change into the smallest moves: from the current set add a connected, mutually supported group of missing values (as few as
possible, n = 1, 2, ..) and drop as many old values as possible, so that the program stays <= old length + TOL. Reports per move: n in, n out, length
after it, and the number of sinks = kept values that can only be built through the group (1 = plain rebuild of one value, >= 2 = joint rebuild).
usage: python experiments/move_anatomy.py OLD.csv SMALLEST.jsonl TOL MAX_IN [JOBS]"""
import collections, json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from ortools.sat.python import cp_model
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes
P = load_puzzles('data/puzzles.csv'); A = read_submission(sys.argv[1]); DETAIL = True; TOL = int(sys.argv[3]); MAXIN = int(sys.argv[4])
def opsym(v, rr):   # the operation that makes v from the operand set rr
    r = sorted(rr)
    if len(r) == 1: return '+' if 2 * r[0] == v else '*'
    a, b = r; return '+' if a + b == v else '-' if b - a == v else '*' if a * b == v else '/'
def triples(U):
    H = set(U); L = sorted(U); T = []
    for i, a in enumerate(L):
        for b in L[i:]:
            if a + b in H: T.append((frozenset((a, b, a + b)), a if a == b else 0, a + b))
            if a > 1 and a * b in H: T.append((frozenset((a, b, a * b)), a if a == b else 0, a * b))
    return T
def recipes(T, U, S):   # v -> operand sets; a + a = c gives c <- {a}, a <- {c, a} is useless
    R = collections.defaultdict(list)
    for s, dbl, c in T:
        if not s <= U: continue
        for v in s - S:
            if dbl and v != c: continue
            R[v].append(s - {v})
    return R
def closure(R, S, X):
    d = set(S); go = True
    while go:
        go = False
        for v in X:
            if v not in d and any(r <= d for r in R[v]): d.add(v); go = True
    return d
def best(p, R, U, must, old, lim, secs=5):   # derivable set within U containing must, <= lim values, fewest values, then closest to old
    S = set(p.starts); m = cp_model.CpModel(); x = {v: m.NewBoolVar('') for v in U - S}; q = {v: m.NewIntVar(1, len(U), '') for v in x}; T = set(p.targets)
    d = set(S); n = 0; go = True
    while go:
        go = False
        for v in x:
            if v not in d and any(r <= d for r in R[v]): d.add(v); n += 1; m.AddHint(q[v], n); m.AddHint(x[v], 1); go = True
    for v in x:
        ys = []
        for r in R[v]:
            y = m.NewBoolVar(''); ys.append(y)
            for o in r - S: m.AddImplication(y, x[o]); m.Add(q[v] >= q[o] + 1).OnlyEnforceIf(y)
        if v in must or v in T: m.AddBoolOr(ys); m.Add(x[v] == 1)
        else: m.AddBoolOr(ys + [x[v].Not()])
    m.Add(sum(x.values()) <= lim); m.Minimize(1000 * sum(x.values()) - sum(x[v] for v in x if v in old)); s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = secs; s.parameters.num_workers = 1
    st = s.Solve(m)
    return {v for v in x if s.Value(x[v])} if st in (cp_model.OPTIMAL, cp_model.FEASIBLE) else None
def run(r):
    k = r['k']; p = P[k]; S = set(p.starts); cur = set(needed_recipes(p, recipes_of(p, A[k]))) - S; In = set(r['in']); T = triples(cur | S | In); N0 = len(cur); orig = set(cur); out = []; det = []; t0 = time.time()
    while len(cur) >= N0 and time.time() - t0 < 240:
        miss = In - cur; U = cur | S | miss; R = recipes(T, U, S); nb = collections.defaultdict(set); by = collections.defaultdict(list)
        for s, _, _ in T:
            if s <= U:
                for v in s & miss: nb[v] |= (s & miss) - {v}; by[v].append(s)
        level = {frozenset([v]) for v in miss}; pick = None; base = cur | S
        for n in range(1, 9):
            c = [g for g in level if all(sum(s <= base | g for s in by[v]) >= 2 for v in g)]
            for g in c[:400]:
                U2 = base | g; X = best(p, recipes(T, U2, S), U2, g, cur, N0 + TOL)
                if X is None: continue
                key = (len(X), len(cur - X))
                if pick is None or key < pick[0]: pick = (key, g, X)
            if pick or len(level) > 60000 or time.time() - t0 > 240: break
            level = {g | {w} for g in level for w in set().union(*(nb[v] for v in g)) - g}
        if not pick: return k, len(r['in']), out, 'stuck', det
        _, g, X = pick; R2 = recipes(T, X | S, S); d = closure(R2, S, X - g); lost = (X - g) - d; sinks = [v for v in lost if any(q & g for q in R2[v])]
        out.append((len(g), len(cur - X), len(X) - N0, len(sinks)))
        if len(g) >= 3 and DETAIL:
            seq = []; dd = closure(R2, S, X - g); left = set(g)
            while left:
                for v in sorted(left):
                    rr = next((q for q in R2[v] if q <= dd), None)
                    if rr is not None: seq.append(f"{v.bit_length()}b<-{opsym(v, rr)}" + ','.join(('N' if o in g else 'o' if o in orig or o in S else 'p') + str(o.bit_length()) for o in sorted(rr))); dd.add(v); left.discard(v); break
                else: seq.append('?'); break
            det.append(f"   {len(g)} in {len(cur - X)} out: new {' ; '.join(seq)} | sinks " + ' ; '.join(f"{v.bit_length()}b{'(target)' if v in p.targets else ''}<-{opsym(v, next(q for q in R2[v] if q & g))}" + ','.join(('N' if o in g else 'o' if o in orig or o in S else 'p') + str(o.bit_length()) for o in sorted(next(q for q in R2[v] if q & g))) for v in sinks) + ' | dropped bits ' + str(sorted(v.bit_length() for v in cur - X)))
        cur = X
    return k, len(r['in']), out, 'done' if len(cur) < N0 else 'time', det
if __name__ == '__main__':
    rs = [r for r in map(json.loads, open(sys.argv[2])) if r['status'] == 'OPTIMAL' and len(r['in']) <= MAXIN]; h = collections.Counter(); hm = collections.Counter(); sk = collections.Counter(); fin = 0
    with ProcessPoolExecutor(int(sys.argv[5]) if len(sys.argv) > 5 else 2) as ex:
        for k, n, out, st, det in ex.map(run, rs):
            print(k, 'in', n, st, 'moves (in, out, length after, sinks):', out, *([''] + det), sep='\n' if det else ' ', flush=True)
            if st == 'done': fin += 1; hm[max(x[0] for x in out)] += 1; [h.update([x[0]]) or sk.update([x[3]]) for x in out]
    print('decomposed', fin, 'of', len(rs), '| moves by size', sorted(h.items()), '| puzzles by largest move', sorted(hm.items()), '| moves by sinks', sorted(sk.items()))
