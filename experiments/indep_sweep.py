"""G19: long hot cooling (experiments/pop_cool.py, arm q8: shi 20 -> slo 0.08) of the big independent puzzles with targets below 1e12 that no other session has run (45 of 81), largest headroom / length first.
Each call does the next N puzzles not yet in experiments/indep_log.jsonl (the committed log, without programs; new bests go into data/best.csv).
Needs bin/gcpop: tools/build_drift.py of claude/adoring-maxwell-q6u3r8, `python tools/build_drift.py ENGINE_DIR gcpop`.
usage: python3 experiments/indep_sweep.py N SECS SEED | --read"""
import csv, json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission
# already run elsewhere: Kaggle notebook k1-ind and its 8 local puzzles (claude/beautiful-tesla-g27rjs), exp 39/40/43 (claude/adoring-maxwell-q6u3r8)
SKIP = set('scored_' + i for i in ('0010 0083 0224 0234 0261 0313 0317 0346 0389 0410 0417 0538 0576 0579 0634 0660 0678 0689 0724 0836 0847 0850 0875 0977 '
    '0481 0585 0042 0108 0685 0703 0239 0520 0098 0483 0322 0700').split())
L = Path('experiments/indep_log.jsonl'); D = [json.loads(l) for l in L.open()] if L.exists() else []
def read():
    w = [r for r in D if r['len'] and r['len'] < r['bank']]; h = sum(r['secs'] for r in D) / 3600
    if D: print(f"{len(D)} runs, {h:.1f} core hours, {len(w)} new bests, {sum(r['bank'] - r['len'] for r in w)} instructions; value set over bank: mean {sum(100 * (r['set'] / r['bank'] - 1) for r in D) / len(D):+.2f} %, closest {sorted(r['set'] - r['bank'] for r in D)[:8]}")
if sys.argv[1] == '--read': read(); sys.exit()
n, secs, seed = map(int, sys.argv[1:4]); P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
F = [r for r in csv.DictReader(open('data/bounds.csv')) if r['family'] == 'independent' and int(r['n']) >= 28 and max(P[r['id']].targets) < 10 ** 12]
F.sort(key=lambda r: -(float(r['headroom']) - int(r['best']) + len(B[r['id']])) / len(B[r['id']])); done = {(r['k'], r['seed']) for r in D}
ids = [r['id'] for r in F if (r['id'], seed) not in done and r['id'] not in SKIP][:n]; print('puzzles', ids, flush=True)
if ids: subprocess.run([sys.executable, 'experiments/pop_cool.py', str(secs), 'q8=n=8 seg=24 k=2 shi=20 slo=0.08', str(seed), '--ids', ','.join(i[7:] for i in ids)], check=True)
R = {r['k']: r for r in map(json.loads, open('runs/pop.jsonl')) if r['secs'] == secs and r['seed'] == seed}
with L.open('a') as f:
    for k in ids:
        if k in R and R[k]['set']: r = dict(k=k, seed=seed, secs=secs, bank=len(B[k]), len=R[k]['len'], set=R[k]['set'], ends=R[k]['ends']); D.append(r); f.write(json.dumps(r) + '\n')
read()
