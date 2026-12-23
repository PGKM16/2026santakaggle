"""Exp E14: first-moment floor on program length, corrected for instruction order (exp 10 counted orderings).
A program = a set of L values, each with a recipe over the other values and the starts, acyclic. Number of such sets:
  A(0) = 1,  A(n) = sum_k>=1 (-1)^(k+1) C(n,k) w(n-k+s)^k A(n-k)      (labelled, k = values nobody uses);  sets = A(L) / L!
with w(m) = c m^2 recipes over m values; c is measured on the bank's own values (distinct results in [1, limit] / m^2).
For targets that are random numbers, expected number of programs of length L holding all T targets
  E(L) = A(L)/L! * prod_t (L_in / R_t),   L_in = values near the target's size, R_t = width of that size range.
Floor = smallest L with E(L) >= 1. Valid for random targets only (family 'independent'); registers are ignored, so the
true floor is higher. Two versions: 'loose' L_in = all L values, R_t = t; 'size' uses the share of bank values within 2x of t.
usage: python experiments/counting_floor.py FAMILIES_CSV"""
import csv, sys, math, collections, statistics as st
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, needed_recipes, recipes_of
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
FAM = {r['id']: r.get('fam') or r.get('family') for r in csv.DictReader(open(sys.argv[1]))}
def analyse(k):
    p = P[k]; rec = needed_recipes(p, recipes_of(p, B[k])); S = sorted(set(p.starts)); V = [v for v in rec if v not in set(S)]
    T = [t for t in set(p.targets) if t not in set(S)]; allv = sorted(set(S) | set(V)); m = len(allv); res = set()
    for i, a in enumerate(allv):
        for b in allv[i:]:
            for r in (a + b, b - a, a * b, b // a if b % a == 0 else 0):
                if 1 <= r <= p.limit: res.add(r)
    c = len(res) / m ** 2; s = len(S); top = max(len(V) + 60, 80)
    A = [1]   # exact integers: c as a fraction
    cn = round(c * 1000)
    w = [max(1, cn * (s + i) ** 2 // 1000) for i in range(top + 1)]
    for n in range(1, top + 1): A.append(sum((-1) ** (q + 1) * math.comb(n, q) * w[n - q] ** q * A[n - q] for q in range(1, n + 1)))
    def lg(x): h = max(0, x.bit_length() - 60); return math.log2(x >> h) + h
    logs = [lg(A[n]) - math.lgamma(n + 1) / math.log(2) for n in range(top + 1)]; arr = np.array(allv, dtype=float); lo = sz = None
    share = [max(1, sum((arr > t / 2) & (arr < 2 * t))) / m for t in T]
    for L in range(len(T), top + 1):
        if lo is None and logs[L] + sum(math.log2(L / t) for t in T) >= 0: lo = L
        if sz is None and logs[L] + sum(math.log2(max(1, L * f) / (1.5 * t)) for t, f in zip(T, share)) >= 0: sz = L
    L = len(V)
    return dict(k=k, fam=FAM.get(k), L=L, T=len(T), c=c, lo=lo, sz=sz, bits=st.mean(math.log2(t) for t in T), per=(logs[L] - logs[L - 10]) / 10)
if __name__ == '__main__':
    ids = sorted(k for k in P if len(P[k].targets) >= 28)
    with Pool(4) as pool: R = pool.map(analyse, ids, chunksize=4)
    g = collections.defaultdict(list)
    for r in R: g[r['fam']].append(r)
    for f, v in g.items():
        ok = [r for r in v if r['lo'] and r['sz']]; L = sum(r['L'] for r in ok); a = sum(r['lo'] for r in ok); b = sum(r['sz'] for r in ok)
        print(f"{f}: n={len(v)} (floor found {len(ok)}) values {L}  loose floor {a} ({100*(1-a/L):.1f} % below)  size-aware floor {b} ({100*(1-b/L):.1f} % below)  recipes c {st.mean(r['c'] for r in v):.2f} m^2, bits per extra value {st.mean(r['per'] for r in v):.2f}, target bits {st.mean(r['bits'] for r in v):.1f}, values/target {st.mean(r['L']/r['T'] for r in v):.2f}")
        ok.sort(key=lambda r: r['L'] / r['sz']); print('   L/size floor min/median/max', *(f"{ok[i]['L']/ok[i]['sz']:.2f}" for i in (0, len(ok)//2, -1)), 'below floor:', sum(r['L'] < r['sz'] for r in ok), ' below loose:', sum(r['L'] < r['lo'] for r in ok))
