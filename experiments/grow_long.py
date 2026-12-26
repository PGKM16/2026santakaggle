"""Slope of the growth method (exp 68): grow/grow.py for SECS on four long-number puzzles, one thread each.   python3 experiments/grow_long.py run [SECS=6400] | show
Code of grow/, slope/ and relay/ from claude/relay-runs (method by claude/new-methods), unchanged. Engine bin/gcstep: build_relay.py ENGINE_DIR ban, then build_step.py, both there."""
import json, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / 'grow'), str(R)]
import run as g
LOG = R / 'data/grow_long_adoring.jsonl'; K = ['scored_' + x for x in '0476 0254 0508 0397'.split()]; REF = dict(zip(K, (213, 221, 180, 175)))   # REF: 1600 s, seed 118, relay-runs
def stages(r):
    o = {}
    for x in r['steps']: o.setdefault(x['targets'], []).append(x['set'])
    return ' '.join(f'{k}:{min(v)}' for k, v in o.items())
if sys.argv[1] == 'run':
    S = int(sys.argv[2]) if len(sys.argv) > 2 else 6400; P = g.load_puzzles(g.r.PUZ)
    def f(k):
        try: x = g.one(P, k, 118, S + 5); x.update(tag=f'grow{S}_118_{k}', secs=S); g.r.save(P, x, LOG)
        except Exception as e: print('FAILED', k, repr(e)[-600:], flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(f, K))
D = {(r['k'], r['secs']): r for r in map(json.loads, open(LOG))}; d = []
for (k, S), r in sorted(D.items()): print(k, S, 's: set', r['set'], 'program', r['proglen'], '| relay-runs 1600 s', REF[k], '| stages', stages(r), '| wall', r['wall'], 'million adds', sum(x['add'] for x in r['steps']) // 10**6)
for k in K:
    if (k, 1600) in D and (k, 6400) in D: a = D[k, 1600]['set']; d.append(100 * (a - D[k, 6400]['set']) / a)
if len(d) > 1: print('this machine, shorter from 1600 to 6400 s: %.2f %% (se %.2f, %d puzzles)' % (st.mean(d), st.stdev(d) / len(d) ** .5, len(d)))
