"""Exp 27: backward-splitting constructor (shortest-linear-program style) as a source of starts.
Part 1 (construct): from scratch. Part 2 (hybrid): keep the values < 2^cut of the fleongg rough start (ENGINE_DIR/starts.csv),
rebuild the rest by backward splitting. usage: python3 experiments/backward_split.py ENGINE_DIR"""
import sys, math, random, csv, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import Puzzle, load_puzzles, read_submission, recipes_of, needed_recipes

def construct(p: Puzzle, rng, BPO=9.0, temp=0.6, maxk=1 << 40, two=True, twoV=False, seed_rec=None):
    L = p.limit
    rec = {}                      # value -> (op, a, b)
    V = set(p.starts); s0 = min(p.starts)
    def addV(v, r):
        if v not in V: rec[v] = r; V.add(v)
    if 1 not in V: addV(1, ('/', s0, s0))
    for v, r in (seed_rec or {}).items(): addV(v, r)
    P = set(t for t in p.targets if t not in V)
    prec = {}                     # pending value -> recipe (operands may be pending, all smaller or in V)
    resolved = {}
    h = lambda w: 0.0 if (w in V or w in P) else 1.0 + math.log2(w) / BPO
    order = []
    while P:
        q = max(P); P.discard(q)
        Ys = sorted(V | P)
        Yset = V | P
        opts = []                 # (cost, recipe, new pendings)
        S2 = {}
        if two:
            Yl = [y for y in Ys if y < q] if not twoV else sorted(V)
            for i, b in enumerate(Yl):
                for c in Yl[i:]:
                    for w, r in ((b + c, ('+', b, c)), (c - b, ('-', c, b)), (b * c, ('*', b, c))):
                        if 1 <= w <= L and w not in Yset and w not in S2: S2[w] = r
                    if c % b == 0 and b > 1:
                        w = c // b
                        if w not in Yset and w not in S2: S2[w] = ('/', c, b)
            for a in Ys:
                for w, r in ((q - a, ('+', a, q - a)), (a - q, ('-', a, a - q)), (q + a, ('-', q + a, a))):
                    if w in S2 and w > 0: opts.append((1.0, r, (), (w, S2[w])))
                if a > 1 and q % a == 0 and (q // a) in S2: opts.append((1.0, ('*', a, q // a), (), (q // a, S2[q // a])))
        for a in Ys:
            # q = a + w
            if a < q:
                w = q - a; opts.append((h(w), ('+', a, w), (w,), None))
            # q = a - w (a in V, any size) or q = w - a (w = q + a > q only if a pending? skip)
            if a > q and a in V:
                w = a - q; opts.append((h(w), ('-', a, w), (w,), None))
            if a >= 2 and a < q and q % a == 0:
                w = q // a; opts.append((h(w), ('*', a, w), (w,), None))
            if a >= 2 and a < q and a <= maxk:
                m, r = divmod(q, a)
                if r and m >= 2:
                    c = h(m) + h(r) + 1.0   # extra instruction for the product k*m
                    opts.append((c, ('kmr', a, m, r), (m, r), None))
        best = min(o[0] for o in opts)
        ws = [math.exp(-(o[0] - best) / temp) for o in opts]
        o = rng.choices(opts, ws)[0]
        if o[1][0] == 'kmr':
            _, k, m, r = o[1]; km = k * m
            prec[q] = ('+', km, r); prec[km] = ('*', k, m)
            for w in (m, r):
                if w not in V and w not in prec: P.add(w)
        else:
            prec[q] = o[1]
            if o[3]:
                w, r = o[3]; prec[w] = r
                for x in (r[1], r[2]):
                    if x not in V and x not in prec: P.add(x)
            for w in o[2]:
                if w not in V and w not in prec: P.add(w)
    rec.update({v: r for v, r in prec.items() if v not in p.starts})
    return rec

def prune(p, rec):
    S = set(p.starts); need = {}; st = [t for t in p.targets if t not in S]
    while st:
        v = st.pop()
        if v in need or v in S: continue
        need[v] = rec[v]; st += [need[v][1], need[v][2]]
    return need

if __name__ == '__main__':
    csv.field_size_limit(1 << 30)
    P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
    R0 = {}
    for r in csv.DictReader(open(sys.argv[1] + '/starts.csv')): R0.setdefault(r['id'], json.loads(r['program']))
    for k in [k for k in sorted(R0) if len(P[k].targets) >= 28][:8]:
        p = P[k]; rec = needed_recipes(p, recipes_of(p, R0[k]))
        out = []
        for cut in (16, 20, 26, 32):
            seed = {v: r for v, r in rec.items() if v < (1 << cut)}   # closed under ancestors? operands smaller not guaranteed
            # keep only seed values whose whole cone is in seed
            ok = {}
            def good(v):
                if v in p.starts: return True
                if v not in seed: return False
                if v in ok: return ok[v]
                ok[v] = False; _, a, b = seed[v]; ok[v] = good(a) and good(b); return ok[v]
            seed = {v: r for v, r in seed.items() if good(v)}
            best = min(len(prune(p, construct(p, random.Random(s), bpo, 0.1, seed_rec=seed))) for s in range(3) for bpo in (2, 4))
            out.append((cut, len(seed), best))
        print(k, 'best', len(B[k]), 'rough start', len(R0[k]), 'hybrid (cut bits, kept, length):', out, flush=True)
