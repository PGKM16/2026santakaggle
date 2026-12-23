"""Exp 28: crossover by cooling. Parents = best saved run of each of two different starts (runs/gc_runs.jsonl). Equal time:
  cross = cool the union of both parents' values | self = reheat the better parent alone. Child length vs better parent.
usage: python experiments/crossover.py ENGINE_DIR NAME SECS SHIS(e.g. 0.3,1) SEEDS PARENT_NAME PARENT_SECS [PARENT_ARM]"""
import sys, json, re, subprocess, collections, itertools, statistics as st
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, write_submission, is_valid, recipes_of, needed_recipes
E, name, SECS, SHI, SEEDS, PN, PS = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4].split(','), int(sys.argv[5]), sys.argv[6], int(sys.argv[7]); PA = sys.argv[8] if len(sys.argv) > 8 else ''
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); best = {}
for l in open('runs/gc_runs.jsonl'):
    r = json.loads(l)
    if r['name'] == PN and r['secs'] == PS and r['p'] and (not PA or r['arm'] == PA):
        q = best.setdefault(r['k'], {}); q[r['s']] = min(q.get(r['s'], r['p']), r['p'], key=len)
best = {k: sorted(v.values(), key=len)[:2] for k, v in best.items() if len(v) >= 2}
V = lambda k, g: needed_recipes(P[k], recipes_of(P[k], g))
def ssa(k, progs):                                              # union of value DAGs, one register per value
    p = P[k]; reg = {}; out = []
    for i, v in enumerate(p.starts): reg.setdefault(v, i)
    nx = len(p.starts)
    for g in progs:
        need = V(k, g)
        for v, (op, a, b) in recipes_of(p, g).items():
            if v in need and v not in reg: reg[v] = nx; out.append([op, reg[a], reg[b], nx]); nx += 1
    return out
tmp = Path('runs/cx_tmp'); tmp.mkdir(parents=True, exist_ok=True); D = collections.defaultdict(list)
def job(j):
    k, kind, shi, sd = j; g = ssa(k, best[k] if kind == 'cross' else best[k][:1]); t = tmp / f'{name}_{k}_{kind}_{shi}_{sd}'
    Path(f'{t}.cfg').write_text(f'c deep=1 h=1 M=200 shi={shi} slo=0.01 shr=0.03\n'); Path(f'{t}.out').unlink(missing_ok=True)
    Path(f'{t}.jobs').write_text(f'J {k} {SECS} {900 + sd} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    o = subprocess.run(['bin/gcx', '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(SECS), '--cyc', str(SECS), '--repair', str(max(3, SECS // 20)),
                        '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True).stdout
    L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else ['']; prog = None
    if L[0].startswith('R '): prog = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    if prog is None or not is_valid(P[k], prog): prog = None
    m = re.search(r'ends (\d+)', o); D[k, kind, shi].append((len(prog) if prog else None, int(m[1]) if m else None, prog))
    if prog:
        with open('runs/gc_runs.jsonl', 'a') as f: f.write(json.dumps(dict(name=name, secs=SECS, k=k, s=0, seed=sd, arm=f'{kind}{shi}', len=len(prog), set=int(m[1]), start=len(g), placed=True, kept=None, p=prog), separators=(',', ':')) + '\n')
        if len(prog) < len(B[k]): print(f'** NEW BEST {k} {len(B[k])} -> {len(prog)} [{kind} {shi}]', flush=True); B[k] = prog; write_submission('data/best.csv', P, B)
with ThreadPoolExecutor(4) as ex: list(ex.map(job, [(k, kd, h, s) for s in range(SEEDS) for k in sorted(best) for h in SHI for kd in ('cross', 'self')]))
A = [(kd, h) for h in SHI for kd in ('cross', 'self')]; X = collections.defaultdict(list)
for k in sorted(best):
    a, b = best[k]; va, vb = set(V(k, a)) - set(P[k].targets), set(V(k, b)) - set(P[k].targets); row = []
    for x in A:
        L = [z[0] for z in D[(k, *x)]]; row.append(f'{x[0]}{x[1]} {L}'); X[x].append(100 * (st.mean(l if l else len(a) for l in L) - len(a)) / len(B[k]))
    print(f'{k} best {len(B[k])} parents {len(a)},{len(b)} overlap {len(va & vb) / min(len(va), len(vb)):.2f} |', ' | '.join(row))
for x in A: print(f'{x[0]:5s} shi {x[1]}: child - better parent {st.mean(X[x]):+.2f} % of best (se {st.stdev(X[x]) / len(X[x]) ** .5:.2f}), improved puzzles {sum(v < 0 for v in X[x])}/{len(X[x])}')
for h in SHI: d = [u - v for u, v in zip(X["cross", h], X["self", h])]; print(f'shi {h}: cross - self {st.mean(d):+.2f} pp (se {st.stdev(d) / len(d) ** .5:.2f})')
