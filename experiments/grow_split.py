"""Exp 69: does the growth method end shorter when the time goes to the late stages? Same total time, paired on one machine.   python3 experiments/grow_split.py run SEED | show
stock = grow/grow.py as it is; late = a0=0.05 pw=2 (5 instead of 20 % for the first stage, stage time proportional to the square of the number of targets, final cooling 35 % as before)."""
import json, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / 'grow'), str(R)]
import run as g
LOG = R / 'data/grow_split_adoring.jsonl'; K = ['scored_' + x for x in '0645 0571 0293 0345 0287 0670 0965 0531'.split()]; ARM = dict(stock=[], late=['a0=0.05', 'pw=2']); D = {}
def load(): D.clear(); D.update({x['tag']: x for x in map(json.loads, open(LOG))} if LOG.exists() else {})
load()
if sys.argv[1] == 'run':
    z = int(sys.argv[2]); S = int(sys.argv[3]) if len(sys.argv) > 3 else 1600; P = g.load_puzzles(g.r.PUZ)
    def f(j):
        k, a = j; tag = f'{a}{S}_{z}_{k}'
        if tag in D: return
        try: x = g.one(P, k, z, S + 5, ARM[a], '_' + a); x.update(tag=tag, secs=S, arm=a); g.r.save(P, x, LOG)
        except Exception as e: print('FAILED', j, repr(e)[-600:], flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(f, [(k, a) for k in K for a in ARM]))
load(); B = g.read_submission(R / 'data/best.csv'); d = []
for k in K:
    for z in sorted({x['seed'] for x in D.values()}):
        a, b = (D.get(f'{n}1600_{z}_{k}') for n in ARM)
        if a and b:
            d.append(b['set'] - a['set']); s = [[min(x['set'] for x in r['steps'] if x['targets'] == n) for n in dict.fromkeys(x['targets'] for x in r['steps'])] for r in (a, b)]
            print(k[-4:], z, 'bank', len(B[k]), 'stock', a['set'], a['proglen'], 'late', b['set'], b['proglen'], '|', d[-1], '| best per stage', *s, '| million adds', *(sum(x['add'] for x in r['steps']) // 10**6 for r in (a, b)))
if len(d) > 1: print('late - stock: %+.2f (se %.2f, %d pairs), shorter %d, equal %d' % (st.mean(d), st.stdev(d) / len(d) ** .5, len(d), sum(x < 0 for x in d), d.count(0)))
