"""Diagnosis on mixed TRAINING puzzles: does a short run with 30 helpers held rank sets of helpers? 30 random helpers of the bank program, x of them replaced by wrong helpers of like size from a plain end. argv: bank csv, ends jsonl, out, puzzles..."""
import json, math, random, sys, subprocess, tempfile, os; sys.path[:0] = ['.', 'experiments']
from concurrent.futures import ThreadPoolExecutor
from exam import puzzle, parse; from santa.core import *
bank, ends, out, *ks = sys.argv[1:]; B = read_submission(bank); R = os.getcwd() + '/'; E = {}
for r in map(json.loads, open(ends)): E.setdefault(r['k'], []).append(r['vals'])
def sets(k, x, i):     # 30 random right helpers, x of them replaced by the wrong helper of a plain end that is nearest in size
    p = puzzle(k); io = set(p.targets) | set(p.starts); b = set(values_of(p, B['scored_' + k])) - io; r = random.Random(f'{k}{i}'); H = r.sample(sorted(v for v in b if v > 32), 30)
    X = [v for v in E[k][i % len(E[k])] if v not in b and v > 32]
    for j in range(x): w = min(X, key=lambda v: abs(math.log(v / H[j]))); X.remove(w); H[j] = w
    return H
def go(j):
    T, k, x, i = j; h = sets(k, x, i)
    with tempfile.TemporaryDirectory() as d: o = parse(subprocess.run([sys.executable, R + 'methods/ref_gcg.py', R + f'runs/tmp/{k}.txt', str(i + 1), str(T), 'rest=0', 'exe=sp', 'hrel=0.01', 'hints=' + ','.join(map(str, h))], cwd=d, capture_output=True, text=True).stdout)
    if o: open(out, 'a').write(json.dumps(dict(k=k, x=x, i=i, T=T, n=replay(puzzle(k), o[-1]), bank=len(B['scored_' + k]))) + '\n')
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex: list(ex.map(go, [(T, k, x, i) for k in ks for T in (60, 15, 5) for x in (0, 5, 10, 20) for i in (0, 1)]))
    open(out + '.done', 'w').write('x')
