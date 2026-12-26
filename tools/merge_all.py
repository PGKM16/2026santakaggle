"""Shortest replayed program per puzzle over data/best.csv here and on every origin branch (run git fetch first).  python3 tools/merge_all.py"""
import os, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, replay, write_submission
P, B, n = load_puzzles('data/puzzles.csv'), read_submission('data/best.csv'), 0
R = [r for r in subprocess.run(['git', 'for-each-ref', '--format=%(refname:short)', 'refs/remotes/origin'], capture_output=True, text=True, check=True).stdout.split() if '/' in r]
with tempfile.TemporaryDirectory() as d:
    for r in R:
        q = subprocess.run(['git', 'show', f'{r}:data/best.csv'], capture_output=True)
        if q.returncode: print('no data/best.csv:', r); continue
        f = os.path.join(d, 'b.csv'); open(f, 'wb').write(q.stdout); n += 1
        for k, v in read_submission(f).items():
            if len(v) < len(B[k]):
                try: replay(P[k], v)
                except (ValueError, TypeError, IndexError) as e: print('INVALID', r, k, e); continue
                print(r, k, len(B[k]), '->', len(v)); B[k] = v
print(n, 'branches read, total', write_submission('data/best.csv', P, B))
