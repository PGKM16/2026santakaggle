"""Diagnosis on mixed TRAINING puzzles: helpers of the bank program that its structured (rand: its 12-digit) targets need are given as hints. How short does a quick run get?
argv: bank csv, seconds, seeds, out"""
import json, os, subprocess, sys, tempfile; sys.path[:0] = ['.', 'experiments']
from concurrent.futures import ThreadPoolExecutor
from exam import puzzle, parse; from santa.core import *
B = read_submission(sys.argv[1]); secs = float(sys.argv[2]); R = os.getcwd() + '/'
def helpers(k, struct):
    p = puzzle(k); P = B['scored_' + k]; q = list(p.starts) + [0] * 48; src = [None] * 48; v = []; dep = []
    for i, (op, a, b, d) in enumerate(P): x, y = q[a], q[b]; z = x + y if op == '+' else x - y if op == '-' else x * y if op == '*' else x // y; dep.append((src[a], src[b])); q[d] = z; src[d] = i; v.append(z)
    W = [v.index(t) for t in p.targets if (len(str(t)) != 12) == struct and t in v]; S = set()
    while W:
        i = W.pop()
        if i is not None and i not in S: S.add(i); W += dep[i]
    return sorted({v[i] for i in S} - set(p.targets) - set(p.starts) - {0, 1})
def go(j):
    k, m, s, hr = j; H = helpers(k, m == 'struct')
    with tempfile.TemporaryDirectory() as d: o = parse(subprocess.run([sys.executable, R + 'methods/ref_gcg.py', R + f'runs/tmp/{k}.txt', str(s), str(secs), 'rest=0', 'exe=sp', f'hrel={hr}'] + (['hints=' + ','.join(map(str, H))] if m != 'none' else []), cwd=d, capture_output=True, text=True).stdout)
    open(sys.argv[4], 'a').write(f'{m}{hr} {k} {s} P {replay(puzzle(k), o[-1]) if o else None} | bank {len(B["scored_" + k])} hints {len(H)}\n')
if __name__ == '__main__':
    J = [(k, m, s, h) for s in range(1, int(sys.argv[3]) + 1) for k in '0382 0644 0516 0194 0336 0332 0934 0734 0363 0154'.split() for m, h in (('struct', 1), ('struct', 0.01), ('rand', 1))]
    with ThreadPoolExecutor(4) as ex: list(ex.map(go, J))
