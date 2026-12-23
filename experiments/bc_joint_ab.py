"""Exp 26: joint Bos-Coster move (src/bc_joint_inc.h, src/bc_joint.patch) in fleongg's slow-cooling engine, A/B test.
Build: cp -r ENGINE_DIR/engine eng_bc; cp src/bc_joint_inc.h eng_bc/; (cd eng_bc && patch -p1 < ../src/bc_joint.patch); g++ -O3 -march=native -std=c++20 -pthread eng_bc/gcg.cpp -o anneal_bc.
Arms (one cfg line each, same jobs and seeds): base = engine/anneal.cfg settings; bc = same + bc=0.05 (time share of the move).
usage: python3 experiments/bc_joint_ab.py ENGINE_DIR BIN id,id,... [SEEDS=3] [SECS=25]
Prints mean end-length difference bc - base over (puzzle, seed) pairs. Start = first start per puzzle in starts.csv."""
import csv, json, re, sys, subprocess, collections, statistics as st
csv.field_size_limit(1 << 30)
E, BIN, ids = sys.argv[1], sys.argv[2], sys.argv[3].split(','); SEEDS = int(sys.argv[4]) if len(sys.argv) > 4 else 3; SECS = sys.argv[5] if len(sys.argv) > 5 else '25'
S = {}
for r in csv.DictReader(open(E + '/starts.csv')):
    if r['id'] in ids and r['id'] not in S: S[r['id']] = json.loads(r['program'])
with open('runs/bc.jobs', 'w') as f:
    for k in ids:
        for s in range(1, SEEDS + 1): f.write(f'J {k} {SECS} {s} {len(S[k])}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in S[k]))
open('runs/bc.cfg', 'w').write('base deep=1 h=1 M=200 shi=1 slo=0.01 shr=0.03\nbc deep=1 h=1 M=200 shi=1 slo=0.01 shr=0.03 bc=0.05\n')
log = subprocess.run([BIN, '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', 'runs/bc.jobs', '--threads', '4', '--secs', SECS,
                      '--cyc', SECS, '--repair', '2', '--rb', '0.5', '--cfg', 'runs/bc.cfg', '--out', 'runs/bc.out'], capture_output=True, text=True).stdout
R = collections.defaultdict(dict)
for l in log.split('\n'):
    m = re.match(r'CFG (\w+) (\d+) (\S+) start (\d+) end (\d+)', l)
    if m: R[(m[3], m[2])][m[1]] = int(m[5])
d = [v['bc'] - v['base'] for v in R.values() if len(v) == 2]
print(f'pairs {len(d)} mean bc-base {st.mean(d):.2f} se {st.stdev(d) / len(d) ** .5:.2f} wins/ties/losses {sum(x < 0 for x in d)}/{d.count(0)}/{sum(x > 0 for x in d)}')
