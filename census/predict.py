"""How early does a cooling run show how it will end? Correlation, inside each puzzle, of the shortest copy after step i with the final set (runs/bench/log.jsonl, 'low' = one value per temperature step). Also: mean final length of the better half and best quarter at step i, against the mean.   python3 census/predict.py"""
import collections, json, statistics as st
G = collections.defaultdict(list)
for d in map(json.loads, open('runs/bench/log.jsonl')): G[d['k']].append((d['low'], d['set']))
m = min(len(l) for v in G.values() for l, _ in v); n = sum(map(len, G.values())); print('runs', n, 'steps', m)
c = lambda v: [x - st.mean(v) for x in v]
for i in range(m):
    a, b, q = [], [], []
    for v in G.values():
        x, y = c([l[i] for l, _ in v]), c([s for _, s in v]); a += x; b += y
        o = sorted(range(len(x)), key=lambda j: x[j]); q += [y[j] for j in o[:len(o) // 4]]
    r = sum(p * w for p, w in zip(a, b)) / (sum(p * p for p in a) * sum(w * w for w in b)) ** .5
    print(f'step {i + 1:2} r {r:+.2f}  spread {st.pstdev(a):.1f}  best quarter ends {st.mean(q):+.2f} (se {st.stdev(q) / len(q) ** .5:.2f})')
print('spread of final', round(st.pstdev(b), 2))
import random
# Racing, replayed from the finished runs: start N, stop all but the best M after step i, same total time as B full runs (steps take equal time). Difference of the expected best final set against B independent full runs.
rnd = random.Random(1); B = 4; R = 4000; base = {}
P = {k: v for k, v in G.items()}
for k, v in P.items(): base[k] = [min(s for _, s in rnd.sample(v, B)) for _ in range(R)]
print(f'racing against best of {B}, 32 runs per puzzle as the pool')
for i in (4, 7, 10, 13, 16):
    f = i / m
    for M in (1, 2, 3):
        N = int((B - M * (1 - f)) / f + 1e-9)
        if not M < N <= 16: continue
        D = [st.mean(min(s for _, s in sorted(rnd.sample(v, N), key=lambda x: (x[0][i - 1], rnd.random()))[:M]) for _ in range(R)) - st.mean(base[k]) for k, v in P.items()]
        print(f'stop after {i:2} start {N:2} keep {M}  {st.mean(D):+.2f}', [round(x, 2) for x in D])
