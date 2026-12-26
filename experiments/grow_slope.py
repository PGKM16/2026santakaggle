"""Growth method (grow/ of claude/relay-runs, commit ecb9009) at 6400 s: does it keep gaining with time?   python3 experiments/grow_slope.py CHECKOUT OUT.jsonl [SEED=119] [SECS=6405] [IDS=0476,...] [win]
CHECKOUT = a copy of that branch with bin/gcstep built and the paths in grow/*.py pointing to it. Four puzzles at once, one thread each; writes one line per puzzle, commits nothing. win: a shorter valid program goes to data/best.csv of this checkout."""
import json, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
C, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(); Z = int(sys.argv[3]) if len(sys.argv) > 3 else 119; T = int(sys.argv[4]) if len(sys.argv) > 4 else 6405
K = (sys.argv[5] if len(sys.argv) > 5 else '0476,0254,0508,0397').split(','); BEST = Path(__file__).resolve().parents[1] / 'data/best.csv'; lock = threading.Lock()
sys.path.insert(0, str(C / 'grow'))
import run as g
from santa.core import write_submission
P = g.load_puzzles(C / 'data/puzzles.csv')
def win(k, p):
    with lock:
        B = g.read_submission(BEST); g.replay(P[k], p)
        if len(p) < len(B[k]): print('WIN', k, len(B[k]), '->', len(p), flush=True); B[k] = p; write_submission(BEST, P, B)
def f(k):
    try: x = g.one(P, k, Z, T)
    except Exception as e: print('FAILED', k, repr(e)[-600:], flush=True); return
    with open(OUT, 'a') as o: o.write(json.dumps(dict(x, secs=T)) + '\n')
    if 'win' in sys.argv and x['prog']: win(k, x['prog'])
    print(k, 'set', x['set'], 'program', x['proglen'], 'wall', x['wall'], 'adds', sum(s['add'] for s in x['steps']), 'stages', [(s['targets'], s['set'], s['out']) for s in x['steps']], flush=True)
with ThreadPoolExecutor(4) as e: list(e.map(f, ['scored_' + q for q in K]))
