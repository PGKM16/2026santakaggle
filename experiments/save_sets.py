"""Keep the end sets of exp M30 that are as short as the bank but different (starts for later runs): python3 experiments/save_sets.py
fresh/sets/shi5_ties.jsonl: one line per puzzle, the set with most new values, as recipes without registers and without numbers: g = [[op, i, j], ..], i and j count starts first, then earlier results.
These are value sets: none is known to fit 48 registers. load(p, g) gives the values (input for GC_INSET of bin/gcset)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import *
def load(p, g):
    v = list(p.starts)
    for o, i, j in g: v.append(apply_op(o, v[i], v[j]))
    return v[len(p.starts):]
def recipes(p, S):
    v = list(p.starts); left = set(S) - set(v); g = []
    while left:
        ix = {x: i for i, x in enumerate(v)}; n = {}
        for x in left:
            for a in v:
                r = next(((o, ix[c], ix[d]) for o, c, d in (('+', a, x - a), ('-', a + x, a), ('*', a, x // a if x % a == 0 else 0), ('/', a * x, a)) if c in ix and d in ix and apply_op(o, c, d) == x), None)
                if r: n[x] = r; break
        assert n, 'not derivable'
        for x, r in n.items(): g.append(list(r)); v.append(x); left.discard(x)
    return g
if __name__ == '__main__':
    P = load_puzzles('data/puzzles.csv'); B = read_submission('runs/bank460.csv'); O = []
    for f in sorted(Path('runs/shi5').glob('*_1200.json')):
        r = json.loads(f.read_text()); k = r['k']; p = P[k]; V = set(values_of(p, B[k])); s = [set(x) for x in r['sets'] if len(x) == len(B[k])]
        if not s: continue
        x = max(s, key=lambda y: len(y - V)); g = recipes(p, x); v = load(p, g); assert set(v) == x and len(g) == len(B[k]) and set(p.targets) <= set(v) | set(p.starts) and max(v) <= p.limit; O.append(dict(k=k, len=len(g), new=len(x - V), g=g))
    Path('fresh/sets/shi5_ties.jsonl').write_text(''.join(json.dumps(o, separators=(',', ':')) + '\n' for o in O)); print(len(O), 'sets, new values', sorted(o['new'] for o in O))
