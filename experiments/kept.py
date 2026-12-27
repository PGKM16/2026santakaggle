"""Share of the start's helpers (values above 1024, no targets) that the end keeps. argv: from-folder, log, arms (comma), seconds; programs from runs/progs"""
import glob, sys, statistics as st; sys.path[:0] = ['.', 'experiments']
from collections import defaultdict; from santa.core import *; from exam import puzzle
rd = lambda f: [(a[0], *map(int, a[1:])) for a in (l.split() for l in open(f)) if a]; src, log, arms, secs = sys.argv[1:5]; D = defaultdict(list)
for l in open(log):
    n, k, s, _, e = l.split()[:5]
    if n not in arms.split(',') or e == 'None': continue
    p = puzzle(k); no = set(p.targets) | set(p.starts); H = lambda q: {v for v in values_of(p, q) if v not in no and v > 1024}; a = rd(f'{src}/{k}.txt'); b = rd(f'runs/progs/{k}_{e}_{n}_{s}_{secs}.txt'); D[n].append((k, len(a), len(b), len(H(a) & H(b)) / len(H(a))))
for n, v in D.items(): print(n, 'runs', len(v), 'start %.1f end %.1f' % (st.mean(x[1] for x in v), st.mean(x[2] for x in v)), '| gain %.2f' % st.mean(x[1] - x[2] for x in v), '| kept mean %.0f %%' % (100 * st.mean(x[3] for x in v)), ' '.join(f'{x[0]}:{x[1]}>{x[2]}({100 * x[3]:.0f}%)' for x in v))
