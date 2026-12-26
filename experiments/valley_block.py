"""Exp M25: which helpers to forbid so that a run from scratch must leave its usual valley. Rule fixed before looking at the bank:
candidates = non-target values made in at least 10 of the 12 scratch runs of M23/M24 (seeds 1-8 at 300 s, 1-4 at 2,000 s); order = mean number of targets whose cone holds the value
(runs without it count 0); ties by smaller value. Set 1 = first 8, set 2 = next 8 (if needed). Value lists stay local (runs/block/), they are puzzle data.
usage: PYTHONPATH=. python3 experiments/valley_block.py [--bank]   (--bank: report the overlap with the bank program, only after the choice)"""
import collections, json, sys
from pathlib import Path
from santa.core import *
P = load_puzzles('data/puzzles.csv'); R = [json.loads(l) for f in ('roomfull_baseline', 'roomfull_2000s') for l in open(f'data/{f}.jsonl')]
def cones(p, g):   # helper -> number of targets whose cone holds it
    r = list(p.starts) + [None] * (48 - len(p.starts)); D = {}
    for o, i, j, d in g:
        v = apply_op(o, r[i], r[j])
        if v not in D and v not in p.starts: D[v] = r[i], r[j]
        r[d] = v
    C = collections.Counter()
    for t in p.targets:
        s = set(); q = [t]
        while q:
            v = q.pop()
            if v in D and v not in s: s.add(v); q += D[v]
        C.update(s - set(p.targets))
    return C, set(D) - set(p.targets)
def choose(k, need=10):
    A = [cones(P[k], r['prog']) for r in R if r['k'] == k]; assert len(A) == 12
    n = collections.Counter(v for _, h in A for v in h); m = {v: sum(c[v] for c, _ in A) / 12 for v in n}
    return sorted((v for v in n if n[v] >= need), key=lambda v: (-m[v], v)), n, m
if __name__ == '__main__':
    W = Path('runs/block'); W.mkdir(parents=True, exist_ok=True)
    for k in ('scored_0732', 'scored_0767'):
        c, n, m = choose(k); print(k, 'helpers in >= 10 of 12 runs:', len(c), '| all counts', sorted(collections.Counter(n.values()).items()))
        for i in (0, 1): (W / f'{k}_set{i + 1}.txt').write_text(f'{k}_full ' + ' '.join(map(str, c[8 * i:8 * i + 8])) + '\n')
        print('  set 1: digits', [len(str(v)) for v in c[:8]], 'targets served', [round(m[v], 1) for v in c[:8]], 'in runs', [n[v] for v in c[:8]], 'contains 1:', 1 in c[:8])
        if '--bank' in sys.argv:
            b = cones(P[k], read_submission('data/best.csv')[k])[1]; print('  of set 1 in the bank:', len(set(c[:8]) & b), '| of all candidates:', len(set(c) & b))
