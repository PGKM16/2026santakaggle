"""Do helpers shared by independent grown programs belong to the best known program? Diagnosis on training puzzles. argv: bank csv, name part of the arms (comma), seconds; reads runs/progs"""
import glob, itertools, os, sys, statistics as st; from collections import defaultdict, Counter; sys.path[:0] = ['.', 'experiments']
from santa.core import *; from exam import puzzle
B = read_submission(sys.argv[1]); arms = sys.argv[2].split(','); D = defaultdict(list)
for f in glob.glob(f'runs/progs/*_{sys.argv[3]}.txt'):
    k, n, m, s, _ = os.path.basename(f).split('_')
    if m in arms: D[k].append([(a[0], *map(int, a[1:])) for a in (l.split() for l in open(f)) if a])
T = []
for k, P in sorted(D.items()):
    if len(P) < 2: continue
    p = puzzle(k); no = set(p.targets) | set(p.starts); H = lambda q: {v for v in values_of(p, q) if v not in no and v > 1024}; b = H(B['scored_' + k]); S = [H(q) for q in P]; c = Counter(v for s in S for v in s)
    one = [len(s & b) for s in S]; two = {v for v, n in c.items() if n >= 2}; T.append((k, st.mean(one) / st.mean(map(len, S)), len(two), len(two & b)))
    print(k, 'runs', len(P), 'lengths', sorted(len(q) for q in P), 'best known', len(B['scored_' + k]), '| helpers > 1024: best known', len(b), 'a run', round(st.mean(map(len, S))), 'right in a run %.1f' % st.mean(one), '| in 2+ runs', len(two), 'right of them', len(two & b), '| right in the union', len(set(c) & b), 'of', len(c))
