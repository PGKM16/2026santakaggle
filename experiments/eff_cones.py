"""Effective cone of a value X: its private cone (helpers only X needs), grown by helpers u whose other users can each be rewired to another recipe
from values outside the cone (0 new helpers). Rebuilding X with h < f_eff new helpers, plus the rewires, saves f_eff - h instructions.
usage: python experiments/eff_cones.py BANK.csv [BANK_NEW.csv]"""
import collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes, apply_op
def norm(r): return (r[0], *sorted(r[1:])) if r[0] in '+*' else r
def alt_recipes(p, R):
    """value -> set of recipes (op, a, b) with a, b existing values (starts or program values)."""
    vals = sorted(set(R) | set(p.starts)); have = set(vals); out = collections.defaultdict(set)
    for i, a in enumerate(vals):
        for b in vals[i:]:
            for op, x, y in (('+', a, b), ('*', a, b), ('-', b, a), ('-', a, b), ('/', b, a), ('/', a, b)):
                v = apply_op(op, x, y)
                if v is not None and v in R: out[v].add(norm((op, x, y)))
    return out
def eff_cone(p, R, X, alts, us, desc_of):
    keep = set(p.starts) | set(p.targets); c = set(); rew = {}
    def close():
        go = True
        while go:
            go = False
            for y in list(c | {X}):
                for o in R[y][1:]:
                    if o not in keep and o not in c and o != X and all(u in c or u == X or (u in rew and o not in rew[u][1:]) for u in us[o]): c.add(o); go = True
    close(); f0 = len(c); dX = desc_of(X); grew = True
    while grew:
        grew = False
        for y in list(c | {X}):
            for u in R[y][1:]:
                if u in keep or u in c or u == X or u in dX: continue
                others = [w for w in us[u] if w not in c and w != X and not (w in rew and u not in rew[w][1:])]
                plan = {}
                for w in others:
                    bad = c | {u, X} | desc_of(w)
                    alt = next((r for r in sorted(alts[w]) if r != norm(R[w]) and not (set(r[1:]) & bad)), None)
                    if alt is None: plan = None; break
                    plan[w] = alt
                if plan is None: continue
                rew.update(plan); c.add(u); close(); grew = True
    return f0, c, rew
def analyse(p, prog):
    R = needed_recipes(p, recipes_of(p, prog)); us = collections.defaultdict(set)
    for v, r in R.items():
        for o in r[1:]: us[o].add(v)
    memo = {}
    def desc_of(v):
        if v not in memo:
            d, st = {v}, [v]
            while st:
                for u in us[st.pop()]:
                    if u not in d: d.add(u); st.append(u)
            memo[v] = d
        return memo[v]
    alts = alt_recipes(p, R)
    return R, {X: eff_cone(p, R, X, alts, us, desc_of) for X in R}
if __name__ == '__main__':
    P = load_puzzles('data/puzzles.csv'); A = read_submission(sys.argv[1]); B = read_submission(sys.argv[2]) if len(sys.argv) > 2 else None
    H = collections.Counter(); per = {}
    ids = [k for k in P if len(P[k].targets) >= 28 and len(A[k]) / len(P[k].targets) >= 5]
    for k in ids:
        R, E = analyse(P[k], A[k]); per[k] = max(len(c) for _, c, _ in E.values())
        for f0, c, rew in E.values(): H[(f0, len(c))] += 1
    print('values by (private cone, effective cone):', sorted((k, v) for k, v in H.items() if k[1] >= 5))
    mx = collections.Counter(min(v, 9) for v in per.values()); print('puzzles >= 5 instr/target by largest effective cone:', sorted(mx.items()))
    if B:
        imp = {k for k in ids if len(B[k]) < len(A[k])}
        for t in (5, 6, 7, 8):
            w = [k for k in ids if per[k] >= t]; print(f'  eff cone >= {t}: {len(w)} puzzles, improved {sum(k in imp for k in w)} ({100 * sum(k in imp for k in w) / max(1, len(w)):.0f} %) | without: {sum(k in imp for k in ids if per[k] < t)} of {len(ids) - len(w)}')
