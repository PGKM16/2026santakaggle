"""Exp 16: joint decoding. Rebuild the tail of a best program from the live pool after W instructions:
  repeat: bin/mitm enumerates many cheapest expression trees (cost <= c*+slack, depth <= K) for every open target;
          CP-SAT picks one tree per target minimising the number of distinct new values (shared sub-expressions
          are paid once); the chosen values join the pool (so harder targets become reachable next round).
  targets still unreachable at the end fall back to their reference cones.
The value DAG (prefix + new) is pruned to the target cones, counted, scheduled into 48 registers, replayed.
usage: python experiments/joint_decode.py ID W [K] [CAP] [ROUNDS]
"""
import sys, subprocess, collections, time
from pathlib import Path
from ortools.sat.python import cp_model
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pool_depth import P, B, pool_at
from santa.core import needed_recipes, recipes_of, replay, apply_op
from santa.schedule import schedule


def enum(pool, lim, targets, K, cap, slack=int(__import__("os").environ.get("SLACK", 1))):
    line = f"J {lim} {len(pool)} {' '.join(map(str, pool))} {len(targets)} {' '.join(map(str, targets))} {K}\n"
    wb = __import__("os").environ.get("WB", "300000000")
    out = subprocess.run(['bin/mitm', 'enum', str(cap), str(slack), wb], input=line, capture_output=True, text=True).stdout
    opts, cst, cur = {}, {}, None
    for ln in out.split('\n'):
        if ln.startswith('O '):
            _, t, c, n = ln.split(); cur = int(t); cst[cur] = int(c); opts[cur] = []
        elif ln.strip():
            steps = []
            for part in ln.split(' ; '):
                f = part.split()
                if len(f) == 4: steps.append((int(f[0]), f[1], int(f[2]), int(f[3])))
            opts[cur].append(steps)
    return opts, cst


def select(opts, secs=60):
    T = [t for t in opts if opts[t]]
    uniq = {}
    for t in T:
        seen = {}
        for o in opts[t]: seen.setdefault(frozenset(v for v, *_ in o), o)
        uniq[t] = list(seen.values())
    m = cp_model.CpModel(); V = {v for t in T for o in uniq[t] for v, *_ in o}
    x = {v: m.NewBoolVar('') for v in V}
    for t in T:
        z = [m.NewBoolVar('') for _ in uniq[t]]; m.AddExactlyOne(z)
        for zi, o in zip(z, uniq[t]):
            for v, *_ in o: m.AddImplication(zi, x[v])
    m.Minimize(sum(x.values()))
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = secs; s.parameters.num_workers = 4
    s.Solve(m)
    chosen = {}
    for t in T:
        for o in uniq[t]:
            if all(s.Value(x[v]) for v, *_ in o):
                for v, op, a, b in o: chosen.setdefault(v, (op, a, b))
                break
    return chosen, sum(min(len(o) for o in uniq[t]) for t in T), len(T)


def main():
    k = sys.argv[1]; W = int(sys.argv[2]); K = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    cap = int(sys.argv[4]) if len(sys.argv) > 4 else 300; rounds = int(sys.argv[5]) if len(sys.argv) > 5 else 4
    p = P[k]; prog = B[k]; L = len(prog); t0 = time.time()
    full = needed_recipes(p, recipes_of(p, prog))
    pool, made = pool_at(p, prog, W, 45)
    pre = recipes_of(p, prog[:W])                       # values made in the prefix
    rec = {v: r for v, r in pre.items()}                # value -> recipe of the rebuilt program
    open_t = [t for t in dict.fromkeys(p.targets) if t not in made]
    cur_pool = list(pool)
    print(f"{k}: L={L} W={W} live pool {len(pool)} open targets {len(open_t)} (reference spends {L - W} on them)", flush=True)
    for rd in range(rounds):
        if not open_t: break
        opts, cst = enum(cur_pool, p.limit, open_t, K if len(cur_pool) <= 48 else min(K, 5), cap)
        chosen, indep, nT = select(opts)
        if not chosen: print(f"  round {rd}: no target reachable at depth <= {K}"); break
        new = {v: r for v, r in chosen.items() if v not in rec}
        rec.update(new)
        got = [t for t in open_t if t in rec]
        open_t = [t for t in open_t if t not in rec]
        cur_pool = list(dict.fromkeys(cur_pool + list(new)))
        print(f"  round {rd}: {nT} targets reachable, independent {indep} -> joint {len(new)} new values; open {len(open_t)}; pool {len(cur_pool)}  {time.time() - t0:.0f}s", flush=True)
    fb = 0
    for t in open_t:                                    # fallback: reference cone
        st = [t]
        while st:
            v = st.pop()
            if v in rec or v in p.starts: continue
            rec[v] = full[v]; fb += 1; st += [full[v][1], full[v][2]]
    # prune to target cones
    S = set(p.starts); need = set(); st = [t for t in p.targets if t not in S]
    while st:
        v = st.pop()
        if v in S or v in need: continue
        need.add(v); st += [rec[v][1], rec[v][2]]
    dag = {}
    def emit(v):
        if v in S or v in dag: return
        op, a, b = rec[v]; emit(a); emit(b); dag[v] = rec[v]
    for t in p.targets: emit(t)
    print(f"  fallback values {fb}; rebuilt DAG {len(dag)} vs best {L}  ({len(dag) - L:+d})  {time.time() - t0:.0f}s")
    if len(dag) <= L:
        prg = schedule(p, dag, tries=64)
        if prg:
            n = replay(p, prg); print(f"  scheduled into 48 registers, referee length {n}")
        else: print("  python scheduler failed (try C++ scheduler)")


if __name__ == '__main__':
    main()
