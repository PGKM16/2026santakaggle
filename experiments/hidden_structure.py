"""Exp 8: do targets carry hidden generator structure? Compare real puzzles with random numbers of equal magnitude.
Signals: (1) target triples Ti = Tj op Tk (with starts), (2) pairs with Ti*q - Tj*p tiny for small q, (3) LLL relations
a*Ti + b*Tj + c*Tk + d = 0 with small coefficients, (4) large gcds of targets / of target differences."""
import csv, json, math, random, sys, itertools, collections
from pathlib import Path
from fractions import Fraction
from fpylll import IntegerMatrix, LLL
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles

def triples(S, T):
    V = sorted(set(S) | set(T)); H = set(V); n = 0
    for t in set(T) - set(S):
        hit = False
        for a in V:
            if a >= t: break
            if (t - a) in H or (t + a) in H or (t % a == 0 and t // a in H) or (a > 1 and t * a in H): hit = True; break
        n += hit
    return n

def pair_rel(T, Q=10**4):          # pairs with |Ti*q - Tj*p| < Tj / Q^3 for some q <= Q  (random: ~Tj/Q)
    n = 0
    for x, y in itertools.combinations(sorted(T), 2):
        f = Fraction(x, y).limit_denominator(Q); p, q = f.numerator, f.denominator
        if abs(x * q - y * p) * Q ** 3 < y: n += 1
    return n

def lll_rel(T, k=3, trials=300, rng=random.Random(0)):
    """best log10 of max |coef| over random k-subsets (+constant column); random numbers give ~ bits/(k) digits"""
    best = []
    T = list(T)
    for _ in range(trials):
        sub = rng.sample(T, k); W = 2 ** 80
        rows = [[1 if i == j else 0 for j in range(k + 1)] + [sub[i] * W] for i in range(k)] + [[0] * k + [1] + [W]]
        M = IntegerMatrix.from_matrix(rows); LLL.reduction(M)
        for r in range(M.nrows):
            row = [M[r, j] for j in range(k + 2)]
            if row[-1] == 0 and any(row[:k]):
                best.append(math.log10(max(abs(c) for c in row[:k + 1]) + 1)); break
    return sorted(best)[:5] if best else []

def gcds(T):
    T = sorted(T); g1 = max((math.gcd(a, b) for a, b in itertools.combinations(T, 2)), default=1)
    D = [b - a for a, b in zip(T, T[1:])]; g2 = max((math.gcd(a, b) for a, b in itertools.combinations(D, 2)), default=1)
    return math.log10(g1), math.log10(g2)

def rand_like(T, rng):
    return [rng.randrange(10 ** int(math.log10(t)), 10 ** (int(math.log10(t)) + 1)) for t in T]

def report(name, S, T, rng):
    R = rand_like(T, rng)
    lr, lrr = lll_rel(T, trials=150), lll_rel(R, trials=150)
    print(f"{name:28s} n={len(T):2d} triples {triples(S, T):2d} (rand {triples(S, R):2d}) | pairs {pair_rel(T):2d} (rand {pair_rel(R):2d}) | "
          f"LLL best log10|coef| {lr[:1]} (rand {lrr[:1]}) | log10 gcd T {gcds(T)[0]:.1f} diff {gcds(T)[1]:.1f} (rand {gcds(R)[0]:.1f}/{gcds(R)[1]:.1f})", flush=True)

rng = random.Random(1)
pr = list(csv.DictReader(open('data/practice_puzzles.csv')))
for fam in ['independent', 'mixed', 'multiplicative', 'shared']:
    for x in [x for x in pr if x['family'] == fam and len(json.loads(x['targets'])) >= 28][:3]:
        report(f"practice {fam}", json.loads(x['starting_values']), json.loads(x['targets']), rng)
fam = {}
fp = Path('data/raw/santa-2026-dag-lns-programs/families.csv')
if fp.exists():
    for r in csv.DictReader(open(fp)): fam[r['id']] = r['fam']
P = load_puzzles('data/puzzles.csv')
for f in ['independent', 'mixed', 'multiplicative', 'shared']:
    for k in [k for k in sorted(P) if fam.get(k) == f and len(P[k].targets) >= 28][:3]:
        report(f"scored {k} ({f})", P[k].starts, P[k].targets, rng)
