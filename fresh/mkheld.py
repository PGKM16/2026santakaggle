#!/usr/bin/env python3
"""mkheld.py W STARTS OUT BOUNDS_BANK: 12 mixed puzzles that are in neither the bench nor any development list (rng seed 2026)."""
import csv, json, os, random, sys
csv.field_size_limit(1 << 30); W, F, OUT = sys.argv[1:4]
rd = lambda f: csv.DictReader(open(f))
used = {r['id'] for r in rd(W + '/bench.csv')} | {l.strip() for f in os.listdir(W) if f.endswith('.txt') and not f.startswith('held') for l in open(f'{W}/{f}')}
fam = {r['id']: r['family'] for r in rd(W + '/bounds.csv')}
P = {r['id']: (json.loads(r['starting_values']), json.loads(r['targets']), int(r['value_limit'])) for r in rd(W + '/puzzles.csv')}
bank = {r['id']: len(json.loads(r['program'])) for r in rd(W + '/best_new.csv')}
def ok(i, g):
    s, t, L = P[i]; r = dict(enumerate(s)); seen = set(s)
    for o, a, b, d in g:
        if a not in r or b not in r: return False
        x, y = r[a], r[b]; v = {'+': x + y, '-': x - y, '*': x * y, '/': x // y if y and x % y == 0 else 0}[o]
        if not 0 < v <= L or not 0 <= d < 48: return False
        r[d] = v; seen.add(v)
    return set(t) <= seen
st = {}
for r in rd(F):
    i = r['id']
    if i in used or i in st or fam.get(i) != 'mixed' or len(P[i][1]) < 28: continue
    g = json.loads(r['program'])
    if ok(i, g): st[i] = g
c = sorted(i for i in st if 1.06 <= len(st[i]) / bank[i] <= 1.22); random.Random(2026).shuffle(c); pick = c[:12]
print(len(used), 'used;', len(c), 'candidates;', [(i[-4:], bank[i], len(st[i])) for i in pick])
with open(OUT, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['id', 'source', 'program']); [w.writerow([i, 'fleongg', json.dumps(st[i])]) for i in pick]
