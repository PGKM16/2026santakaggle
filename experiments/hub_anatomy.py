"""Exp 28a: how do targets hang on shared mid-size values ("hubs") in the best programs? For every cone value v of
25-40 bits that is shared (in >= 2 target cones), and every target t whose cone holds v: Q = round(t / v), r = t - Q v.
Reports bit sizes of Q and |r|, and whether Q / r are themselves values of the program (i.e. t = Q*v +- r literally).
usage: python3 experiments/hub_anatomy.py [N_PUZZLES=200]"""
import sys, collections, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
N = int(sys.argv[1]) if len(sys.argv) > 1 else 200
ids = [k for k, p in P.items() if len(p.targets) >= 28]; random.Random(1).shuffle(ids)
qb = collections.Counter(); rb = collections.Counter(); lit = collections.Counter(); hubs = []; nh = 0
for k in ids[:N]:
    p = P[k]; rec = needed_recipes(p, recipes_of(p, B[k])); S = set(p.starts); vals = set(rec) | S
    cones = {}
    for t in set(p.targets) - S:
        seen, st = set(), [t]
        while st:
            v = st.pop()
            if v in S or v in seen: continue
            seen.add(v); st += [rec[v][1], rec[v][2]]
        cones[t] = seen
    f = collections.Counter(v for c in cones.values() for v in c)
    for v, n in f.items():
        if n < 2 or not (25 <= v.bit_length() <= 40) or v in p.targets: continue
        nh += 1; hubs.append(n)
        for t, c in cones.items():
            if v not in c: continue
            Q = (t + v // 2) // v; r = abs(t - Q * v); qb[Q.bit_length() // 5 * 5] += 1; rb[r.bit_length() // 5 * 5] += 1
            lit['Q in program' if Q in vals else 'Q not'] += 1; lit['r in program' if (r in vals or r == 0) else 'r not'] += 1
print(f'{N} puzzles, {nh} shared 25-40-bit values, mean fan-out {sum(hubs)/len(hubs):.1f}, fan-out>=3: {sum(h>=3 for h in hubs)/len(hubs):.2f}')
print('Q bits', sorted(qb.items())); print('|r| bits', sorted(rb.items())); print(dict(lit))
