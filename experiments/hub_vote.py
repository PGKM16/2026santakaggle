"""Exp 28b: can hubs be designed by voting? Dictionary D = program values < 2^DB of the best program (generous: the
real dictionary is known). Quotients Q = D u {a*b : a, b in D} within [2^8, 2^26]. For a target t and quotient Q the
hubs p with |t - Q p| <= R form an interval; a hub serves t if some Q puts it in t's interval. Find hubs (25-40 bits)
covering the most distinct targets: sweep line over all intervals. Real targets vs random targets of the same bit
lengths (null), same D. DICT=gen (env): D = everything <= 2 ops from the starts (< 2^DB), Q = D u (1-op values x 1-op values): no knowledge of the
best program. usage: python3 experiments/hub_vote.py [N=10] [LOGR=15] [DB=15]"""
import sys, os, random, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
N, LR, DB = [int(x) for x in sys.argv[1:4]] + [10, 15, 15][len(sys.argv) - 1:]
ids = [k for k, p in P.items() if len(p.targets) >= 28]; random.Random(2).shuffle(ids); rng = random.Random(3)

def cover(T, Qs, R):
    ev = []
    for i, t in enumerate(T):
        for Q in Qs:
            lo, hi = -(-(t - R) // Q), (t + R) // Q
            if hi < lo or hi < 1 << 25 or lo >= 1 << 40: continue
            ev.append((lo, 0, i)); ev.append((hi, 1, i))
    ev.sort(); act = collections.Counter(); best = []; cur = 0
    for x, kind, i in ev:                       # count distinct targets with an active interval
        if kind == 0:
            act[i] += 1; cur += act[i] == 1
            if cur >= 2: best.append(cur)
        else:
            act[i] -= 1; cur -= act[i] == 0
    h = collections.Counter(best); return max(best, default=1), h.get(3, 0) + sum(v for c, v in h.items() if c > 3), len(ev) // 2

print('puzzle | intervals | real: max targets per hub, #events with >=3 | null (random targets): same')
for k in ids[:N]:
    p = P[k]
    if os.environ.get('DICT') == 'gen':
        def step(A):
            out = set(A)
            for a in A:
                for b in A:
                    for v in (a + b, a - b, a * b, a // b if b and a % b == 0 else 0):
                        if 0 < v < 1 << DB: out.add(v)
            return out
        D1 = step(set(p.starts)); D = sorted(step(D1)); D1 = sorted(D1)
        Qs = sorted({q for q in D + [a * b for a in D1 for b in D1 if a <= b] if 1 << 8 <= q < 1 << 26})
    else:
        rec = needed_recipes(p, recipes_of(p, B[k])); D = sorted({v for v in rec if v < 1 << DB} | set(p.starts))
        Qs = sorted({q for q in D + [a * b for a in D for b in D if a <= b] if 1 << 8 <= q < 1 << 26})
    T = sorted(set(p.targets) - set(p.starts)); Tn = [rng.randrange(1 << (t.bit_length() - 1), 1 << t.bit_length()) for t in T]
    a, b, n = cover(T, Qs, 1 << LR); c, d, _ = cover(Tn, Qs, 1 << LR)
    print(f'{k} | {n} | {a}, {b} | {c}, {d}', flush=True)
