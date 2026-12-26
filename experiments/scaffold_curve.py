"""Diagnosis on mixed TRAINING puzzles: N random helpers of the bank's structured part, plus W wrong ones (helpers of a plain end), as hints. argv: bank csv, seconds, ends jsonl, out"""
import json, random, sys, os, subprocess, tempfile; sys.path[:0] = ['.', 'experiments']
from concurrent.futures import ThreadPoolExecutor
A = sys.argv; bank, secs, ends, out = A[1:5]; sys.argv = ['x', bank, secs, '1', out]
from scaffold_oracle import helpers, B, R; from exam import puzzle, parse; from santa.core import *
E = {}; [E.setdefault(r['k'], r['vals']) for r in map(json.loads, open(ends))]
def go(j):
    k, n, w, s = j; r = random.Random(f'{k}{n}{w}{s}'); H = helpers(k, True); b = set(values_of(puzzle(k), B['scored_' + k])); X = [v for v in E.get(k, []) if v not in b]; h = r.sample(H, min(n, len(H))) + r.sample(X, min(w, len(X)))
    with tempfile.TemporaryDirectory() as d: o = parse(subprocess.run([sys.executable, R + 'methods/ref_gcg.py', R + f'runs/tmp/{k}.txt', str(s), secs, 'rest=0', 'exe=sp', 'hints=' + ','.join(map(str, h))], cwd=d, capture_output=True, text=True).stdout)
    v = set(values_of(puzzle(k), o[-1])); open(out, 'a').write(f'n{n:02d}w{w:02d} {k} {s} P {replay(puzzle(k), o[-1])} | bank {len(B["scored_" + k])} right kept {len(v & set(h) & b)} of {n}, wrong kept {len(v & set(h) - b)} of {w}, right in all {len(v & b)}\n')
J = [(k, n, w, s) for s in (1, 2) for k in ('0934', '0516', '0734', '0154') for n, w in ((5, 0), (10, 0), (20, 0), (30, 0), (45, 0), (30, 30), (45, 45))]
with ThreadPoolExecutor(4) as ex: list(ex.map(go, J))
open(out + '.done', 'w').write('x')
