"""Shorter neutral start for puzzles with many targets: 40 constants (growing sums), every target by a small beam search as (..(a*b +- d)*c +- e..). Nothing from any known solution."""
import functools
def consts(L, n=40):
    C = [1, 2, 3, 4, 5, 6, 7, 8]; o = [(1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7)]
    while len(C) < n and C[-1] + C[-3] <= L: o.append((C[-1], C[-3])); C.append(C[-1] + C[-3])
    return C, o
@functools.lru_cache(None)
def table(L, n=40):   # value -> (a, b, sign, d): a*b, a*b + d, a*b - d, cheapest first
    C, _ = consts(L, n); T = {}
    for i, a in enumerate(C):
        for b in C[:i + 1]:
            if a * b <= L: T.setdefault(a * b, (a, b, 0, 0))
    for i, a in enumerate(C):
        for b in C[:i + 1]:
            m = a * b
            for d in C:
                if m + d <= L: T.setdefault(m + d, (a, b, 1, d))
                if m > d and m <= L: T.setdefault(m - d, (a, b, -1, d))
    return T
@functools.lru_cache(None)
def plan(t, L, W=100):
    C, _ = consts(L); T = table(L); S = set(C); F = [(t, ())]
    for depth in range(30):
        h = [(x, q) for x, q in F if x in S or x in T]
        if h:
            c = lambda e: 0 if e[0] in S else 1 + (T[e[0]][2] != 0); x, q = min(h, key=c); return x, q
        N = {}
        for x, q in F:
            for c in C[1:]:
                r = x % c
                if r == 0: N.setdefault(x // c, q + ((c, 0, 0),))
                for d in C:
                    if d >= x or x // c * c + d > L + c: break
                    if (x - d) % c == 0 and x > d: N.setdefault((x - d) // c, q + ((c, 1, d),))
                    if x + d <= L and (x + d) % c == 0: N.setdefault((x + d) // c, q + ((c, -1, d),))
        F = sorted(N.items())[:W]
    raise ValueError(t)
def chain2(p):
    s = len(p.starts); C, o = consts(p.limit); T = table(p.limit); tmp = 47; one = 46; free = [r for r in range(s, 46)] + list(range(s)); reg = {1: one}; g = [['/', 0, 0, one]]
    for v, (a, b) in zip(C[1:], o): reg[v] = free.pop(0); g.append(['+', reg[a], reg[b], reg[v]])
    for t in sorted(p.targets):
        if t in p.starts: continue
        x, q = plan(t, p.limit); cur = reg.get(x)
        if cur is None:
            a, b, sg, d = T[x]; g.append(['*', reg[a], reg[b], tmp]); cur = tmp
            if sg: g.append(['+' if sg > 0 else '-', tmp, reg[d], tmp])
        elif not q: g.append(['*', cur, one, tmp])
        for c, sg, d in reversed(q):
            g.append(['*', cur, reg[c], tmp]); cur = tmp
            if sg: g.append(['+' if sg > 0 else '-', tmp, reg[d], tmp])
    return g
