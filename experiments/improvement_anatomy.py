"""Exp 5: anatomy of real improvements. Compare the public frontier of 22 Nov with today's best: for every puzzle that got
shorter, how many values were removed / added, and were the removed ones shared scaffold or private chains?"""
import sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, needed_recipes, recipes_of
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
OLD = read_submission('data/raw/santa-2026-dag-lns-programs/frontier_22nov.csv')
def vset(p, prog): return set(needed_recipes(p, recipes_of(p, prog)))
def serves(p, prog):
    rec = needed_recipes(p, recipes_of(p, prog)); S = set(p.starts); cnt = collections.Counter()
    for t in set(p.targets) - S:
        st, seen = [t], set()
        while st:
            v = st.pop()
            if v in seen or v in S: continue
            seen.add(v); _, a, b = rec[v]; st += [a, b]
        cnt.update(seen)
    return cnt
shape = collections.Counter(); gain_by_shape = collections.Counter(); rm_kind = collections.Counter(); n = tot = 0
for k, p in P.items():
    if len(p.targets) < 28 or len(B[k]) >= len(OLD[k]): continue
    a, b = vset(p, OLD[k]), vset(p, B[k]); g = len(OLD[k]) - len(B[k]); n += 1; tot += g
    rm, ad = len(a - b), len(b - a)
    bucket = (min(rm // 5 * 5, 50), min(ad // 5 * 5, 50))
    shape[bucket] += 1; gain_by_shape[bucket] += g
    sv = serves(p, OLD[k])
    for v in a - b: rm_kind['shared' if sv[v] >= 2 else 'private'] += 1
print(f"{n} big puzzles improved since 22 Nov, {tot} instructions")
print("removed values: ", dict(rm_kind))
print("(removed, added) buckets of 5 -> puzzles, gain:")
for kk in sorted(shape, key=lambda x: -gain_by_shape[x])[:15]: print(f"  rm {kk[0]:2d}-{kk[0]+4:2d} add {kk[1]:2d}-{kk[1]+4:2d}: {shape[kk]:4d} puzzles, gain {gain_by_shape[kk]}")
small = [(len(vset(P[k], OLD[k]) - vset(P[k], B[k])), k) for k in P if len(P[k].targets) >= 28 and len(B[k]) < len(OLD[k])]
print("puzzles whose improvement removed <= 6 values:", sum(1 for r, _ in small if r <= 6))
