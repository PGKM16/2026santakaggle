"""Jobs for experiments/chain_runs.py: polish the grown programs (q8 from each program at most SLACK above the bank, nearest first).   python3 experiments/polish_jobs.py GROWN.jsonl JOBS.json SEED [SECS=2000] [SLACK=6] [SHI=5]"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, replay
a = sys.argv; T, M, H = [int(a[i]) if len(a) > i else d for i, d in ((4, 2000), (5, 6), (6, 5))]; P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); J = []
for x in map(json.loads, open(a[1])):
    if not x['prog']: print(x['k'], 'no program'); continue
    replay(P[x['k']], x['prog']); d = len(x['prog']) - len(B[x['k']]); print(x['k'], 'grown', len(x['prog']), 'bank', len(B[x['k']]), f'{d:+d}')
    if d <= M: J.append((d, dict(id=x['k'], seed=int(a[3]), secs=T, shi=H, prog=x['prog'])))
J.sort(key=lambda t: t[0]); json.dump([j for _, j in J], open(a[2], 'w')); print(len(J), 'jobs')
