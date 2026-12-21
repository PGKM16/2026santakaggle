"""Exp 17: scaffold + exact completion. Keep a scaffold (the values a best program builds before its first target,
or a given prefix), then complete targets greedily: each round bin/mitm finds every open target's exact cheapest
expression (<= K ops) from all values built so far; all targets at the minimum cost are added (shared steps counted
once), the pool grows, repeat. Registers are ignored here (pure value count).
usage: python experiments/scaffold_complete.py ID [F] [K]
"""
import sys, subprocess, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, apply_op, needed_recipes, recipes_of

P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')


def mitm(pool, lim, targets, K):
    line = f"J {lim} {len(pool)} {' '.join(map(str, pool))} {len(targets)} {' '.join(map(str, targets))} {K}\n"
    out = subprocess.run(['bin/mitm'], input=line, capture_output=True, text=True).stdout.split('\n')
    res = {}
    for ln in out:
        if not ln.startswith('T '): continue
        f = ln.split(); t, k = int(f[1]), int(f[2])
        res[t] = (k, [(int(f[i + 3]), f[i], int(f[i + 1]), int(f[i + 2])) for i in range(3, len(f), 4)])
    return res


def run(k, F=None, K=5):
    p = P[k]; prog = B[k]; T = set(p.targets); S = set(p.starts)
    regs = list(p.starts) + [None] * 48; first = None; built = {}
    for s, (op, i, j, d) in enumerate(prog):
        v = apply_op(op, regs[i], regs[j]); regs[d] = v
        if first is None and v in T and v not in S: first = s
    F = first if F is None else F
    dag = needed_recipes(p, recipes_of(p, prog))
    pre = {v: r for v, r in recipes_of(p, prog[:F]).items() if v in dag}   # scaffold values that the best program uses
    vals = dict(pre); pool = list(dict.fromkeys(list(p.starts) + list(pre)))
    open_t = [t for t in dict.fromkeys(p.targets) if t not in vals and t not in S]
    t0 = time.time(); rounds = 0
    while open_t:
        KK = K if len(pool) <= 60 else min(K, 4)
        res = mitm(pool, p.limit, open_t, KK)
        c = min(r[0] for r in res.values())
        if c > KK: print(f"  stuck: {len(open_t)} targets need > {KK} ops"); break
        for t in open_t:
            if res[t][0] == c:
                for r, op, a, b in res[t][1]:
                    if r not in vals and r not in S: vals[r] = (op, a, b); pool.append(r)
        open_t = [t for t in open_t if t not in vals]
        rounds += 1
    print(f"{k}: best {len(prog)}, scaffold F={F} ({len(pre)} values used later) -> scaffold + greedy exact = {len(vals)}"
          f"{' + stuck ' + str(len(open_t)) if open_t else ''}  [{rounds} rounds, {time.time() - t0:.0f}s]", flush=True)
    return len(vals), open_t


if __name__ == '__main__':
    run(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] != '-' else None, int(sys.argv[3]) if len(sys.argv) > 3 else 5)
