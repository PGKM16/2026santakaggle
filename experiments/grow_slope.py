"""Growth method (grow/ of claude/relay-runs, commit ecb9009) at 6400 s: does it keep gaining with time?   python3 experiments/grow_slope.py CHECKOUT OUT.jsonl [SEED=119] [SECS=6405]
CHECKOUT = a copy of that branch with bin/gcstep built and the paths in grow/*.py pointing to it. Four puzzles at once, one thread each; writes one line per puzzle, commits nothing."""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
C, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(); Z = int(sys.argv[3]) if len(sys.argv) > 3 else 119; T = int(sys.argv[4]) if len(sys.argv) > 4 else 6405
sys.path.insert(0, str(C / 'grow'))
import run as g
P = g.load_puzzles(C / 'data/puzzles.csv')
def f(k):
    try: x = g.one(P, k, Z, T)
    except Exception as e: print('FAILED', k, repr(e)[-600:], flush=True); return
    with open(OUT, 'a') as o: o.write(json.dumps(dict(x, secs=T)) + '\n')
    print(k, 'set', x['set'], 'program', x['proglen'], 'wall', x['wall'], 'adds', sum(s['add'] for s in x['steps']), 'stages', [(s['targets'], s['set'], s['out']) for s in x['steps']], flush=True)
with ThreadPoolExecutor(4) as e: list(e.map(f, ['scored_' + q for q in ('0476', '0254', '0508', '0397')]))
