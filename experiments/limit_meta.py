"""Exp 13: does the value limit carry information? limit / max(target) distribution, cap near 1e18,
arithmetic ties to targets/starts, smoothness vs random, and cost vs headroom.
usage: python experiments/limit_meta.py
"""
import csv, math, collections, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission

P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
FAM = {r['id']: r['fam'] for r in csv.DictReader(open('data/raw/santa-2026-dag-lns-programs/families.csv'))}
rs = {k: p.limit / max(p.targets) for k, p in P.items()}
print('limit/maxT min %.3f max %.3f; limit == maxT: %d' % (min(rs.values()), max(rs.values()), sum(P[k].limit == max(P[k].targets) for k in P)))
h = collections.Counter(min(int((r - 1) / 0.25), 12) for r in rs.values())
for b in sorted(h): print(f"  [{1 + b * .25:.2f},{1.25 + b * .25:.2f}) {h[b]:4d}")
print('ratio < 1.25 with limit >= 9e17 (cap):', sum(1 for k, r in rs.items() if r < 1.25 and P[k].limit >= 9e17))
def rough(n, B=1000):
    for q in range(2, B):
        while n % q == 0: n //= q
    return n
print('1000-smooth part >= 1e6: limits', sum(P[k].limit // rough(P[k].limit) >= 10**6 for k in P),
      'random', sum(x // rough(x) >= 10**6 for x in (random.randrange(10**14, 10**18) for _ in range(len(P)))))
print('gcd(limit, a target) > 1e3:', sum(any(math.gcd(P[k].limit, t) > 1000 for t in P[k].targets) for k in P))
for fam in ('independent', 'mixed'):
    g = collections.defaultdict(list)
    for k, p in P.items():
        if FAM[k] != fam or len(p.targets) < 28: continue
        bits = sum(math.log2(t) for t in set(p.targets) - set(p.starts)); g[min(int(rs[k]), 3)].append(len(B[k]) / bits * 48)
    print(fam, 'instr per 48 target-bits by limit/maxT:', {f'{b}-{b + 1}': (len(v), round(sum(v) / len(v), 2)) for b, v in sorted(g.items())})
