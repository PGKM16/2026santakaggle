"""Exp Q29: feasibility of the dictionary engine (see PLAN.md, pass marks fixed before the run). Runs bin/dictfeas.
usage: python experiments/dict_feasibility.py id,id,... [TOURS=12] [NVAR=4] [SEED=1]"""
import sys, collections, subprocess, statistics as st
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission
from tools.run_engine import encode
ids = sys.argv[1].split(','); TOURS, NV, SEED = (list(map(int, sys.argv[2:])) + [12, 4, 1][len(sys.argv) - 2:])
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')


def job(k):
    r = subprocess.run(['bin/dictfeas', str(TOURS), str(NV), str(SEED)], input=encode(P[k], B[k]), capture_output=True, text=True, check=True)
    d = collections.defaultdict(list); secs = []
    for l in r.stdout.splitlines():
        if l.startswith('#'): continue
        _, arm, c, f, s = l.split(); d[arm].append(int(c)); secs.append(float(s))
    return k, d, secs


def pwin(a, b): return sum((x < y) + 0.5 * (x == y) for x in a for y in b) / (len(a) * len(b))


print('puzzle | bank | sec/compl | ctrl mean (sd) gap% | c1 - ctrl | P(ctrl<c1) | c3 - ctrl | rnd - ctrl')
S = collections.defaultdict(list)
with ThreadPoolExecutor(4) as ex:
    for k, d, secs in ex.map(job, ids):
        ref = len(B[k]); c = d['ctrl']; cm = st.mean(c)
        arms = lambda pre: [v for a, v in d.items() if a.startswith(pre)]
        c1, c3, rn = arms('c1_'), arms('c3_'), arms('rnd_')
        m1 = st.mean(st.mean(v) for v in c1) - cm; m3 = st.mean(st.mean(v) for v in c3) - cm; mr = st.mean(st.mean(v) for v in rn) - cm
        pw = st.mean(pwin(c, v) for v in c1); gap = 100 * (cm - ref) / ref
        S['sec'].append(st.mean(secs)); S['gap'].append(gap); S['m1'].append(m1); S['pw'].append(pw); S['m3'].append(m3); S['mr'].append(mr)
        S['pass3'].append(m1 > 0 and pw >= 0.65)
        print(f'{k} | {ref} | {st.mean(secs):.2f} | {cm:.1f} ({st.stdev(c):.1f}) {gap:+.1f} | {m1:+.1f} | {pw:.2f} | {m3:+.1f} | {mr:+.1f}', flush=True)
print(f"mean | | {st.mean(S['sec']):.2f} | gap {st.mean(S['gap']):+.1f} % | {st.mean(S['m1']):+.1f} | {st.mean(S['pw']):.2f} | {st.mean(S['m3']):+.1f} | {st.mean(S['mr']):+.1f}")
print(f"marks: speed {'PASS' if st.mean(S['sec']) <= 0.8 else 'FAIL'}, gap {'PASS' if st.mean(S['gap']) <= 5 else 'FAIL'}, "
      f"ranking {'PASS' if sum(S['pass3']) >= 5 and st.mean(S['m3']) > st.mean(S['m1']) and st.mean(S['mr']) > st.mean(S['m1']) else 'FAIL'} "
      f"({sum(S['pass3'])}/{len(ids)} puzzles)")
