"""O7: combine many partial rebuilds of ONE program. bin/gcv (tools/build_pool.py) deletes and rebuilds parts of a program and keeps every result up to 3 instructions
longer (POOLDIR/ID.pool); bin/poolmin (src/poolmin.cpp) then looks for the smallest derivable subset of start program + a few random rebuilds, many times (registers ignored).
Why not CP-SAT: it finds the known improvement in 0.4-3 s among old + new values only, but not in 40 s with 100 further values.
usage: python experiments/pool_union.py solve POOLDIR START.csv ID SECS SEED [SUB=40] [CYC=0.2] [CHAIN=1] [PLANT=0]
           PLANT = n: positive control, the values of the known shorter program (data/best.csv) are added as n groups (1 = together, 3 = scattered)
       python experiments/pool_union.py cover POOLDIR SMALLEST.jsonl    (how many of the values the known improvement needs are in the pool? smallest_change.py output)
       python experiments/pool_union.py params POOLDIR SMALLEST.jsonl   (which way of deleting brings needed values?)"""
import collections, json, random, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes
def pool(d, k):   # (length - start, mode, size, ban, rhs, values)
    f = Path(d) / f'{k}.pool'; out = []
    for l in f.open() if f.exists() else []:
        t = l.split()
        if len(t) >= 7 and len(t) == 7 + int(t[6]): out.append((int(t[5]), t[1], int(t[2]), float(t[3]), int(t[4]), frozenset(map(int, t[7:]))))
    return out
if __name__ == '__main__':
    cmd, d = sys.argv[1:3]
    if cmd == 'solve':
        start, k, secs, seed = sys.argv[3:7]; sub, cyc, chain, plant = (sys.argv[7:] + ['40', '0.2', '1', '0'][len(sys.argv) - 7:]); plant = int(plant)
        p = load_puzzles('data/puzzles.csv')[k]; S = set(p.starts); vals = lambda f: set(needed_recipes(p, recipes_of(p, read_submission(f)[k]))) - S; s = lambda z: ' '.join(map(str, z))
        a = vals(start); G = [(2.0 ** -v[0], sorted(v[5])) for v in pool(d, k)]
        if plant: b = sorted(vals('data/best.csv') - a); random.Random(1).shuffle(b); G += [(0.5 if len(G) < 50 else 0.02 * sum(g[0] for g in G), b[i::plant]) for i in range(plant)]
        r = subprocess.run(['bin/poolmin', secs, seed, '1', '0.002', cyc, chain, sub], input=f'{p.limit} {len(S)} {len(p.targets)} {len(a)} 0\n{s(p.starts) if len(S) == len(p.starts) else s(S)}\n{s(p.targets)}\n{s(a)}\n\n{len(G)}\n' + ''.join(f'{w} {len(g)} {s(g)}\n' for w, g in G), capture_output=True, text=True).stdout.strip().split('\n')
        X = [l.split()[2:] for l in r if l.startswith('S ')]
        if X:
            n = min(map(len, X)); Path('runs/pool/sets').mkdir(parents=True, exist_ok=True); json.dump([list(map(int, x)) for x in X if len(x) == n], open(f'runs/pool/sets/{k}_{n}_{"plant" if plant else "pool"}_{seed}.json', 'w'))
        print(k, f'plant{plant}' if plant else 'pool', 'groups', len(G), 'sub', sub, r[-1], flush=True); sys.exit()
    tot = collections.defaultdict(lambda: [0, 0, 0, 0])
    for l in open(sys.argv[3]):
        j = json.loads(l); k = j['k']; V = pool(d, k)
        if not V or 'in' not in j: continue
        I = set(j['in']); A = set().union(*[v[5] for v in V])
        for v in V:
            for key in (f'mode {v[1]}', f'size {v[2]:2d}', f'ban {v[3]}', f'rhs {v[4]:2d}', f'length +{v[0]}'): t = tot[key]; t[0] += 1; t[1] += len(v[5]); t[2] += len(v[5] & I); t[3] += len(v[5] & I) >= 3
        if cmd == 'cover': print(k, j['status'], 'needs', len(I), 'in pool', len(I & A), '| pool', len(A), 'rebuilds', len(V), 'most in one', max(len(I & v[5]) for v in V), 'shortest', min(v[0] for v in V))
    if cmd == 'params':
        for key, t in sorted(tot.items()): print(f'{key:10s} rebuilds {t[0]:5d}  new values {t[1] / t[0]:5.1f}  needed per rebuild {t[2] / t[0]:.3f}  with >= 3 needed {100 * t[3] / t[0]:.1f} %')
