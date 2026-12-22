"""Schedule a recipe map into the register file, keeping the order of an older program: kept values keep their old position, new values come just
before their first user. Fails (None) if more than p.registers values are live at some step. Cheap, and good when only a small part changed."""
import heapq, random
from .core import values_of
def warm_schedule(p, old_prog, rec, noise=0.0, seed=0):
    S = list(p.starts); Sset = set(S); pos = {}
    for i, v in enumerate(values_of(p, old_prog)): pos.setdefault(v, i)
    users = {v: [] for v in list(Sset) + list(rec)}
    for v, (_, a, b) in rec.items():
        users[a].append(v)
        if b != a: users[b].append(v)
    rng = random.Random(seed); pr = {}
    def prio(v, d=0):
        if v in pr: return pr[v]
        if v in pos and d == 0: pr[v] = pos[v] + noise * rng.random() * 10; return pr[v]
        u = [prio(w) for w in users[v]]; pr[v] = (min(u) if u else len(pos)) - 1e-3; return pr[v]
    for v in rec:
        if v not in pos: prio(v, 1)
        else: prio(v)
    indeg = {v: sum(1 for o in set(rec[v][1:]) if o not in Sset) for v in rec}; h = [(pr[v], v) for v in rec if indeg[v] == 0]; heapq.heapify(h); order = []
    while h:
        _, v = heapq.heappop(h); order.append(v)
        for u in set(users[v]):
            indeg[u] -= 1
            if indeg[u] == 0: heapq.heappush(h, (pr[u], u))
    if len(order) != len(rec): return None
    left = {v: len(set(users[v])) for v in users}; reg = {}; R = [None] * p.registers
    for i, v in enumerate(S): R[i] = v; reg.setdefault(v, i)
    prog = []
    for v in order:
        op, a, b = rec[v]; ra, rb = reg[a], reg[b]
        for o in {a, b}: left[o] -= 1
        d = next((i for i, x in enumerate(R) if x is None or (left.get(x, 0) <= 0 and reg.get(x) == i)), None)
        if d is None: return None
        old = R[d]
        if old is not None and reg.get(old) == d: del reg[old]
        R[d] = v; reg[v] = d; prog.append([op, ra, rb, d])
    return prog
