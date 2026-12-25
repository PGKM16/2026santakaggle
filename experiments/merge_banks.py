"""Take every shorter valid program from data/best.csv of all session branches into data/best.csv.   usage: git fetch origin; PYTHONPATH=. python3 experiments/merge_banks.py"""
import subprocess
from pathlib import Path
from santa.core import load_puzzles, read_submission, write_submission, is_valid
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); t0 = sum(map(len, B.values())); T = Path('runs/merge.csv')
for r in subprocess.run(['git', 'for-each-ref', 'refs/remotes/origin', '--format=%(refname:short)'], capture_output=True, text=True).stdout.split():
    s = subprocess.run(['git', 'show', r + ':data/best.csv'], capture_output=True, text=True)
    if s.returncode or len(s.stdout) < 1000: continue
    T.write_text(s.stdout)
    for k, g in read_submission(T).items():
        if len(g) < len(B[k]) and is_valid(P[k], g): B[k] = g
assert len(B) == 1000 and all(is_valid(P[k], g) for k, g in B.items()); write_submission('data/best.csv', P, B); print('bank', t0, '->', sum(map(len, B.values())), 'all valid')
