"""Best known programs cut down to k random targets: value sets as stage files for reg_need.py. argv: outdir puzzles"""
import json, os, random, sys; sys.path[:0] = ['.', 'experiments']
from deep_test import *; B = read_submission('/tmp/bank2.csv'); out = sys.argv[1]; os.makedirs(out, exist_ok=True); r = random.Random(1)
for k in sys.argv[2:]:
    p = puzzle(k); prog = B['scored_' + k]; v = values_of(p, prog); reg = {}; dep = []; at = {}
    for i, (op, a, b, d) in enumerate(prog): dep.append([reg[y] for y in {a, b} if y in reg]); reg[d] = i; at.setdefault(v[i], i)
    for n in (16, 20, 24, 28):
        if n >= len(p.targets): continue
        T = r.sample(list(p.targets), n); S = set(); Q = [at[x] for x in T]
        while Q:
            i = Q.pop()
            if i not in S: S.add(i); Q += dep[i]
        json.dump(dict(targets=T, values=sorted({v[i] for i in S})), open(f'{out}/{k}_{n}_{len(S)}.json', 'w')); print(f'{k}:{out}/{k}_{n}_{len(S)}.json')
