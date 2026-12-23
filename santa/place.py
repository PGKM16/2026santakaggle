"""Place a value set into the register file: simulated annealing over the order AND the recipe of every value (any recipe from values computed
earlier), started from an old program's order. Recipe choice matters: the same values can need fewer live registers with other operands.
place(p, old_prog, rec) -> program or None."""
import math, random
from .core import apply_op
from .warm import _order, _assign


def all_recipes(p, vals):
    have = sorted(set(vals) | set(p.starts)); V = set(vals); out = {v: set() for v in vals}
    for i, a in enumerate(have):
        for b in have[i:]:
            for op, x, y in (('+', a, b), ('*', a, b), ('-', b, a), ('-', a, b), ('/', b, a), ('/', a, b)):
                v = apply_op(op, x, y)
                if v is not None and v in V and v != x and v != y: out[v].add((op, x, y))
    return out


def place(p, old_prog, rec, iters=40000, seed=0, opts=None):
    S = set(p.starts); rec = dict(rec); opts = opts or all_recipes(p, rec)
    for v in rec: opts.setdefault(v, set()).add(rec[v])
    order, _ = _order(p, old_prog, rec, seed=seed); N = len(order); Rr = p.registers; rng = random.Random(seed)
    def users_of(rc):
        us = {v: set() for v in list(S) + list(rc)}
        for v, (_, a, b) in rc.items(): us[a].add(v); us[b].add(v)
        return us
    def cost(o, rc):
        rem = {}
        for v, (_, a, b) in rc.items():
            rem[a] = rem.get(a, 0) + 1
            if b != a: rem[b] = rem.get(b, 0) + 1
        live = sum(1 for v in S if rem.get(v, 0) > 0); over = 0
        for v in o:
            _, a, b = rc[v]; dy = 0
            rem[a] -= 1; dy += rem[a] == 0
            if b != a: rem[b] -= 1; dy += rem[b] == 0
            live -= dy
            if live >= Rr: over += live - Rr + 1
            if rem.get(v, 0) > 0: live += 1
        return over
    c = cost(order, rec); pos = {v: i for i, v in enumerate(order)}; us = users_of(rec); multi = [v for v in rec if len(opts[v]) > 1]
    for it in range(iters if c else 0):
        T = 0.8 * (1 - it / iters) + 0.05
        if multi and rng.random() < 0.4:                    # switch the recipe of one value
            v = rng.choice(multi); cand = [r for r in opts[v] if r != rec[v] and all(o in S or pos[o] < pos[v] for o in r[1:])]
            if not cand: continue
            r = rng.choice(sorted(cand)); old = rec[v]; rec[v] = r; c2 = cost(order, rec)
            if c2 <= c or rng.random() < math.exp((c - c2) / T):
                c = c2
                for o in set(old[1:]): us[o].discard(v)
                for o in set(r[1:]): us[o].add(v)
            else: rec[v] = old
        else:                                               # move one value inside its window
            i = rng.randrange(N); v = order[i]; lo, hi = 0, N - 1
            for o in rec[v][1:]:
                if o not in S: lo = max(lo, pos[o] + 1)
            for w in us[v]: hi = min(hi, pos[w] - 1)
            if hi <= lo: continue
            j = rng.randint(lo, hi)
            if j == i: continue
            o2 = order[:i] + order[i + 1:]; o2.insert(j, v); c2 = cost(o2, rec)
            if c2 <= c or rng.random() < math.exp((c - c2) / T): order = o2; c = c2; pos = {u: k for k, u in enumerate(order)}
        if not c: break
    if c: return None
    return _assign(p, order, rec, users_of(rec))
