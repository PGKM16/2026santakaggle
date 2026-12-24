#!/usr/bin/env python3
"""mix.py SECS "NAME:args" ... : how fast does the search decorrelate at a fixed temperature?
Every arm runs at constant spare count from the development start; prints the share of start helpers still present
at the end and the mean set size over the second half of the run (both lower = better), averaged over puzzles."""
import sys, os, re, subprocess, shutil, tempfile, statistics as st
from concurrent.futures import ThreadPoolExecutor
W = os.environ.get('W', '/tmp/claude-0/s/086037040741/scratchpad/w'); H = os.path.dirname(os.path.abspath(__file__))
ids = open(f"{W}/{os.environ.get('LIST', 'dev4.txt')}").read().split(); secs = sys.argv[1]; seeds = os.environ.get('SEEDS', '1,2').split(','); st0 = os.environ.get('START', 'ds')
arms = [a.split(':', 1) for a in sys.argv[2:]]; T = tempfile.mkdtemp(dir=W); shutil.copy(H + '/triad', T + '/triad')
def run(j):
    n, a, i, s = j; e = subprocess.run([T + '/triad', '--puzzles', W + '/puzzles.csv', '--id', i, '--start', f'{W}/{st0}_{i}.json', '--secs', secs, '--seed', s, '-v', *a.split()], capture_output=True, text=True).stderr
    r = [(int(x[0]), int(x[1])) for x in re.findall(r'kept (\d+) it \d+ set (\d+)', e)]; k0 = r[0][0]; h = r[len(r) // 2:]
    return n, i, st.mean(k for k, _ in r[-3:]), st.mean(z for _, z in h)
J = [(n, a, i, s) for i in ids for s in seeds for n, a in arms]
with ThreadPoolExecutor(4) as ex: R = list(ex.map(run, J))
shutil.rmtree(T)
for n, a in arms: print(f"{n:10s} kept {st.mean(r[2] for r in R if r[0] == n):6.1f}  set {st.mean(r[3] for r in R if r[0] == n):6.1f} | {a}")
