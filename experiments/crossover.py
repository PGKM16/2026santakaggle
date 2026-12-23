"""Exp 26: optimal recombination (partition crossover, as in the best TSP solvers: GPX / EAX).
Phase 1: SEEDS independent slow-cooling runs per puzzle (fleongg gcg, rough starts) -> diverse local optima.
Phase 2: for each pair of parents (and the union of all), CP-SAT picks the fewest values from the union of their value
sets such that every target is built and every chosen value has a recipe inside the chosen set (acyclic).
Question: is the child shorter than both parents, i.e. do different local optima hold complementary parts?
The bank program is added as a parent in a second arm (bank + runs).
Needs bin/gcg (see experiments/waypoints.py).
usage: python experiments/crossover.py ENGINE_DIR id,id,... [SECS=40] [SEEDS=4] [CPSAT_SECS=60]"""
import sys, csv, json, subprocess, itertools, collections, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes, is_valid, replay
from santa.schedule import schedule
from ortools.sat.python import cp_model
csv.field_size_limit(1 << 30)

E, ids = sys.argv[1], sys.argv[2].split(',')
SECS, SEEDS, CS = (list(map(int, sys.argv[3:])) + [40, 4, 60][len(sys.argv) - 3:])
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
R0 = {}
for r in csv.DictReader(open(E + '/starts.csv')):
    g = json.loads(r['program'])
    if r['id'] in ids and is_valid(P[r['id']], g): R0.setdefault(r['id'], g)
dag = lambda k, g: needed_recipes(P[k], recipes_of(P[k], g))


def anneal(jobs, tag):
    with open(f'runs/{tag}.puz', 'w') as f, open(f'runs/{tag}.jobs', 'w') as h:
        f.write('id,starting_values,targets,value_limit,registers\n')
        for n, (k, s, g) in jobs.items():
            p = P[k]; f.write(f'{n},"{json.dumps(list(p.starts))}","{json.dumps(list(p.targets))}",{p.limit},48\n')
            h.write(f'J {n} {SECS} {s} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    out = Path(f'runs/{tag}.out'); out.unlink(missing_ok=True)
    subprocess.run(['bin/gcg', '--puzzles', f'runs/{tag}.puz', '--best', 'data/best.csv', '--jobs', f'runs/{tag}.jobs', '--threads', '4',
                    '--secs', str(SECS), '--cyc', str(SECS), '--repair', '2', '--rb', '0.5', '--cfg', E + '/engine/anneal.cfg', '--out', str(out)],
                   capture_output=True, text=True)
    L = out.read_text().split('\n'); res = {}
    for i, l in enumerate(L):
        if l.startswith('R '):
            _, n, _, m = l.split(); g = [[a, int(b), int(c), int(d)] for a, b, c, d in map(str.split, L[i + 1:i + 1 + int(m)])]
            if is_valid(P[jobs[n][0]], g): res[n] = g
    return res


def recipes_in(U, S, lim):
    L = sorted(U); H = set(L); out = []
    for i, a in enumerate(L):
        for b in L[i:]:
            for op, v, x, y in (('+', a + b, a, b), ('-', b - a, b, a), ('*', a * b, a, b)):
                if v in H and v not in S and v != x and v != y: out.append((v, op, x, y))
            if b % a == 0 and b // a in H and b // a not in S and b // a not in (a, b): out.append((b // a, '/', b, a))
    return out


def select(p, U, warm, secs):
    """min |chosen| over the union U; warm = recipes of the better parent (hint)."""
    S = set(p.starts); R = recipes_in(U, S, p.limit); vals = sorted(U - S); nV = len(vals)
    m = cp_model.CpModel(); x = {v: m.NewBoolVar('') for v in vals}; q = {v: m.NewIntVar(1, nV, '') for v in vals}
    y = [m.NewBoolVar('') for _ in R]; into = collections.defaultdict(list)
    for t in set(p.targets) - S: m.Add(x[t] == 1)
    for r, (v, op, a, b) in enumerate(R):
        into[v].append(y[r]); m.AddImplication(y[r], x[v])
        for o in {a, b} - S: m.AddImplication(y[r], x[o]); m.Add(q[v] >= q[o] + 1).OnlyEnforceIf(y[r])
    for v in vals: m.AddBoolOr([x[v].Not()] + into[v])
    m.Minimize(sum(x.values()))
    pos = {v: i + 1 for i, v in enumerate(warm)}; ri = {rr: i for i, rr in enumerate(R)}
    for v in vals: m.AddHint(x[v], v in warm); m.AddHint(q[v], pos.get(v, nV))
    hint = {ri.get((v, op, a, b), ri.get((v, op, b, a))) for v, (op, a, b) in warm.items()}
    for r in range(len(R)): m.AddHint(y[r], r in hint)
    sv = cp_model.CpSolver(); sv.parameters.max_time_in_seconds = secs; sv.parameters.num_workers = 4
    st = sv.Solve(m)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None, None
    X = {v for v in vals if sv.Value(x[v])}; Y = [R[r] for r in range(len(R)) if sv.Value(y[r])]
    have, ch, changed = set(S), {}, True
    while changed:
        changed = False
        for (v, op, a, b) in Y:
            if v in X and v not in have and a in have and b in have: have.add(v); ch[v] = (op, a, b); changed = True
    return (ch if not X - have else None), st == cp_model.OPTIMAL


if __name__ == '__main__':
    ids = [k for k in ids if k in R0]
    runs = anneal({f'{k}_s{s}': (k, s, R0[k]) for k in ids for s in range(1, SEEDS + 1)}, 'xo1')
    found = []
    print('puzzle | bank | parents (runs) | best pair child vs its best parent | all-runs child | bank+runs child')
    for k in ids:
        p = P[k]; par = sorted([(len(dag(k, g)), n, dag(k, g)) for n, g in runs.items() if n.startswith(k + '_')], key=lambda t: t[0])
        if len(par) < 2: print(k, 'incomplete'); continue
        S = set(p.starts); out = []
        best_pair = None
        for (la, na, da), (lb, nb, db) in itertools.combinations(par, 2):
            ch, opt = select(p, set(da) | set(db) | S, da if la <= lb else db, CS)
            if ch is None: continue
            gain = min(la, lb) - len(ch); ov = len(set(da) & set(db)) / max(len(da), len(db))
            if best_pair is None or gain > best_pair[0]: best_pair = (gain, len(ch), min(la, lb), round(ov, 2), opt)
        U = S.union(*[set(d) for _, _, d in par])
        cha, opta = select(p, U, par[0][2], CS)
        bd = dag(k, B[k]); chb, optb = select(p, U | set(bd), bd, CS)
        print(f"{k} | {len(B[k])} | {[x[0] for x in par]} | gain {best_pair[0]:+d} ({best_pair[1]} vs {best_pair[2]}, overlap {best_pair[3]}, opt {best_pair[4]}) "
              f"| {len(cha) if cha else None} (opt {opta}) | {len(chb) if chb else None} (opt {optb})", flush=True)
        if chb and len(chb) < len(B[k]):
            prog = schedule(p, chb, tries=64)
            ok = None
            if prog:
                try: ok = replay(p, prog)
                except Exception as e: ok = str(e)
            print(f'   NEW BEST {k}: {len(B[k])} -> {len(chb)}, scheduled {ok}')
            if prog and ok == len(prog): found.append((k, prog))
    if found:
        with open('runs/crossover_found.csv', 'a', newline='') as f:
            w = csv.writer(f)
            for k, prog in found: w.writerow([k, json.dumps(prog)])
