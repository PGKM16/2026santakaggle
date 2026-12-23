"""Exp 26: is the 48-register cap binding? Same engine (fleongg slow-cooling gcg.cpp, Apache 2.0, not committed), same
starts / seeds / time, registers 48 vs 64. Puzzles: N big ones whose best program peaks at 48 live registers, N that peak <= 36.
Build (ENGINE_DIR = unzipped dataset fleongg/santa-2026-slow-cooling-engine-and-programs):
  g++ -O3 -march=native -std=c++20 -pthread ENGINE_DIR/engine/gcg.cpp -o ENGINE_DIR/../gcg48
  cp -r ENGINE_DIR/engine e64 && patch -d e64 -p1 < src/nreg.patch && g++ -O3 -march=native -std=c++20 -pthread -DNREG=64 e64/gcg.cpp -o ENGINE_DIR/../gcg64
usage: python3 experiments/register_cap.py ENGINE_DIR rough|best SECS SEEDS N"""
import sys, csv, json, random, subprocess, statistics as st, dataclasses
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, replay, peak_registers
csv.field_size_limit(1 << 30)
E = Path(sys.argv[1]).resolve().parent; G = Path(sys.argv[1]).resolve(); W = Path('runs'); W.mkdir(exist_ok=True)
MODE, SECS, SEEDS, N = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
R0 = {}
for r in csv.DictReader(open(G / 'starts.csv')):
    g = json.loads(r['program'])
    try: replay(P[r['id']], g); R0.setdefault(r['id'], g)
    except Exception: pass
big = [k for k in sorted(P) if len(P[k].targets) >= 28 and (MODE == 'best' or k in R0)]
rng = random.Random(7)
wall = [k for k in big if peak_registers(B[k]) >= 48]; low = [k for k in big if peak_registers(B[k]) <= 36]
ids = rng.sample(wall, N) + rng.sample(low, N)
cfg = 'anneal.cfg' if MODE == 'rough' else 'reheat.cfg'
def run(nreg):
    tag = f'{MODE}{nreg}'
    jobs = {f'{k}_s{s}': (k, s) for k in ids for s in range(1, SEEDS + 1)}
    with open(W / f'{tag}.puz', 'w') as f, open(W / f'{tag}.jobs', 'w') as h:
        f.write('id,starting_values,targets,value_limit,registers\n')
        for n, (k, s) in jobs.items():
            p = P[k]; g = R0[k] if MODE == 'rough' else B[k]
            f.write(f'{n},"{json.dumps(list(p.starts))}","{json.dumps(list(p.targets))}",{p.limit},{nreg}\n')
            h.write(f'J {n} {SECS} {s} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    out = W / f'{tag}.out'; out.unlink(missing_ok=True)
    q = subprocess.run([str(E / f'gcg{nreg}'), '--puzzles', str(W / f'{tag}.puz'), '--best', str(G / 'submission.csv'), '--jobs', str(W / f'{tag}.jobs'),
                        '--threads', '4', '--secs', str(SECS), '--cyc', str(SECS), '--rb', '0.5', '--cfg', str(G / 'engine' / cfg), '--out', str(out)],
                       capture_output=True, text=True)
    (W / f'{tag}.err').write_text(q.stderr)
    L = out.read_text().split('\n'); res = {}
    for i, l in enumerate(L):
        if l.startswith('R '):
            _, n, _, m = l.split()[:4]; g = [[a, int(b), int(c), int(d)] for a, b, c, d in map(str.split, L[i + 1:i + 1 + int(m)])]
            p = dataclasses.replace(P[jobs[n][0]], registers=nreg)
            try: replay(p, g); res[n] = (len(g), peak_registers(g))
            except ValueError as e: print('INVALID', n, nreg, e)
    return res
r48, r64 = run(48), run(64)
print(f'mode={MODE} secs={SECS} seeds={SEEDS}')
print('puzzle      stratum best | start | 48-reg runs | 64-reg runs (peak regs)')
d = {'wall': [], 'low': []}
for k in ids:
    s = 'wall' if k in wall else 'low'
    a = [r48.get(f'{k}_s{i}', (None, 0)) for i in range(1, SEEDS + 1)]; b = [r64.get(f'{k}_s{i}', (None, 0)) for i in range(1, SEEDS + 1)]
    st0 = len(R0[k]) if MODE == 'rough' else len(B[k])
    print(f'{k} {s:5} {len(B[k]):4} | {st0:4} | {[x for x,_ in a]} | {[x for x,_ in b]} ({[y for _,y in b]})')
    for (x, _), (y, _) in zip(a, b):
        if x and y: d[s].append(y - x)
for s, v in d.items():
    if v: print(f'{s}: mean(64 - 48) = {st.mean(v):+.2f} se {st.stdev(v)/len(v)**.5 if len(v)>1 else 0:.2f}  n={len(v)}  wins64={sum(x<0 for x in v)} wins48={sum(x>0 for x in v)}')
