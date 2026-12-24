"""Exp 45: structured puzzles, bank >= 90, not yet run 2300 s or more on local cores, ordered by bank / length expected for random targets.
All 6 structured wins of exp 41-41e came from the 9 of 55 puzzles with ratio >= 1.05. usage: python experiments/pick_ratio.py > runs/ratio.txt"""
import csv, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import read_submission
F = {r['id']: r for r in csv.DictReader(open('runs/bounds.csv'))}; csv.field_size_limit(1 << 30); B = read_submission('data/best.csv')
done = {r['id'] for r in csv.DictReader(open('data/hot_runs_adoring.csv')) if r['where'] == 'local' and int(r['secs']) >= 2300 and r['status'] == 'done'}
q = lambda k: len(B[k]) / float(F[k]['random_thr'])
K = sorted((k for k in F if F[k]['family'] == 'structured' and len(B[k]) >= 90 and q(k) >= 1.05 and k not in done), key=lambda k: -q(k))
print(','.join(k[7:] for k in K)); print(len(K), 'puzzles, ratio', round(q(K[0]), 3), '-', round(q(K[-1]), 3), file=sys.stderr)
