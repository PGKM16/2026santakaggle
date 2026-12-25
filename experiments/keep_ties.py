"""Collect valid programs from the .out files of seed_pass.py that are at most D longer than the bank and differ from it (as value sets).
usage: PYTHONPATH=. python3 experiments/keep_ties.py OUT.jsonl [D=1] [SEED ...]   (no seeds = all); one json line per program: k, seed, len, bank, p"""
import json, sys
from pathlib import Path
from santa.core import load_puzzles, read_submission, is_valid, values_of
D = int(sys.argv[2]) if len(sys.argv) > 2 else 1; want = set(sys.argv[3:]); P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); seen = {}; n = 0
vs = lambda k, g: frozenset(values_of(P[k], g))
for f in sorted(Path('runs/seed_pass').glob('scored_*_*.out')):
    k, seed = f.stem.rsplit('_', 1)
    if want and seed not in want: continue
    S = f.read_text().split('\n'); n += 1
    for i, l in enumerate(S):
        if not l.startswith('R '): continue
        g = [[x[0], *map(int, x[1:])] for x in map(str.split, S[i + 1:i + 1 + int(l.split()[3])])]
        if len(g) <= len(B[k]) + D and is_valid(P[k], g) and vs(k, g) != vs(k, B[k]): seen.setdefault((k, vs(k, g)), dict(k=k, seed=int(seed), len=len(g), bank=len(B[k]), p=g))
Path(sys.argv[1]).write_text(''.join(json.dumps(r, separators=(',', ':')) + '\n' for r in seen.values()))
print(n, 'files,', len(seen), 'programs kept,', sum(r['len'] == r['bank'] for r in seen.values()), 'ties')
