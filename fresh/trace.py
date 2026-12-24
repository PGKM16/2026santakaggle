#!/usr/bin/env python3
"""trace.py SECS "NAME:args" ... : set size (kept start helpers) along the run, one line per puzzle and arm."""
import sys, os, re, subprocess, shutil, tempfile, json, statistics as st
from concurrent.futures import ThreadPoolExecutor
W = os.environ.get('W', '/tmp/claude-0/s/086037040741/scratchpad/w'); H = os.path.dirname(os.path.abspath(__file__))
ids = open(f"{W}/{os.environ.get('LIST', 'dev4b.txt')}").read().split(); secs = sys.argv[1]; arms = [a.split(':', 1) for a in sys.argv[2:]]
T = tempfile.mkdtemp(dir=W); shutil.copy(H + '/triad', T + '/triad')
def run(j):
    n, a, i = j; e = subprocess.run([T + '/triad', '--puzzles', W + '/puzzles.csv', '--id', i, '--start', f'{W}/ds_{i}.json', '--secs', secs, '--seed', os.environ.get('SEED', '1'), '-v', *a.split()], capture_output=True, text=True).stderr
    r = re.findall(r'kept (\d+) it \d+ set (\d+) best (\d+)', e); return n, i, r
with ThreadPoolExecutor(4) as ex: R = list(ex.map(run, [(n, a, i) for n, a in arms for i in ids]))
shutil.rmtree(T)
for n, i, r in R: print(f"{n:8s} {i[-4:]} " + ' '.join(f'{s}({k})' for k, s, _ in r[1::3]) + f'  last {r[-1][1]} best {r[-1][2]}')
for n, _ in arms: print(n, 'mean last set', st.mean(int(r[-1][1]) for m, _, r in R if m == n))
