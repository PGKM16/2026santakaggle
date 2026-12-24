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


def _order(p, old_prog, rec, noise=0.0, seed=0):
    S = set(p.starts); pos = {}
    for i, v in enumerate(values_of(p, old_prog)): pos.setdefault(v, i)
    users = {v: set() for v in list(S) + list(rec)}
    for v, (_, a, b) in rec.items(): users[a].add(v); users[b].add(v)
    rng = random.Random(seed); pr = {}
    def prio(v):
        if v not in pr:
            if v in pos: pr[v] = pos[v] + noise * rng.random() * 10
            else: u = [prio(w) for w in users[v]]; pr[v] = (min(u) if u else len(pos)) - 1e-3
        return pr[v]
    for v in rec: prio(v)
    indeg = {v: len({o for o in rec[v][1:] if o not in S}) for v in rec}; h = [(pr[v], v) for v in rec if indeg[v] == 0]; heapq.heapify(h); order = []
    while h:
        _, v = heapq.heappop(h); order.append(v)
        for u in users[v]:
            indeg[u] -= 1
            if indeg[u] == 0: heapq.heappush(h, (pr[u], u))
    return order, users


def _assign(p, order, rec, users):
    left = {v: len(u) for v, u in users.items()}; reg = {}; R = [None] * p.registers
    for i, v in enumerate(p.starts): R[i] = v; reg.setdefault(v, i)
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


def anneal_schedule(p, old_prog, rec, iters=30000, seed=0):
    """Order from the old program, then simulated annealing on the order (move one value inside the window its operands and users allow) until
    no step needs more than p.registers live values; registers assigned along the order. None if it never fits."""
    order, users = _order(p, old_prog, rec, seed=seed); S = set(p.starts); N = len(order); Rr = p.registers
    nus = {v: len(u) for v, u in users.items()}
    def cost(o):
        rem = dict(nus); live = sum(1 for v in set(p.starts) if rem[v] > 0); over = 0
        for v in o:
            _, a, b = rec[v]; dy = 0
            rem[a] -= 1; dy += rem[a] == 0
            if b != a: rem[b] -= 1; dy += rem[b] == 0
            live -= dy
            if live >= Rr: over += live - Rr + 1
            if rem[v] > 0: live += 1
        return over
    c = cost(order); rng = random.Random(seed)
    if c:
        import math
        pos = {v: i for i, v in enumerate(order)}
        for it in range(iters):
            i = rng.randrange(N); v = order[i]; lo, hi = 0, N - 1
            for o in rec[v][1:]:
                if o not in S: lo = max(lo, pos[o] + 1)
            for w in users[v]: hi = min(hi, pos[w] - 1)
            if hi <= lo: continue
            j = rng.randint(lo, hi)
            if j == i: continue
            o2 = order[:i] + order[i + 1:]; o2.insert(j if j < i else j, v)
            c2 = cost(o2); T = 0.6 * (1 - it / iters) + 0.05
            if c2 <= c or rng.random() < math.exp((c - c2) / T):
                order = o2; c = c2; pos = {u: k for k, u in enumerate(order)}
                if not c: break
    return _assign(p, order, rec, users) if c == 0 else None
