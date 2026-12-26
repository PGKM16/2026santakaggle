"""Diagnosis on mixed TRAINING puzzles: does a short run with 30 hubs held rank hub sets? Hubs = most used helpers of the bank program; x of them replaced by the most used helpers of a plain end
that are not in the bank program. argv: bank csv, ends jsonl, out, puzzles..."""
import json, random, sys, subprocess, tempfile, os; sys.path[:0] = ['.', 'experiments']
from collections import Counter; from concurrent.futures import ThreadPoolExecutor
from exam import puzzle, parse; from santa.core import *
bank, ends, out, *ks = sys.argv[1:]; B = read_submission(bank); R = os.getcwd() + '/'; E = {}
for r in map(json.loads, open(ends)): E.setdefault(r['k'], []).append(r['vals'])
def uses(V):     # number of relations inside the set, large helpers only
    V = sorted(V); S = set(V); c = Counter()
    for i, a in enumerate(V):
        for b in V[i:]:
            for z in {a + b, a * b}:
                if z in S and a > 1: c[a] += 1; c[b] += 1; c[z] += 1
    return c
def sets(k, x, i):
    p = puzzle(k); io = set(p.targets) | set(p.starts); b = set(values_of(p, B['scored_' + k])) | io; c = uses(b); H = [v for v, _ in c.most_common() if v not in io and v > 32][:30]
    w = set(E[k][i % len(E[k])]) | io; cw = uses(w); X = [v for v, _ in cw.most_common() if v not in b and v > 32][:30]; r = random.Random(f'{k}{x}{i}'); return r.sample(H, 30 - x) + r.sample(X, x)
def go(j):
    T, k, x, i = j; h = sets(k, x, i)
    with tempfile.TemporaryDirectory() as d: o = parse(subprocess.run([sys.executable, R + 'methods/ref_gcg.py', R + f'runs/tmp/{k}.txt', str(i + 1), str(T), 'rest=0', 'exe=sp', 'hrel=0.01', 'hints=' + ','.join(map(str, h))], cwd=d, capture_output=True, text=True).stdout)
    if o: open(out, 'a').write(json.dumps(dict(k=k, x=x, i=i, T=T, n=replay(puzzle(k), o[-1]), bank=len(B['scored_' + k]))) + '\n')
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex: list(ex.map(go, [(T, k, x, i) for k in ks for T in (60, 15, 5) for x in (0, 5, 10, 20) for i in (0, 1)]))
    open(out + '.done', 'w').write('x')
