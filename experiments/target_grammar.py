"""Exp 6: how do the best programs build targets? For each target in big puzzles: the recipe one and two levels deep,
with operand magnitudes (log10 buckets) and whether operands are shared (serve >= 2 targets), private, start or target."""
import sys, math, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, needed_recipes, recipes_of
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
lv1 = collections.Counter(); lv2 = collections.Counter(); mag = collections.Counter(); mulmag = collections.Counter(); npz = 0
for k, p in P.items():
    if len(p.targets) < 28: continue
    npz += 1
    rec = needed_recipes(p, recipes_of(p, B[k])); S = set(p.starts); T = set(p.targets) - S
    cnt = collections.Counter()
    for t in T:
        st, seen = [t], set()
        while st:
            v = st.pop()
            if v in seen or v in S: continue
            seen.add(v); _, a, b = rec[v]; st += [a, b]
        cnt.update(seen)
    def kind(v): return 'S' if v in S else 'T' if v in T else ('sh' if cnt[v] >= 2 else 'pr')
    def lg(v): return int(math.log10(v))
    for t in T:
        op, a, b = rec[t]
        big, small = (a, b) if a >= b else (b, a)
        lv1[(op, kind(big), kind(small))] += 1
        if op in '+-': mag[lg(small)] += 1
        if big in rec and big not in S:
            op2, a2, b2 = rec[big]; lv2[(op, op2)] += 1
            if op2 == '*': mulmag[(lg(max(a2, b2)), lg(min(a2, b2)))] += 1
        if op == '*': mulmag[(lg(big), lg(small))] += 1
print(f"{npz} puzzles")
print("target = big op small (op, kind big, kind small):"); [print("  ", k, v) for k, v in lv1.most_common(12)]
print("for +/- targets, log10 of the small operand:", sorted(mag.items()))
print("(target op, op of its big operand):", lv2.most_common(8))
print("products feeding targets, (log10 big, log10 small):", mulmag.most_common(14))
