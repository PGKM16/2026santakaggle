"""Cuts to 20 targets for bench_room.py --size 20 (exp M22): the four structured puzzles of M21, same greedy choice (most shared helpers in the bank program), made once from data/best.csv of 26 Dec 03:20 UTC (123,478). Writes data/room20_cuts.jsonl: target positions, bank program cut to them. Do not rerun with a newer bank.
usage: PYTHONPATH=. python3 experiments/room20_make.py"""
import json, re
from dataclasses import replace
from pathlib import Path
from santa.core import *
src = Path('experiments/room_cuts_make.py').read_text(); ns = {}
exec('from santa.core import *\n' + src[src.index('def nodes'):src.index("dig=lambda")] + src[src.index('def dce'):src.index('IDX={};out=[]')], ns)   # same functions as M21
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); out = []
idx10 = dict(re.findall(r"'(scored_\d+)': (\[[\d, ]+\])", re.search(r'IDX = (.*?)   # IDX', Path('experiments/bench_room.py').read_text()).group(1)))
def greedy(k, size):
    D, O = ns['nodes'](P[k], B[k]); s = sorted(P[k].targets); best = None
    for a in s:
        t = [a]
        while len(t) < size: t.append(min((x for x in s if x not in t), key=lambda x: (len(ns['closure'](D, t + [x])), x)))
        c = (len(ns['closure'](D, t)), sorted(t)); best = min(best, c) if best else c
    return [s.index(x) for x in best[1]]
for k in ['scored_0801', 'scored_0732', 'scored_0767', 'scored_0144']:
    ten = json.loads(idx10[k]); assert greedy(k, 10) == ten, k   # the method gives back the M21 cut
    I = greedy(k, 20); s = sorted(P[k].targets); p = replace(P[k], targets=tuple(s[i] for i in I)); g = ns['dce'](p, B[k]); assert is_valid(p, g)
    print(k, 'targets', len(s), 'bank', len(B[k]), 'bank cut', len(g), 'of the 10-target cut inside:', len(set(ten) & set(I)))
    out.append(json.dumps(dict(k=k, idx=I, len=len(g), p=g), separators=(',', ':')))
Path('data/room20_cuts.jsonl').write_text('\n'.join(out) + '\n')
