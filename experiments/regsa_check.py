"""Exp Q30 early check: regsa (src/regsa.cpp) against plain gcg, same rough start, equal CPU (one thread each).
usage: python experiments/regsa_check.py ENGINE_DIR id,id,... [SECS=600] [LAMBDA=2.5] [T0=0.3] [T1=0.01]"""
import sys, csv, json, subprocess, statistics as st
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, is_valid
from tools.run_engine import encode
csv.field_size_limit(1 << 30)
E, ids = sys.argv[1], sys.argv[2].split(',')
a = sys.argv[3:]; SECS = int(a[0]) if a else 600; LAM, T0, T1 = (a[1:] + ['2.5', '0.3', '0.01'][len(a[1:]):])
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
R0 = {r['id']: json.loads(r['program']) for r in csv.DictReader(open(E + '/starts.csv')) if r['id'] in ids}


def parse(text, k):
    L = text.split('\n')
    for i, l in enumerate(L):
        if l.startswith('R '):
            m = int(l.split()[3]); g = [[x, int(y), int(z), int(w)] for x, y, z, w in map(str.split, L[i + 1:i + 1 + m])]
            return g if is_valid(P[k], g) else None


def regsa(k):
    r = subprocess.run(['bin/regsa', str(SECS), '1', '20', LAM, T0, T1], input=encode(P[k], R0[k]), capture_output=True, text=True)
    return k, parse(r.stdout, k), r.stderr.strip()


with open('runs/q30.puz', 'w') as f, open('runs/q30.jobs', 'w') as h:
    f.write('id,starting_values,targets,value_limit,registers\n')
    for k in ids:
        p = P[k]; g = R0[k]
        f.write(f'{k},"{json.dumps(list(p.starts))}","{json.dumps(list(p.targets))}",{p.limit},48\n')
        h.write(f'J {k} {SECS} 1 {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
subprocess.run(['bin/gcg', '--puzzles', 'runs/q30.puz', '--best', 'data/best.csv', '--jobs', 'runs/q30.jobs', '--threads', '4', '--secs', str(SECS),
                '--cyc', str(SECS), '--repair', str(max(2, SECS // 20)), '--rb', '0.5', '--cfg', E + '/engine/anneal.cfg', '--out', 'runs/q30_gcg.out'],
               capture_output=True, text=True)
gt = Path('runs/q30_gcg.out').read_text()
with ThreadPoolExecutor(4) as ex: rs = list(ex.map(regsa, ids))
D = []
print('puzzle | bank | start | gcg | regsa | regsa - gcg (pp of bank) | regsa stats')
for k, g, stat in rs:
    gg = parse(gt[gt.find(f'R {k} '):], k); ref = len(B[k])
    lg, lr = (len(gg) if gg else None), (len(g) if g else None)
    d = 100 * (lr - lg) / ref if lg and lr else None
    if d is not None: D.append(d)
    print(f'{k} | {ref} | {len(R0[k])} | {lg} | {lr} | {d:+.1f} | {stat}' if d is not None else f'{k} | {ref} | {len(R0[k])} | {lg} | {lr} | - | {stat}', flush=True)
if D: print(f'regsa - gcg: {st.mean(D):+.1f} pp (n {len(D)}); gate: within +5 pp -> {"PASS" if st.mean(D) <= 5 else "FAIL"}')
