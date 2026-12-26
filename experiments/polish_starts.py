"""Exp 71: collects the best grown 15-digit ends of all branches, replays them, writes the job files data/long254{a,b}_jobs.json for experiments/long_run.py."""
import csv, io, json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import *
csv.field_size_limit(10**9); sh = lambda b, f: subprocess.run(['git', 'show', f'origin/claude/{b}:{f}'], capture_output=True, text=True, check=True).stdout
B, P, S = read_submission('data/best.csv'), load_puzzles('data/puzzles.csv'), {}; want = {'0915': 163, '0571': 172, '0397': 170, '0508': 175, '0172': 149, '0849': 174, '0998': 179}
def offer(k, p, src):
    i = k[-4:]
    if i in want and p and len(p) == want[i] and i not in S: replay(P['scored_' + i], p); S[i] = (p, src)
for f in ('grow_split', 'grow_long'):
    for r in map(json.loads, open(f'data/{f}_adoring.jsonl')): offer(r['k'], r['prog'], r['tag'])
for r in map(json.loads, sh('independent-puzzles', 'grow/lines_log.jsonl').splitlines()): offer(r['k'], r['prog'], f"lines {r['lines']}")
for r in csv.DictReader(io.StringIO(sh('nifty-feynman-8p5dgv', 'docs/ends/grow_ends_118_6400.csv'))): offer(r['id'], json.loads(r['program']), 'grow_ends_118_6400')
H = lambda k, p: set(values_of(P[k], p)) - set(P[k].starts) - set(P[k].targets)
for i, n in want.items():
    k = 'scored_' + i; p, s = S[i]; b = H(k, B[k]); print(i, len(p), 'bank', len(B[k]), 'shared %.0f %%' % (100 * len(b & H(k, p)) / len(b)), 'from', s, '| largest target', max(len(str(x)) for x in P[k].targets), 'digits')
job = lambda i, z: dict(id='scored_' + i, local=3600, seed=z, shi=5, prog=S[i][0])
json.dump([job(i, 254) for i in ('0915', '0571', '0397', '0508')], open('data/long254a_jobs.json', 'w')); json.dump([job(i, 254) for i in ('0172', '0849', '0998')] + [job('0915', 1254)], open('data/long254b_jobs.json', 'w'))
