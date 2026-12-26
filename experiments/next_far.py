"""Next list of runs from a different start program: python3 experiments/next_far.py N SEED OUT   (after experiments/tie_starts.py DIR 1)
Mixed puzzles; start 0-1 above the bank; a start counts as used if it shares 60 % or more of its helpers with a start that already ran on the puzzle (job files with "prog" on all branches)
or with a former bank program, or if the puzzle is in DONE (runs whose start programs are only in logs). One start per puzzle, least shared with the bank first."""
import glob, json, subprocess, sys, collections
from pathlib import Path
sys.path[:0] = ['.', 'experiments']
from tie_starts import helpers
from santa.core import load_puzzles, read_submission, replay
DONE = {'0573': 'seed 190', '0726': 'seed 190', '0516': 'seed 190', '0609': 'seed 209', '0588': 'seed 209', '0353': 'seed 209', **{x: 'dreamy-heisenberg, growth pilot' for x in '0843 0158 0140 0415 0860 0194 0530 0407 0861 0038 0587 0257'.split()}}
P = load_puzzles('data/puzzles.csv'); U = collections.defaultdict(list); sh = lambda *a: subprocess.run(a, capture_output=True, text=True).stdout
def take(t):
    try: J = json.loads(t)
    except ValueError: return
    for j in J if isinstance(J, list) else []:
        q = isinstance(j, dict) and j.get('prog')
        if isinstance(q, list) and j.get('id') in P:
            try: replay(P[j['id']], q); U[j['id']].append(helpers(P[j['id']], q))
            except (ValueError, TypeError, IndexError): pass
for f in glob.glob('data/*jobs*.json') + glob.glob('kaggle_runs/*/jobs.json'):
    if Path(f).resolve() != Path(sys.argv[3]).resolve(): take(open(f).read())   # the list being rewritten does not count as used
for b in sh('git', 'branch', '-r').split():
    if 'claude/' in b:
        for f in sh('git', 'ls-tree', '-r', '--name-only', b).split('\n'):
            if f.endswith('.json') and any(w in f for w in ('job', 'start', 'far', 'tie')): take(sh('git', 'show', f'{b}:{f}'))
B0 = read_submission('data/best.csv')   # former bank programs had many runs already: they count as used too
seenq = set()
for h in sh('git', 'log', '--all', '--format=%h', '--', 'data/best.csv').split():
    try: Path('runs/_nf.csv').write_text(sh('git', 'show', f'{h}:data/best.csv')); Q = read_submission('runs/_nf.csv')
    except Exception: continue
    for k, q in Q.items():
        t = (k, json.dumps(q))
        if q and t not in seenq and len(B0[k]) >= 100 and len(q) <= len(B0[k]) + 2 and q != B0[k]:
            seenq.add(t)
            try: replay(P[k], q); U[k].append(helpers(P[k], q))
            except (ValueError, TypeError, IndexError): pass
print('starts used so far:', sum(map(len, U.values())), 'on', len(U), 'puzzles'); O, seen = [], set()
for x in json.load(open('runs/tie_starts.json')):
    k = x['id']; s = k[-4:]
    if x['family'] != 'mixed' or x['bank'] < 100 or x['share'] >= .7 or k in seen: continue
    if s in DONE: continue
    h = helpers(P[k], x['prog']); m = max([len(h & u) / len(h | u) * 2 / (1 + len(h & u) / len(h | u)) for u in U[k]], default=0)
    if m >= .6: continue
    seen.add(k); O.append(x); print(s, 'start', x['len'], 'bank', x['bank'], 'share', x['share'], 'ratio', x['ratio'], 'limit', '%.0e' % P[k].limit, 'nearest used start %.2f' % m)
n, seed, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
json.dump([dict(id=x['id'], cfg='shi=5 slo=0.08 plan=7 seg=24 n=8 k=2', secs=7600, seed=seed, tag='q8o', share=x['share'], prog=x['prog']) for x in O if P[x['id']].limit < 8e17][:n], open(out, 'w'))
