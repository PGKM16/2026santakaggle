"""Exp 8b: large common factors between targets (planted by the generator?) and whether the best programs use them."""
import csv, math, itertools, collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, needed_recipes, recipes_of
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
fam = {r['id']: r['fam'] for r in csv.DictReader(open('data/raw/santa-2026-dag-lns-programs/families.csv'))}
stat = collections.defaultdict(lambda: collections.Counter())
for k, p in P.items():
    if len(p.targets) < 28: continue
    T = sorted(set(p.targets) - set(p.starts)); V = set(needed_recipes(p, recipes_of(p, B[k]))) | set(p.starts)
    f = fam.get(k, '?'); s = stat[f]; s['puzzles'] += 1
    G = collections.Counter()
    for a, b in itertools.combinations(T, 2):
        g = math.gcd(a, b)
        if g >= 10 ** 4: G[g] += 1
    s['pairs_gcd>=1e4'] += sum(G.values())
    for g, c in G.items():
        s['factors'] += 1
        # used if the program holds g itself, or a multiple of g that divides some target (a shared multiplier)
        if g in V: s['factor_in_program'] += 1
        elif any(v % g == 0 and v >= g for v in V if v < max(T)): s['multiple_in_program'] += 1
        else: s['unused'] += 1
    s['len'] += len(B[k])
for f, s in sorted(stat.items()):
    print(f"{f:15s} puzzles {s['puzzles']:3d}  len {s['len']:6d}  target pairs with gcd>=1e4: {s['pairs_gcd>=1e4']:5d}  distinct factors {s['factors']:5d} "
          f"-> in program {s['factor_in_program']}, as multiple {s['multiple_in_program']}, unused {s['unused']}")
