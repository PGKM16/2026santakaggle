"""Exp 11: can the independent-family slack explain the 4,790-instruction gap to #1?
(a) Where public progress came from: per-family savings 20 Nov -> 22 Nov -> now.
(b) Empirical headroom: savings if every puzzle matched the p10 / p25 instr-per-target-bit of its peer group
    (same family, same #starts bucket, same limit decade).
usage: python experiments/gap_accounting.py
"""
import csv, json, math, sys, collections
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission

csv.field_size_limit(1 << 30)
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
RAW = 'data/raw/santa-2026-dag-lns-programs/'
FAM = {r['id']: r['fam'] for r in csv.DictReader(open(RAW + 'families.csv'))}
def lens(f): return {r['id']: len(json.loads(r['program'])) for r in csv.DictReader(open(RAW + f))}
H = {'20nov': lens('frontier_20nov.csv'), '22nov': lens('frontier_22nov.csv'), 'now': {k: len(v) for k, v in B.items()}}
GAP = 124156 - 119366

fams = collections.defaultdict(list)
for k in P: fams[FAM.get(k, '?')].append(k)
print(f"gap to #1: {GAP}\n\n(a) public progress by family")
print(f"  {'family':15s} {'n':>4s} {'20nov':>7s} {'22nov':>7s} {'now':>7s}  {'saved':>6s} {'%':>6s}  {'since22':>7s} {'%':>6s}  share_of_saving")
tot = {s: sum(H[s][k] for k in P) for s in H}
for f, ks in sorted(fams.items(), key=lambda x: -sum(H['now'][k] for k in x[1])):
    a, b, c = (sum(H[s][k] for k in ks) for s in ('20nov', '22nov', 'now'))
    print(f"  {f:15s} {len(ks):4d} {a:7d} {b:7d} {c:7d}  {a - c:6d} {(a - c) / a:6.1%}  {b - c:7d} {(b - c) / b:6.1%}  {(b - c) / (tot['22nov'] - tot['now']):6.1%}")
print(f"  {'total':15s} {len(P):4d} {tot['20nov']:7d} {tot['22nov']:7d} {tot['now']:7d}  {tot['20nov'] - tot['now']:6d}         {tot['22nov'] - tot['now']:7d}")

print("\n(b) empirical headroom: match the p-th percentile of instr/target-bit within peer group (family, #starts<=2/3-4/5+, limit decade, #targets)")
def bucket(k):
    p = P[k]; ns = len(p.starts)
    return (FAM.get(k, '?'), 0 if ns <= 2 else 1 if ns <= 4 else 2, int(math.log10(p.limit)), len(p.targets))
def bits(k): p = P[k]; return sum(math.log2(t) for t in set(p.targets) - set(p.starts))
G = collections.defaultdict(list)
for k in P:
    if len(P[k].targets) >= 28: G[bucket(k)].append(k)
for q in (10, 25):
    sav = collections.Counter(); cnt = collections.Counter()
    for g, ks in G.items():
        if len(ks) < 5: continue
        r = np.array([H['now'][k] / bits(k) for k in ks]); ref = np.percentile(r, q)
        for k, x in zip(ks, r): sav[g[0]] += max(0.0, H['now'][k] - ref * bits(k)); cnt[g[0]] += 1
    print(f"  p{q}: " + ", ".join(f"{f} {sav[f]:.0f} ({cnt[f]} puz)" for f in sorted(sav, key=lambda f: -sav[f])) + f"  | total {sum(sav.values()):.0f}")
