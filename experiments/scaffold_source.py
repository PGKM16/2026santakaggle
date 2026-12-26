"""Diagnosis on mixed TRAINING puzzles: how many helpers of the bank's structured part occur in quick solutions of target subsets? argv: bank csv, seconds, seeds, out"""
import random, sys, subprocess, tempfile; sys.path[:0] = ['.', 'experiments']
from concurrent.futures import ThreadPoolExecutor
A = sys.argv; bank, secs, seeds, out = A[1:5]; sys.argv = ['x', bank, secs, '1', out]
from scaffold_oracle import helpers, B, R; from exam import puzzle, parse; from santa.core import *
def go(j):
    k, m, s = j; p = puzzle(k); T = [t for t in p.targets if m == 'all' or (len(str(t)) != 12) == (m == 'struct')]
    with tempfile.TemporaryDirectory() as d:
        open(d + '/p', 'w').write(f'{p.limit} 48\n{len(p.starts)} {" ".join(map(str, p.starts))}\n{len(T)} {" ".join(map(str, T))}\n')
        o = parse(subprocess.run([sys.executable, R + 'methods/ref_gcg.py', d + '/p', str(s), secs, 'rest=0', 'exe=sp'], cwd=d, capture_output=True, text=True).stdout)
    v = set(values_of(Puzzle('x', p.starts, tuple(T), p.limit, 48), o[-1])) - set(p.targets) - set(p.starts) - {0, 1}; return k, m, s, len(o[-1]), v
if __name__ == '__main__':
    J = [(k, m, s) for k in ('0934', '0516', '0734', '0154') for m in ('struct', 'rand', 'all') for s in range(1, int(seeds) + 1)]
    with ThreadPoolExecutor(4) as ex: X = list(ex.map(go, J))
    f = open(out, 'w')
    for k in ('0934', '0516', '0734', '0154'):
        H = set(helpers(k, True)) | set(helpers(k, False)); big = {h for h in H if h > 1000}
        for m in ('struct', 'rand', 'all'):
            V = [x for x in X if x[0] == k and x[1] == m]; U = set().union(*[x[4] for x in V])
            print(k, 'bank', len(B['scored_' + k]), m, 'lengths', sorted(x[3] for x in V), 'right of', len(H), ':', [len(x[4] & H) for x in V], 'above 1000:', [len(x[4] & big) for x in V], 'of', [len({y for y in x[4] if y > 1000}) for x in V], '| union right', len(U & H), 'of', len(U), 'above 1000', len(U & big), file=f)
    f.close(); print(open(out).read())
