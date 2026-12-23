"""Merge shorter valid programs from side files (json lines with k and p) into data/best.csv; checks every program with the referee.
python -m tools.merge_side FILE.jsonl [FILE2.jsonl ...]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, write_submission, is_valid
P = load_puzzles('data/puzzles.csv'); M = read_submission('data/best.csv'); n0 = sum(map(len, M.values())); ch = 0
for f in sys.argv[1:]:
    for l in open(f):
        r = json.loads(l); k, g = r['k'], r.get('p')
        if g and len(g) < len(M[k]) and is_valid(P[k], g): print(k, len(M[k]), '->', len(g), f); M[k] = g; ch += 1
if ch: write_submission('data/best.csv', P, M)
print('merged', ch, 'bank', n0, '->', sum(map(len, M.values())), 'valid', sum(is_valid(P[k], M[k]) for k in P))
