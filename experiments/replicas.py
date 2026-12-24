"""Exp 28: replica scaling. Does the best of k independent slow-cooling runs keep falling with k, and do many short
runs beat a few long ones at equal compute?
Arm A: N runs of SECS each per puzzle (different seeds, same rough start). Best-of-k is the exact expected minimum over
random k-subsets of the N runs (k = 1, 2, 4, ..., N).
Arm B: N/4 runs of 4*SECS each (same compute as arm A in total). Compared with best-of-N of arm A.
Needs bin/gcg (see experiments/waypoints.py).
usage: python experiments/replicas.py ENGINE_DIR id,id,... [SECS=40] [N=16]"""
import sys, csv, json, subprocess, statistics as st
from math import comb
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, is_valid
csv.field_size_limit(1 << 30)

E, ids = sys.argv[1], sys.argv[2].split(',')
SECS, N = (list(map(int, sys.argv[3:])) + [40, 16][len(sys.argv) - 3:])
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
R0 = {}
for r in csv.DictReader(open(E + '/starts.csv')):
    g = json.loads(r['program'])
    if r['id'] in ids and is_valid(P[r['id']], g): R0.setdefault(r['id'], g)


def anneal(jobs, tag, secs):                     # name -> (puzzle id, seed)
    with open(f'runs/{tag}.puz', 'w') as f, open(f'runs/{tag}.jobs', 'w') as h:
        f.write('id,starting_values,targets,value_limit,registers\n')
        for n, (k, s) in jobs.items():
            p = P[k]; g = R0[k]
            f.write(f'{n},"{json.dumps(list(p.starts))}","{json.dumps(list(p.targets))}",{p.limit},48\n')
            h.write(f'J {n} {secs} {s} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    out = Path(f'runs/{tag}.out'); out.unlink(missing_ok=True)
    subprocess.run(['bin/gcg', '--puzzles', f'runs/{tag}.puz', '--best', 'data/best.csv', '--jobs', f'runs/{tag}.jobs', '--threads', '4',
                    '--secs', str(secs), '--cyc', str(secs), '--repair', str(max(2, secs // 20)), '--rb', '0.5', '--cfg', E + '/engine/anneal.cfg',
                    '--out', str(out)], capture_output=True, text=True)
    L = out.read_text().split('\n'); res = {}
    for i, l in enumerate(L):
        if l.startswith('R '):
            _, n, _, m = l.split(); g = [[a, int(b), int(c), int(d)] for a, b, c, d in map(str.split, L[i + 1:i + 1 + int(m)])]
            if is_valid(P[jobs[n][0]], g): res[n] = g
    return res


def best_of(xs, k):
    """expected minimum of a random k-subset of xs (exact)."""
    xs = sorted(xs); n = len(xs)
    return sum(x * comb(n - 1 - i, k - 1) for i, x in enumerate(xs)) / comb(n, k)


if __name__ == '__main__':
    ids = [k for k in ids if k in R0]
    A = anneal({f'{k}_a{s}': (k, s) for k in ids for s in range(1, N + 1)}, 'rep_a', SECS)
    Bm = anneal({f'{k}_b{s}': (k, 100 + s) for k in ids for s in range(1, N // 4 + 1)}, 'rep_b', 4 * SECS)
    ks = [k for k in (1, 2, 4, 8, 16, 32, 64) if k <= N]
    print(f'excess over bank in %, arm A = {N} x {SECS} s, arm B = {N // 4} x {4 * SECS} s')
    print('puzzle | bank | A lengths | ' + ' | '.join(f'best-of-{k}' for k in ks) + f' | B lengths | B best-of-{N // 4}')
    cols = {k: [] for k in ks}; dB = []; dAB = []; hits = 0
    for k in ids:
        a = [len(A[f'{k}_a{s}']) for s in range(1, N + 1) if f'{k}_a{s}' in A]
        b = [len(Bm[f'{k}_b{s}']) for s in range(1, N // 4 + 1) if f'{k}_b{s}' in Bm]
        if len(a) < N or len(b) < N // 4: print(k, 'incomplete', len(a), len(b)); continue
        ref = len(B[k]); ex = lambda v: 100 * (v - ref) / ref
        row = [ex(best_of(a, j)) for j in ks]
        for j, v in zip(ks, row): cols[j].append(v)
        dB.append(ex(min(b))); dAB.append(ex(min(a)) - ex(min(b)))
        hits += min(a + b) < ref
        print(f'{k} | {ref} | {sorted(a)} | ' + ' | '.join(f'{v:+.2f}' for v in row) + f' | {sorted(b)} | {ex(min(b)):+.2f}', flush=True)
    se = lambda v: st.stdev(v) / len(v) ** .5 if len(v) > 1 else float('nan')
    print('mean | | | ' + ' | '.join(f'{st.mean(v):+.2f}' for v in cols.values()) + f' | | {st.mean(dB):+.2f}')
    print(f'A best-of-{N} - B best-of-{N // 4} (equal compute): {st.mean(dAB):+.2f} pp (se {se(dAB):.2f}, n {len(dAB)}); puzzles below bank: {hits}')
    found = [(k, min([g for n, g in list(A.items()) + list(Bm.items()) if n.rsplit('_', 1)[0] == k], key=len))
             for k in ids if any(n.rsplit('_', 1)[0] == k for n in list(A) + list(Bm))]
    with open('runs/replicas_found.csv', 'a', newline='') as f:
        w = csv.writer(f)
        for k, g in found:
            if len(g) < len(B[k]): w.writerow([k, json.dumps(g)])
