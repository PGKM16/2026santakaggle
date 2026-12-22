"""Can the smallest change (runs/smallest.jsonl) be placed into 48 registers? Value set = old - out + in; any acyclic recipes; santa/place.py
(annealing over order and recipe choice) from the old program's order. usage: python experiments/place_check.py OLD.csv SMALLEST.jsonl ID,ID.."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes, is_valid, peak_registers
from santa.place import place, all_recipes
P = load_puzzles('data/puzzles.csv'); A = read_submission(sys.argv[1]); rs = {r['k']: r for r in map(json.loads, open(sys.argv[2]))}
for k in sys.argv[3].split(','):
    r = rs[k]; p = P[k]; S = set(p.starts); RA = needed_recipes(p, recipes_of(p, A[k])); vals = (set(RA) - set(r['out'])) | set(r['in'])
    opts = all_recipes(p, vals); rec = {}; known = set(S); left = set(vals); go = True
    while left and go:
        go = False
        for v in sorted(left):
            o = [x for x in ([RA[v]] if v in RA else []) + sorted(opts[v]) if all(q in known for q in x[1:])]
            if o: rec[v] = o[0]; known.add(v); left.discard(v); go = True
    if left: print(k, 'no acyclic recipes for', len(left), 'values'); continue
    t = time.time(); g = None
    for sd in range(4):
        g = place(p, A[k], rec, iters=60000, seed=sd, opts={v: set(x) for v, x in opts.items()})
        if g is not None and is_valid(p, g): break
        g = None
    print(k, 'values', len(rec), 'old', len(RA), '| placed:', g is not None, (len(g), peak_registers(g)) if g else '', f'{time.time() - t:.0f} s', flush=True)
