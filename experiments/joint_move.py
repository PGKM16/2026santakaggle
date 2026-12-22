"""Exp 26: does the joint repair move (src/joint_inc.h) help slow cooling? Paired: same start, seed and seconds; arms differ
only in the share of repair attempts that are joint. A share like 0.2x3 also gets 3 times the seconds (cost-free upper bound). Hard puzzles only (>= 4.2 instr/target in the best bank).
usage: python experiments/joint_move.py ENGINE_DIR [PUZZLES=12] [STARTS=2] [SECS=30] [SHARES=0,0.05,0.2] [SEED=1]"""
import sys, csv, json, random, re, subprocess, collections, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, is_valid
a = sys.argv[1:] + ['12', '2', '30', '0,0.05,0.2', '1'][len(sys.argv) - 2:]
E, NP, NS, SECS, SH, SEED = a[0], int(a[1]), int(a[2]), int(a[3]), a[4].split(','), int(a[5])
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); csv.field_size_limit(1 << 30); S = collections.defaultdict(list)
for r in csv.DictReader(open(E + '/starts.csv')):
    k, g = r['id'], json.loads(r['program'])
    if len(P[k].targets) >= 28 and len(B[k]) / len(P[k].targets) >= 4.2 and is_valid(P[k], g): S[k].append(g)
ids = sorted(k for k in S if len(S[k]) >= NS); random.Random(SEED).shuffle(ids); ids = ids[:NP]; T = 'runs/joint'
with open(T + '.puz', 'w') as f, open(T + '.jobs', 'w') as h:
    f.write('id,starting_values,targets,value_limit,registers\n')
    for k in ids:
        for s in range(NS):
            p, g = P[k], S[k][s]; f.write(f'{k}_a{s},"{json.dumps(p.starts)}","{json.dumps(p.targets)}",{p.limit},48\n')
            h.write(f'J {k}_a{s} {SECS} {SEED * 10 + s} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
open(T + '.cfg', 'w').write(''.join(f'j{x} deep=1 h=1 M=200 shi=1 slo=0.01 shr=0.03 joint={x.split('x')[0]} tmul={(x + 'x1').split('x')[1]}\n' for x in SH)); Path(T + '.out').unlink(missing_ok=True)
o = subprocess.run(['bin/gcj', '--puzzles', T + '.puz', '--best', 'data/best.csv', '--jobs', T + '.jobs', '--threads', '4', '--secs', str(SECS), '--cyc', str(SECS), '--repair', '3',
                    '--rb', '0.5', '--cfg', T + '.cfg', '--out', T + '.out'], capture_output=True, text=True).stdout; Path(T + '.log').write_text(o)
R = collections.defaultdict(dict); J = collections.defaultdict(lambda: [0] * 4); cur = None; miss = 0
for l in o.splitlines():
    m = re.match(r'CFG j(\S+) \d+ (\S+) start (\d+) end (\d+)', l)
    if m: cur = m[1]; R[m[2]][cur] = int(m[4]); miss += int(re.search(r'miss (\d+)', l)[1])
    m = re.match(r'  JOINT try (\d+) heavy (\d+) opt \d+ \|.*gain(.*)', l)
    if m: z = [tuple(map(int, x.split(':')[1].split('/'))) for x in m[3].split()]; J[cur] = [u + v for u, v in zip(J[cur], [int(m[1]), int(m[2]), sum(x[1] for x in z), sum(x[2] for x in z)])]
L = Path(T + '.out').read_text().split('\n'); ok = bad = 0
for i, l in enumerate(L):
    if l.startswith('R '):
        _, n, _, m = l.split(); g = [[q[0], *map(int, q[1:])] for q in map(str.split, L[i + 1:i + 1 + int(m)])]
        if is_valid(P[n[:11]], g): ok += 1
        else: bad += 1
print(f'{len(R)} paired starts on {len(ids)} puzzles, {SECS} s each; referee valid {ok}, invalid {bad}; engine misses {miss}')
for n in sorted(R): print(' ', n, 'best', len(B[n[:11]]), R[n])
for x in SH:
    d = [100 * (r[x] - r[SH[0]]) / len(B[n[:11]]) for n, r in R.items() if len(r) == len(SH)]; e = [100 * (r[x] / len(B[n[:11]]) - 1) for n, r in R.items()]
    print(f'share {x:5s} excess over best {st.mean(e):+.2f} %  vs share {SH[0]}: {st.mean(d):+.2f} pp (se {st.stdev(d) / len(d) ** .5:.2f})  better/equal/worse {sum(v < 0 for v in d)}/{sum(v == 0 for v in d)}/{sum(v > 0 for v in d)}  joint try/heavy/accepted/gain {J[x]}')
