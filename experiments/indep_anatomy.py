"""Shape of the independent programs: bank by length, bank against typical hot-run ends of the same puzzle, and against a rough public program (docs/INDEPENDENT_DESIGN.md).
  python3 experiments/indep_anatomy.py [DIR of end programs]"""
import collections, csv, json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, '.')
from santa.core import apply_op, load_puzzles, read_submission, replay
csv.field_size_limit(10 ** 9)
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); BD = {r['id']: r for r in csv.DictReader(open('runs/bounds.csv'))}
def shape(k, prog):
    p = P[k]; r = list(p.starts) + [None] * p.registers; ops = {}; T = set(p.targets); S = set(p.starts); use = collections.defaultdict(set)
    for o, i, j, d in prog:
        a, b = r[i], r[j]; v = apply_op(o, a, b); r[d] = v
        if v not in ops and v not in S: ops[v] = (o, a, b); use[a].add(v); use[b].add(v)
    H = [v for v in ops if v not in T]; fan = {v: len(use[v]) for v in H}; reach = {}   # reach = targets that need the helper
    order = list(ops)
    for v in reversed(order): reach[v] = ({v} if v in T else set()).union(*(reach.get(u, set()) for u in use[v]))
    nt = len(T - S); cone = [sum(1 for v in H if reach[v] == {t}) for t in T if t in ops]
    b = lambda v: v.bit_length()
    return dict(n=len(prog), per_target=len(prog) / nt, helpers=len(H) / nt, shared=sum(len(reach[v]) >= 2 for v in H) / nt, private=np.mean(cone), cone0=np.mean([c == 0 for c in cone]), cone4=np.mean([c >= 4 for c in cone]), fan1=np.mean([f == 1 for f in fan.values()]), fan3=np.mean([f >= 3 for f in fan.values()]), reach_med=np.median([len(reach[v]) for v in H]), all_t=np.mean([len(reach[v]) >= .5 * nt for v in H]), t_used=np.mean([len(use[t]) > 0 for t in T if t in ops]),
                b16=sum(b(v) <= 16 for v in H) / nt, b32=sum(16 < b(v) <= 32 for v in H) / nt, b48=sum(b(v) > 32 for v in H) / nt, mul=np.mean([ops[v][0] == '*' for v in ops]), bits_per_op=sum(map(b, T)) / len(prog))
K = ['n', 'per_target', 'helpers', 'shared', 'private', 'cone0', 'cone4', 'fan1', 'fan3', 'reach_med', 'all_t', 't_used', 'b16', 'b32', 'b48', 'mul', 'bits_per_op']
def line(nm, L): print(f'{nm:34s} {len(L):4d} ' + ' '.join(f'{np.mean([x[c] for x in L]):6.2f}' for c in K))
print(' ' * 34 + '   n ' + ' '.join(c[:6].rjust(6) for c in K))
fam = collections.defaultdict(list)
for k, d in BD.items():
    n = len(B[k])
    if d['family'] in ('independent', 'mixed') and n >= 60 and d['random_thr']:
        s = shape(k, B[k]); s['r'] = n / float(d['random_thr']); s['k'] = k; s['thr'] = float(d['random_thr'])
        dec = len(str(max(P[k].targets))) ; fam[d['family'], (60 <= n < 130 and '060-129') or (n < 180 and '130-179') or '180-260'].append(s)
for g in sorted(fam): line(' '.join(g), fam[g])
for g in sorted(fam):
    r = [s['r'] for s in fam[g]]; e = [s['n'] - s['thr'] for s in fam[g]]; print(' '.join(g).ljust(24), 'bank/threshold %.3f sd %.3f | bank - threshold %.1f per puzzle, %.0f in total | share using 48 registers' % (np.mean(r), np.std(r), np.mean(e), sum(e)))
if len(sys.argv) > 1:   # paired: hot run ends against the bank on the same puzzles
    E = {}
    for f in Path(sys.argv[1]).iterdir():
        if f.is_dir(): continue
        for x in (csv.DictReader(open(f)) if f.suffix == '.csv' else map(json.loads, filter(str.strip, open(f)))):
            k = x.get('k') or x.get('id')
            if k not in B or BD[k]['family'] != 'independent' or int(x.get('secs') or 0) < 1500 or len(B[k]) < 130: continue
            q = x.get('p') or x.get('prog') or x.get('program')
            if not isinstance(q, list) and x.get('out'):
                L = x['out'].split('\n')
                if L[0].startswith('R '): q = [[y[0], *map(int, y[1:])] for y in map(str.split, L[1:1 + int(L[0].split()[3])])]
            if isinstance(q, str): q = json.loads(q or '[]')
            if not isinstance(q, list) or not q: continue
            try: replay(P[k], q)
            except (ValueError, TypeError, IndexError): continue
            E.setdefault(k, []).append(q)
    A = []; Z = []
    for k, qs in E.items():
        for q in qs:
            if len(q) > len(B[k]) + 1: A.append(shape(k, B[k])); Z.append(shape(k, q))
    print(len(E), 'independent puzzles of 130+ with stored ends; pairs at least 2 above the bank:', len(A)); line('bank', A); line('run end', Z)
