"""How many private helpers (values used only for it) does each value have? f = size of the private cone. A value with f = 6 is rebuilt one instruction
shorter if any recipe with 5 new values exists. usage: python experiments/private_cones.py BANK.csv [BANK2.csv ..]"""
import collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes
def cones(p, prog, R=None):
    R = R or needed_recipes(p, recipes_of(p, prog)); keep = set(p.starts) | set(p.targets); us = collections.defaultdict(set); out = {}
    for v, r in R.items():
        for o in r[1:]: us[o].add(v)
    for X in R:
        c = {X}; go = True
        while go:
            go = False
            for y in list(c):
                for o in R[y][1:]:
                    if o not in keep and o not in c and us[o] <= c: c.add(o); go = True
        out[X] = c - {X}
    return R, out
if __name__ == '__main__':
    P = load_puzzles('data/puzzles.csv'); old = {}
    for f in sys.argv[1:]:
        B = read_submission(f); H = collections.Counter(); C = {}
        for k, p in P.items():
            if len(p.targets) >= 28:
                C[k] = collections.Counter(len(c) for c in cones(p, B[k])[1].values()); H += C[k]
        print(f, sum(map(len, B.values())), sorted(H.items()))
        if old:
            ch = [k for k in C if len(B[k]) < len(old['B'][k])]; print('  improved puzzles', len(ch), ' f histogram before', sorted(sum((old['C'][k] for k in ch), collections.Counter()).items())[4:], 'after', sorted(sum((C[k] for k in ch), collections.Counter()).items())[4:])
            print('  improved puzzles that had a value with f >= 6 before:', sum(max(old['C'][k]) >= 6 for k in ch), '; unimproved big puzzles with one:', sum(max(old['C'][k]) >= 6 for k in C if k not in ch), 'of', len(C) - len(ch))
        old = dict(B=B, C=C)
