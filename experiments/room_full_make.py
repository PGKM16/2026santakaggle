"""Cuts for bench_room.py --size 20r (20 targets by a fixed random draw) and --size full (all targets), exp M23: the four structured puzzles of M21/M22. Writes data/room20r_cuts.jsonl and data/roomfull_cuts.jsonl (target positions, bank program of 26 Dec, 123,478, cut to them). Do not rerun with a newer bank.
usage: PYTHONPATH=. python3 experiments/room_full_make.py"""
import json, random
from dataclasses import replace
from pathlib import Path
from santa.core import *
src = Path('experiments/room_cuts_make.py').read_text(); ns = {}
exec('from santa.core import *\n' + src[src.index('def dce'):src.index('IDX={};out=[]')], ns)
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
near = {r['k']: set(r['idx']) for r in map(json.loads, open('data/room20_cuts.jsonl'))}
for size in ('20r', 'full'):
    out = []
    for k in near:
        s = sorted(P[k].targets); I = sorted(random.Random('room20r' + k).sample(range(len(s)), 20)) if size == '20r' else list(range(len(s)))
        p = replace(P[k], targets=tuple(s[i] for i in I)); g = ns['dce'](p, B[k]) if size == '20r' else [list(x) for x in B[k]]; assert is_valid(p, g)
        print(size, k, 'targets', len(I), 'bank', len(B[k]), 'cut', len(g), 'shared with the M22 cut', len(near[k] & set(I)))
        out.append(json.dumps(dict(k=k, idx=I, len=len(g), p=g), separators=(',', ':')))
    Path(f'data/room{size}_cuts.jsonl').write_text('\n'.join(out) + '\n')
