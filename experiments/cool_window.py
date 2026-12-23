"""Paired comparison of time plans for the slow-cooling engine. All arms run in ONE bin/gcg process on the CPU clock (--cpu 1), so
load on the machine does not favour an arm. Judge by "set" (shortest value set, registers ignored): it is a finer measure than the
program length, which is capped at the start length and mostly ties.
usage: python3 experiments/cool_window.py NAME SECS SEED NPUZZLES START "arm=k=v k=v;arm2=..."   (START = 0..2, which rough start)
       python3 experiments/cool_window.py --read NAME       (partial or finished run, from runs/window/NAME.log)
The same command again resumes: puzzles with all arms in the log are skipped, so a restart only loses the runs in progress.
environment: MINLEN / MAXLEN = bank length of the puzzles, EXE = engine (bin/gck: bent schedule, tools/build_knee.py)
base settings: deep=1 h=1 M=200 shi=40 slo=0.01 shr=0.03, rb 0.5. Big independent and mixed puzzles only (data/raw/bounds.csv from docs/BOUNDS.md)."""
import csv, json, os, random, re, subprocess, sys, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); csv.field_size_limit(1 << 30)
from santa.core import read_submission
D = Path('runs/window'); D.mkdir(parents=True, exist_ok=True); B = read_submission('data/best.csv')

def read(name):
    R, A, cur = {}, [], None
    for l in open(D / f'{name}.log'):
        if m := re.match(r'CFG (\S+) \d+ (\S+) start \d+ end (\d+) .*?ends (\d+)', l):
            cur = (m[2], m[1]); R[cur] = [int(m[3]), int(m[4])]; A += [] if m[1] in A else [m[1]]
        if m := re.search(r'SHR n \d+ end \d+ shrink (\d+)', l): R[cur][1] = min(R[cur][1], int(m[1]))
        if (m := re.search(r'REP unfit \d+ min (\d+)', l)) and int(m[1]): R[cur][1] = min(R[cur][1], int(m[1]))
    c = D / f'{name}.cfg'; A = [l.split()[0] for l in open(c)] if c.exists() else sorted(A)
    ks = [k for k in {k for k, _ in R} if all((k, a) in R for a in A)]
    if len(ks) < 2: return print('fewer than 2 complete puzzles')
    for j, t in ((1, 'set '), (0, 'prog')):
        for a in A:
            d = [100 * (R[k, a][j] - R[k, A[0]][j]) / len(B[k]) for k in ks]
            print(f'{t} {a:8s} n {len(ks)} excess {st.mean(100 * (R[k, a][j] / len(B[k]) - 1) for k in ks):+.2f} %  vs {A[0]} {st.mean(d):+.2f} pp (se {st.stdev(d) / len(d) ** .5:.2f})  better/equal/worse {sum(x < 0 for x in d)}/{sum(x == 0 for x in d)}/{sum(x > 0 for x in d)}')

if sys.argv[1] == '--read': read(sys.argv[2]); sys.exit()
name, secs, seed, n, si, arms = sys.argv[1:7]; S = {}
for r in csv.DictReader(open('data/raw/starts/starts.csv')): S.setdefault(r['id'], []).append(json.loads(r['program']))
F = {r['id']: r for r in csv.DictReader(open('data/raw/bounds.csv'))}
ids = sorted(k for k in S if int(F[k]['n']) >= 28 and F[k]['family'] != 'structured' and len(S[k]) > int(si)); random.Random(5).shuffle(ids)
ids = [k for k in ids if int(os.environ.get('MINLEN', 0)) <= len(B[k]) <= int(os.environ.get('MAXLEN', 999))][:int(n)]; L = D / f'{name}.log'; na = len(arms.split(';'))
done = {k for k in ids if len(set(re.findall(rf'^CFG (\S+) {seed} {k} ', L.read_text(), re.M))) == na} if L.exists() else set()
print(len(done), 'puzzles already done', flush=True)
with open(D / f'{name}.jobs', 'w') as f:
    for k in [k for k in ids if k not in done]:
        g = S[k][int(si)]; f.write(f'J {k} {secs} {seed} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
with open(D / f'{name}.cfg', 'w') as f:
    for x in arms.split(';'): a, c = x.split('=', 1); f.write(f'{a} deep=1 h=1 M=200 shi=40 slo=0.01 shr=0.03 {c}\n')
with open(L, 'a') as log:
    subprocess.run([os.environ.get('EXE', 'bin/gcg'), '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', f'{D}/{name}.jobs', '--threads', '4', '--secs', secs, '--cyc', secs, '--repair', '3',
                    '--rb', '0.5', '--cpu', '1', '--cfg', f'{D}/{name}.cfg', '--out', f'{D}/{name}.out', '--trace', f'{D}/{name}.trace'], stdout=log, check=True)
read(name)
