"""Scatter of stock growth between seeds against the scatter between puzzles (PLAN.md, "Second seed of growth").   python3 grow/seeds.py"""
import json, random, statistics as st
from pathlib import Path
R = Path(__file__).resolve().parents[1]
BANK = {'0843': 132, '0158': 136, '0140': 146, '0415': 138, '0860': 127, '0194': 140, '0530': 142, '0407': 143, '0353': 133, '0861': 141, '0038': 131, '0587': 133}   # before seed 233
OLD = {'0843': -2, '0194': 1, '0587': 1, '0140': 2, '0407': 2, '0530': 3, '0038': 3, '0158': 5, '0353': 5, '0861': 5, '0860': 6, '0415': 7}   # seed 233 (dreamy-heisenberg), program minus bank
D = {x['k']: x for x in map(json.loads, open(R / 'grow/lines_log.jsonl')) if x['seed'] == 243 and x['lines'] == 1}; K = [k for k in OLD if k in D]
for k in K: x = D[k]; print(k, 'bank', BANK[k], '| seed 233', f'{OLD[k]:+d}', '| seed 243 program', x['proglen'], f"{x['proglen'] - BANK[k]:+d}", 'set', x['set'], 'after the last stage', x['before'], 'adds M', round(sum(s['add'] for s in x['steps']) / 1e6), 'wall', x['wall'])
a, b = [OLD[k] for k in K], [D[k]['proglen'] - BANK[k] for k in K]
def comp(a, b):
    m = st.mean(b) - st.mean(a); w = sum((y - x - m)**2 for x, y in zip(a, b)) / (len(a) - 1) / 2; v = st.variance([(x + y) / 2 for x, y in zip(a, b)]) - w / 2; return w, v
w, v = comp(a, b); print(f'means {st.mean(a):+.2f} {st.mean(b):+.2f} | sd between seeds within a puzzle {w**.5:.2f} | sd between puzzles {max(v, 0)**.5:.2f} (variance {v:.2f}) | correlation {st.correlation(a, b):+.2f} | share of the scatter that belongs to the puzzle {v / (v + w):.2f}')
r = random.Random(1); X = []
for _ in range(5000):
    i = [r.randrange(len(K)) for _ in K]
    if len(set(i)) > 2: w, v = comp([a[j] for j in i], [b[j] for j in i]); X.append(v / (v + w) if v + w else 0)
X.sort(); print('   90 % range of that share (bootstrap over puzzles)', round(X[len(X) // 20], 2), round(X[-len(X) // 20], 2))
for n, q in (('6 closest of seed 233', K[:6]), ('6 others', K[6:])): print(n, 'seed 243 minus bank, mean', round(st.mean(D[k]['proglen'] - BANK[k] for k in q), 2))
