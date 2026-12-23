"""Exp 28c: does a voted hub open a better basin? Hubs as in hub_vote.py (generic dictionary: <= 2 ops from the starts,
R = 2^15), top HUBS distinct hubs per puzzle. Start = the best program's values. Arm hub: add the hub's cheapest
expression (bin/mitm over starts + program values < 2^24) and lock the hub as an extra target for phase 1 (anneal.cfg),
then unlock for phase 2 (reheat.cfg). Arm free: same two phases without a hub. Engine: fleongg gcg.cpp + src/bc_joint.patch
(adds "S" jobs = value sets). usage: python3 experiments/hub_seed.py BIN ENGINE_DIR id,id [HUBS=3] [SEEDS=3] [T1=20] [T2=20]"""
import sys, json, subprocess, bisect, collections, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes, is_valid
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
BIN, E, ids = sys.argv[1], sys.argv[2], sys.argv[3].split(','); NH, NS, T1, T2 = [int(x) for x in sys.argv[4:8]] + [3, 3, 20, 20][len(sys.argv) - 4:]
R, DB = 1 << 15, 15

def step(A):
    out = set(A)
    for a in A:
        for b in A:
            for v in (a + b, a - b, a * b, a // b if b and a % b == 0 else 0):
                if 0 < v < 1 << DB: out.add(v)
    return out

def hubs(p):
    D1 = step(set(p.starts)); D = sorted(step(D1)); D1 = sorted(D1)
    Qs = sorted({q for q in D + [a * b for a in D1 for b in D1 if a <= b] if 1 << 8 <= q < 1 << 26}); ev = []
    for i, t in enumerate(sorted(set(p.targets))):
        for Q in Qs:
            lo, hi = -(-(t - R) // Q), (t + R) // Q
            if lo <= hi and hi >= 1 << 25 and lo < 1 << 40: ev.append((lo, hi, i))
    ev.sort(); los = [e[0] for e in ev]; H = []
    for lo, hi, i in ev:
        j = bisect.bisect_right(los, lo); cov = {e[2] for e in ev[max(0, j - 3000):j] if e[0] <= lo <= e[1]}
        if len(cov) >= 3: H.append((len(cov), lo))
    out = []
    for c, h in sorted(set(H), reverse=True):
        if all(abs(h - g) > g // 100 for _, g in out): out.append((c, h))
    return out[:NH]

def cone(p, vals, h):
    pool = sorted(v for v in set(vals) | set(p.starts) if v < 1 << 24)[:60]
    line = f"J {p.limit} {len(pool)} {' '.join(map(str, pool))} 1 {h} 6\n"
    f = subprocess.run(['bin/mitm'], input=line, capture_output=True, text=True).stdout.split()
    if not f or f[0] != 'T' or int(f[2]) > 6: return None
    return [int(f[3 + 4 * i + 3]) for i in range(int(f[2]))]

def run(jobs, cfg, tag, extra):            # jobs: name -> (puzzle id, seed, kind, payload)
    with open(f'runs/{tag}.puz', 'w') as f, open(f'runs/{tag}.jobs', 'w') as g:
        f.write('id,starting_values,targets,value_limit,registers\n')
        for n, (k, s, kind, pay) in jobs.items():
            p = P[k]; f.write(f'{n},"{json.dumps(list(p.starts))}","{json.dumps(sorted(set(p.targets) | set(extra.get(n, ()))))}",{p.limit},48\n')
            if kind == 'S': g.write(f'S {n} {T1} {s} {len(pay)} ' + ' '.join(map(str, pay)) + '\n')
            else: g.write(f'J {n} {T2} {s} {len(pay)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in pay))
    out = Path(f'runs/{tag}.out'); out.unlink(missing_ok=True); secs = T1 if tag.endswith('1') else T2
    subprocess.run([BIN, '--puzzles', f'runs/{tag}.puz', '--best', 'data/best.csv', '--jobs', f'runs/{tag}.jobs', '--threads', '4', '--secs', str(secs),
                    '--cyc', str(secs), '--repair', '2', '--rb', '0.5', '--cfg', f'{E}/engine/{cfg}', '--out', str(out)], capture_output=True, text=True)
    L = out.read_text().split('\n'); res = {}
    for i, l in enumerate(L):
        if l.startswith('R '):
            _, n, _, m = l.split(); res[n] = [[a, int(b), int(c), int(d)] for a, b, c, d in map(str.split, L[i + 1:i + 1 + int(m)])]
    return res

J1, X = {}, {}
for k in ids:
    p = P[k]; vals = list(needed_recipes(p, recipes_of(p, B[k])))
    for c, h in hubs(p):
        cv = cone(p, vals, h)
        print(f'{k}: hub {h} serves {c} targets, cone {len(cv) if cv else "none"}', flush=True)
        if not cv: continue
        for s in range(1, NS + 1): n = f'{k}_h{h}_s{s}'; J1[n] = (k, s, 'S', vals + cv); X[n] = [h]
    for s in range(1, 2 * NS + 1): J1[f'{k}_free_s{s}'] = (k, s, 'S', vals)
r1 = run(J1, 'anneal.cfg', 'hub1', X)
J2 = {n: (J1[n][0], 100 + J1[n][1], 'J', g) for n, g in r1.items()}
r2 = run(J2, 'reheat.cfg', 'hub2', {})
res = collections.defaultdict(list)
for n, g in r2.items():
    k = n.split('_')[0] + '_' + n.split('_')[1]
    if is_valid(P[k], g): res[(k, 'free' if '_free_' in n else 'hub')].append(len(g))
for k in ids:
    print(f"{k}: best {len(B[k])} | free {sorted(res[(k, 'free')])} | hub {sorted(res[(k, 'hub')])}")
