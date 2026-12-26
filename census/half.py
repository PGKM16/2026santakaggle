"""Does the rank of a half-finished program predict its final length? (plan in PLAN.md, "Wide beam, first check")
Half = value set for the first 5 of the 10 targets of a cut puzzle (order: the shuffle of bench_cuts.py). It is frozen by making all its values targets, then the other 5 are finished by the same engine.
  python3 census/half.py run [HALVES=12] [SEC_HALF=20] [SEC_REST=40]      python3 census/half.py report"""
import collections, json, random, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R), str(R / 'census')]
from santa.core import load_puzzles
from plant import chain, L
W = R / 'runs/census'; LOG = R / 'census/half.jsonl'; KS = ['0281', '0318', '0481', '0765']
def cool(name, starts, targets, secs, seed):
    t = W / f'half_{name}'; tg = sorted(set(targets)); g = chain(starts, tg)
    Path(f'{t}.csv').write_text(f'id,starting_values,targets,value_limit,registers\nx,"{json.dumps(starts)}","{json.dumps(tg)}",{L},48\n')
    Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.cfg').write_text('q8 deep=1 h=1 M=200 shi=20 slo=0.08 shr=0.03 plan=7 n=8 seg=24 k=2 rlim=-9999\n')
    Path(f'{t}.jobs').write_text(f'J x {secs} {seed} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    q = subprocess.run([str(R / 'bin/gcfar'), '--puzzles', f'{t}.csv', '--best', f'{t}.best', '--ref', '1000', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--repair', '0.1', '--cpu', '1', '--rb', '0.5', '--cfg', f'{t}.cfg'], capture_output=True, text=True)
    F = [set(map(int, l.split()[2:])) - set(starts) for l in q.stdout.split('\n') if l.startswith('FSET')]
    if not F: raise SystemExit(q.stdout[-500:] + q.stderr[-500:])
    V = min(F, key=len); assert set(tg) <= V | set(starts)
    B, left = set(starts), set(V)      # replay: every value must be one step from earlier ones
    while left:
        n = {v for v in left if any(v - a in B or v + a in B or a - v in B or (a and v % a == 0 and v // a in B) or v * a in B for a in B)}
        assert n, 'set is not buildable'; B |= n; left -= n
    for e in ('csv', 'best', 'cfg', 'jobs'): Path(f'{t}.{e}').unlink()
    return V
def run(n=12, s1=20, s2=40):
    P = load_puzzles(R / 'data/puzzles.csv'); done = {(d['k'], d['half']) for d in map(json.loads, LOG.open())} if LOG.exists() else set()
    def one(j):
        k, z = j; p = P[f'scored_{k}']; T = list(p.targets); random.Random(p.id).shuffle(T); T = T[:10]; s = list(p.starts)
        H = cool(f'{k}_{z}', s, T[:5], int(s1), 100 + z); tot = [len(cool(f'{k}_{z}', s, [*H, *T[5:]], int(s2), y)) for y in (100, 101)]
        with LOG.open('a') as f: f.write(json.dumps(dict(k=k, half=z, len=len(H), total=tot)) + '\n')
        print(k, z, len(H), tot, flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(one, [(k, z) for z in range(int(n)) for k in KS if (k, z) not in done]))
def report():
    G = collections.defaultdict(list); X, Y, N, A = [], [], [], []
    for d in map(json.loads, LOG.open()): G[d['k']].append(d)
    for k, v in sorted(G.items()):
        h = [d['len'] for d in v]; t = [st.mean(d['total']) for d in v]; a = [y - x for x, y in zip(h, t)]
        X += [x - st.mean(h) for x in h]; Y += [y - st.mean(t) for y in t]; A += [x - st.mean(a) for x in a]; N += [d['total'][0] - d['total'][1] for d in v]
        print(k, 'halves', len(v), 'length', min(h), '-', max(h), 'mean', round(st.mean(h), 1), '| total mean', round(st.mean(t), 1), 'best', min(min(d['total']) for d in v), '| rest', round(st.mean(a), 1))
    n = len(X); f = n / (n - len(G)); m = lambda a, b: sum(p * q for p, q in zip(a, b)) / n * f; noise = sum(x * x for x in N) / n / 4     # variance of a mean of two seeds
    r = m(X, Y) / (m(X, X) * m(Y, Y)) ** .5; q = [Y[i] - m(X, Y) / m(X, X) * X[i] for i in range(n)]
    print(f'n {n}  r(half length, total) {r:+.2f} (se {(1 - r * r) / (n - len(G) - 1) ** .5:.2f})  slope {m(X, Y) / m(X, X):+.2f}  sd half {m(X, X) ** .5:.2f}  sd total {m(Y, Y) ** .5:.2f}, of which finishing noise {noise ** .5:.2f}')
    print(f'left after the half length: variance {m(q, q):.2f}, noise {noise:.2f} -> true differences between halves of equal length: sd {max(0, m(q, q) - noise) ** .5:.2f}')
if __name__ == '__main__': dict(run=run, report=report)[sys.argv[1]](*sys.argv[2:])
