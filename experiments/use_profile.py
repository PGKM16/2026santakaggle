"""How are helpers reused? Value sets (json) or programs: number of values by users, live range. argv: puzzle:file ..."""
import json, sys, random; from collections import Counter; sys.path[:0] = ['.', 'experiments']
from santa.core import *; from exam import puzzle; from deep_apply import order
for it in sys.argv[1:]:
    k, f = it.split(':'); p = puzzle(k); x = open(f).read(); V = json.loads(x) if x[0] == '[' else values_of(p, [(a[0], *map(int, a[1:])) for a in (l.split() for l in x.split('\n')) if a]); o = order(p, set(V) | set(p.targets)); t = set(p.targets); reg = dict(enumerate(p.starts)); u = Counter(); nt = Counter()
    for op, a, b, d in o:
        A, Q = reg[a], reg[b]; r = {'+': A + Q, '-': A - Q, '*': A * Q, '/': A // Q if Q else 0}[op]; reg[d] = r
        for y in {A, Q}: u[y] += 1
    vals = [reg[q[3]] for q in o]; c = Counter(min(u[v], 9) for v in vals); S = sorted(vals); n = len(S)
    # relations inside the set: how many ways has each value (freedom of the schedule)?
    H = set(vals) | set(p.starts); ways = Counter(); L = sorted(H)
    for i, a in enumerate(L):
        for b in L[i:]:
            for z in {a + b, a * b}: 
                if z in H: ways[z] += 1; ways[b] += 1; ways[a] += a != b
    big = [v for v in vals if len(str(v)) >= 12]
    print(k, f.split('/')[-1], 'n', n, '| values with 0..8,9+ users:', *[c[i] for i in range(10)], '| used by 2+:', sum(c[i] for i in range(2, 10)), '| targets reused as helpers', sum(u[v] > 0 for v in t), '| values with 12+ digits', len(big), 'of them used 2+', sum(u[v] > 1 for v in big), '| relations per value %.2f' % (sum(ways.values()) / 3 / n))
