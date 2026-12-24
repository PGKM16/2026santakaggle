"""P29: fixed starts of the bench -> data/bench_starts.csv (id, source, program).
fleongg puzzles: the first referee-valid program of ENGINE_DIR/starts.csv (fleongg, Apache 2.0).
horner puzzles: rough start without the bank, as bounds/hidden_share.py rough() on branch beautiful-tesla (base-16 Horner chains
for 2 targets at a time (4 overflow the engine's 512-value / 65,536-triple limits), each chunk polished by 8 s of bin/gcg, shi=12, seed 1), then the whole start once more for 60 s (seed 1;
`polish` step, run separately: python experiments/bench_starts.py polish). usage: python experiments/bench_starts.py ENGINE_DIR"""
import csv, json, re, os, sys, dataclasses, tempfile, subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, is_valid, apply_op
from santa.schedule import reschedule
csv.field_size_limit(1 << 30)
P = load_puzzles('data/puzzles.csv'); VERBOSE = True

def tail(p, prog, T):
    regs = list(p.starts) + [None] * (48 - len(p.starts))
    for op, i, j, d in prog: regs[d] = apply_op(op, regs[i], regs[j])
    r = next(i for i, v in enumerate(regs) if v); out = [['/', r, r, 0]] + [['+', k - 2, 0, k - 1] for k in range(2, 17)]
    for t in T:
        h = [int(c, 16) for c in '%x' % t]; cur = h[0] - 1
        for x in h[1:]:
            out.append(['*', cur, 15, 16]); cur = 16
            if x: out.append(['+', 16, x - 1, 16])
    return prog + out

def polish(q, g, secs, seed=1, shi=12):
    g = reschedule(q, g) or g                          # the engine rejects repeated values (each Horner chunk rebuilds 1..16)
    d = tempfile.mkdtemp(dir='runs'); t = f'{d}/x'
    with open(f'{d}/p.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['id', 'starting_values', 'targets', 'value_limit', 'registers'])
        w.writerow([q.id, json.dumps(list(q.starts)), json.dumps(sorted(q.targets)), q.limit, 48])
    Path(f'{d}/c.cfg').write_text(f'x deep=1 h=1 M=200 shi={shi} slo=0.01 shr=0.03\n')
    Path(f'{t}.jobs').write_text(f'J {q.id} {secs} {seed} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    subprocess.run(['bin/gcg', '--puzzles', f'{d}/p.csv', '--best', 'data/best.csv', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(secs), '--cyc', str(secs),
                    '--repair', str(max(1, secs // 20)), '--rb', '0.5', '--cfg', f'{d}/c.cfg', '--out', f'{t}.out'], capture_output=True, text=True)
    if not os.path.exists(f'{t}.out'): return None
    L = open(f'{t}.out').read().split('\n')
    if not L[0].startswith('R '): return None
    prog = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    return prog if is_valid(q, prog) else None

def rough(p, secs=8, chunk=2):
    prog = []; T = sorted(p.targets)
    for i in range(0, len(T), chunk):
        q = dataclasses.replace(p, targets=tuple(T[:i + chunk])); prog = tail(q, prog, [t for t in T[i:i + chunk] if t not in q.starts])
        assert is_valid(q, prog)
        o = polish(q, prog, secs)
        if o and len(o) <= len(prog): prog = o
        elif VERBOSE: print('   chunk', i, 'not polished, length', len(prog), flush=True)
    return prog

if __name__ == '__main__' and sys.argv[1] == 'polish':
    from concurrent.futures import ThreadPoolExecutor
    rows = list(csv.DictReader(open('data/bench_starts.csv')))
    def one(r):
        if r['source'] != 'horner': return r
        g = json.loads(r['program']); o = polish(P[r['id']], g, 60)
        print(r['id'], len(g), '->', len(o) if o else None, flush=True)
        if o and len(o) < len(g): r['program'] = json.dumps(o, separators=(',', ':'))
        return r
    with ThreadPoolExecutor(4) as ex: rows = list(ex.map(one, rows))
    with open('data/bench_starts.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, ['id', 'source', 'program']); w.writeheader(); w.writerows(rows)
    sys.exit()
if __name__ == '__main__':
    E = sys.argv[1]; bench = list(csv.DictReader(open('data/bench.csv'))); F = {}
    for r in csv.DictReader(open(E + '/starts.csv')):
        g = json.loads(r['program'])
        if r['id'] not in F and r['id'] in P and is_valid(P[r['id']], g): F[r['id']] = g
    out = []
    for b in bench:
        k = b['id']
        if b['start'] == 'fleongg': g = F[k]
        else: g = rough(P[k]); print(k, 'horner start', len(g), flush=True)
        assert is_valid(P[k], g); out.append([k, b['start'], json.dumps(g, separators=(',', ':'))])
    with open('data/bench_starts.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['id', 'source', 'program']); w.writerows(out)
    print('wrote', len(out), 'starts')
