"""Shorter programs of runs/polish/*.prog into data/best.csv (replayed)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import *
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
for d in ('runs/polish/*.prog', 'runs/grown/*.txt'):
    for f in sorted(Path('.').glob(d)):
        k = 'scored_' + f.name[:4]; g = json.loads(f.read_text()) if f.suffix == '.prog' else [[x[0], *map(int, x[1:])] for x in map(str.split, f.open()) if x]
        if is_valid(P[k], g) and len(g) < len(B[k]): print(f.name, len(B[k]), '->', len(g)); B[k] = g
assert all(is_valid(P[k], g) for k, g in B.items()); write_submission('data/best.csv', P, B); print('bank', sum(map(len, B.values())))
