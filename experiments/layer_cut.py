"""Exp 27b: is the top layer optimal given the lower layers? Cut a best program by value size: keep every cone value
below 2^THETA (the lower layers, plus the starts), drop everything at or above it, and rebuild all targets at or above
2^THETA jointly from that pool: bin/mitm enum lists the cheapest trees per open target (cost <= c* + SLACK, depth <= K),
CP-SAT picks one per target minimising distinct new values, chosen values join the pool, repeat (exp 16 machinery).
Targets still open fall back to their reference cones. Compared: reference values >= 2^THETA vs rebuilt top.
Lower values the new top no longer uses are pruned, so the total can also drop there.
usage: python3 experiments/layer_cut.py ID[,ID..] [THETA=30] [K=5] [CAP=300] [ROUNDS=4]"""
import sys, os, subprocess, time
from pathlib import Path
from ortools.sat.python import cp_model
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes, replay
from santa.schedule import schedule
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')

def enum(pool, lim, targets, K, cap, slack=int(os.environ.get('SLACK', 1))):
    line = f"J {lim} {len(pool)} {' '.join(map(str, pool))} {len(targets)} {' '.join(map(str, targets))} {K}\n"
    out = subprocess.run(['bin/mitm', 'enum', str(cap), str(slack), os.environ.get('WB', '300000000')], input=line, capture_output=True, text=True).stdout
    opts, cur = {}, None
    for ln in out.split('\n'):
        if ln.startswith('O '): cur = int(ln.split()[1]); opts[cur] = []
        elif ln.strip():
            opts[cur].append([(int(f[0]), f[1], int(f[2]), int(f[3])) for f in (x.split() for x in ln.split(' ; ')) if len(f) == 4])
    return opts

def select(opts, secs=60):
    T = [t for t in opts if opts[t]]; uniq = {}
    for t in T:
        seen = {}
        for o in opts[t]: seen.setdefault(frozenset(v for v, *_ in o), o)
        uniq[t] = list(seen.values())
    m = cp_model.CpModel(); V = {v for t in T for o in uniq[t] for v, *_ in o}; x = {v: m.NewBoolVar('') for v in V}
    for t in T:
        z = [m.NewBoolVar('') for _ in uniq[t]]; m.AddExactlyOne(z)
        for zi, o in zip(z, uniq[t]):
            for v, *_ in o: m.AddImplication(zi, x[v])
    m.Minimize(sum(x.values())); s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = secs; s.parameters.num_workers = 4; s.Solve(m)
    chosen = {}
    for t in T:
        for o in uniq[t]:
            if all(s.Value(x[v]) for v, *_ in o):
                for v, op, a, b in o: chosen.setdefault(v, (op, a, b))
                break
    return chosen, sum(min(len(o) for o in uniq[t]) for t in T), len(T)

def run(k, TH, K, cap, rounds):
    p = P[k]; L = len(B[k]); t0 = time.time(); S = set(p.starts); th = 1 << TH
    full = needed_recipes(p, recipes_of(p, B[k]))
    low, ch = {}, True                                  # values < th whose whole ancestry is < th (some small values are
    while ch:                                           # made from big ones, e.g. by division: those are re-solved)
        ch = False
        for v, (op, a, b) in full.items():
            if v < th and v not in low and all(x in S or x in low for x in (a, b)): low[v] = full[v]; ch = True
    top_ref = len(full) - len(low)
    rec = dict(low); pool = list(dict.fromkeys(list(p.starts) + sorted(low)))
    open_t = [t for t in dict.fromkeys(p.targets) if t not in S and t not in rec]
    print(f"{k}: L={L} lower {len(low)} top {top_ref} (open targets {len(open_t)}), pool {len(pool)}", flush=True)
    for rd in range(rounds):
        if not open_t: break
        opts = enum(pool, p.limit, open_t, K, cap); chosen, indep, nT = select(opts)
        if not chosen: print(f"  round {rd}: nothing reachable at depth <= {K}"); break
        new = {v: r for v, r in chosen.items() if v not in rec}; rec.update(new)
        open_t = [t for t in open_t if t not in rec]; pool = list(dict.fromkeys(pool + list(new)))
        print(f"  round {rd}: {nT} reachable, independent {indep} -> joint {len(new)} new; open {len(open_t)}  {time.time()-t0:.0f}s", flush=True)
    fb = 0
    for t in open_t:
        st = [t]
        while st:
            v = st.pop()
            if v in rec or v in S: continue
            rec[v] = full[v]; fb += 1; st += [full[v][1], full[v][2]]
    dag = {}
    def emit(v):
        if v in S or v in dag: return
        op, a, b = rec[v]; emit(a); emit(b); dag[v] = rec[v]
    for t in p.targets: emit(t)
    lo2 = sum(v < th for v in dag); hi2 = len(dag) - lo2
    res = f"  fallback {fb}; rebuilt {len(dag)} vs best {L} ({len(dag)-L:+d}): lower {lo2} (was {len(low)}), top {hi2} (was {top_ref})  {time.time()-t0:.0f}s"
    if len(dag) <= L:
        prg = schedule(p, dag, tries=64); res += f"; scheduled {replay(p, prg) if prg else 'FAILED'}"
    print(res, flush=True); return len(dag) - L

if __name__ == '__main__':
    a = sys.argv[1:] + [None] * 5; TH = int(a[1] or 30); K = int(a[2] or 5); cap = int(a[3] or 300); R = int(a[4] or 4)
    for k in a[0].split(','): run(k, TH, K, cap, R)
