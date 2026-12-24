"""Exp 45a: at a fixed temperature s, do a rough start and the bank start reach the same quenched length, and how fast?
usage: PYTHONPATH=. python3 experiments/equil.py ENGINE_DIR SECS ids s1,s2,...   -> runs/equil/*.x (engine trace: fraction, s, cost, quenched cost, ...)"""
import csv, json, subprocess, sys, statistics as st
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from santa.core import load_puzzles, read_submission, is_valid
csv.field_size_limit(1 << 30); E, T, ids, SS = sys.argv[1], int(sys.argv[2]), sys.argv[3].split(','), sys.argv[4].split(',')
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); R = {}
for r in csv.DictReader(open(E + '/starts.csv')):
    if r['id'] in ids and r['id'] not in R:
        g = json.loads(r['program'])
        if is_valid(P[r['id']], g): R[r['id']] = g
d = Path('runs/equil'); d.mkdir(parents=True, exist_ok=True)
def go(j):
    k, s, w = j; g = (R if w == 'rough' else B)[k]; t = f'{d}/{k}_{s}_{w}_{T}'; f = Path(t + '.x')
    if not f.exists() or sum(1 for _ in f.open()) < 45:
        f.unlink(missing_ok=True); Path(t + '.jobs').write_text(f'J {k} {T} 7 {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g)); Path(t + '.cfg').write_text(f'x deep=1 h=1 M=200 shr=0 shi={s} slo={s}\n')
        subprocess.run(['bin/gcg', '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', t + '.jobs', '--threads', '1', '--secs', str(T), '--cyc', str(T), '--repair', '1', '--rb', '0.5', '--cfg', t + '.cfg', '--trace', t], capture_output=True)
    q = [int(l.split()[5]) for l in f.open()]; n = len(q); c = lambda a, b: st.mean(q[int(a * n):max(int(a * n) + 1, int(b * n))])
    return j, len(g), [round(c(a, b), 1) for a, b in ((0, .06), (.06, .12), (.12, .25), (.25, .5), (.5, .75), (.75, 1))]
J = [(k, s, w) for k in ids for s in SS for w in ('rough', 'bank')]
with ThreadPoolExecutor(4) as ex:
    for (k, s, w), n, q in ex.map(go, J): print(f'{k} s={s:5s} {w:5s} start {n} | quenched length over time {q}', flush=True)
