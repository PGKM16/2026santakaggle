"""Exp G38 (1): is racing better than plain runs? No new runs: length curves (field low = shortest of the 8 copies after each of 24 equal time steps) of data/roomtest_adoring.jsonl.
Plan (m starts, cut after step j, r go on) costs (m*j + r*(24-j))/24 runs; compared with the mean best of that many plain runs (interpolated between whole numbers), drawn without replacement from the 16 runs per puzzle.
  python3 experiments/race_plan.py CURVES.jsonl"""
import json, random, statistics as st, sys, collections
G = collections.defaultdict(list)
for r in map(json.loads, open(sys.argv[1])):
    if r["set"] and len(r["low"]) == 24: G[r["k"]].append((r["low"], r["set"]))
def corr(a, b):
    x, y = st.mean(a), st.mean(b); d = (sum((u - x) ** 2 for u in a) * sum((v - y) ** 2 for v in b)) ** .5
    return sum((u - x) * (v - y) for u, v in zip(a, b)) / d if d else 0
S = [20 * (0.08 / 20) ** (j / 23) for j in range(24)]; print({k[-4:]: (len(v), sorted(x[1] for x in v)) for k, v in G.items()}); sd = st.mean(st.variance([x[1] for x in v]) for v in G.values()) ** .5; print("sd of the final length within a puzzle %.2f" % sd)
print("step   s     r pooled within puzzles | per puzzle")
for j in range(24):
    A = []; B = []; q = []
    for v in G.values():
        a = [x[0][j] for x in v]; b = [x[1] for x in v]; A += [y - st.mean(a) for y in a]; B += [y - st.mean(b) for y in b]; q.append(corr(a, b))
    print("%3d %6.2f  %+.2f | %s" % (j + 1, S[j], corr(A, B), " ".join("%+.2f" % x for x in q)))
rnd = random.Random(1); N = 4000
def plain(v, n): return st.mean(min(x[1] for x in rnd.sample(v, n)) for _ in range(N)) if n > 1 else st.mean(x[1] for x in v)
PL = {k: [plain(v, n) for n in range(1, len(v) + 1)] for k, v in G.items()}
print("plain best of n, mean over puzzles", [round(st.mean(PL[k][n - 1] for k in G), 2) for n in range(1, 17)])
def inter(p, c): i = int(c); return p[-1] if i >= len(p) else p[i - 1] + (c - i) * (p[i] - p[i - 1])
out = []
for m in (2, 3, 4, 6, 8, 12, 16):
    for r in (1, 2, 3, 4):
        if r >= m: continue
        for j in range(2, 24):
            c = (m * j + r * (24 - j)) / 24; g = {}
            for k, v in G.items():
                t = 0
                for _ in range(1500): q = sorted(rnd.sample(v, m), key=lambda x: (x[0][j - 1], rnd.random()))[:r]; t += min(x[1] for x in q)
                g[k] = inter(PL[k], c) - t / 1500
            out.append((st.mean(g.values()), m, r, j, round(c, 2), {k[-4:]: round(x, 2) for k, x in g.items()}))
out.sort(key=lambda x: -x[0]); print("best plans: gain in instructions at equal time, m starts, r go on, cut after step j (s), cost in runs, per puzzle")
for o in out[:12]: print("%+.2f m=%d r=%d j=%d (s=%.2f) cost %.2f %s" % (o[0], o[1], o[2], o[3], S[o[3] - 1], o[4], o[5]))
print("best gain for each cut step:", {j: max((round(o[0], 2), o[1], o[2]) for o in out if o[3] == j) for j in range(2, 24)})
K = list(out[0][5]); L = []
for h in K: b = max(out, key=lambda o: sum(o[5][k] for k in K if k != h)); L.append(b[5][h])
print("plan chosen on three puzzles, gain on the fourth:", L, "mean %.2f" % st.mean(L)); print("perfect foresight, best of 16 against the mean: %.2f" % st.mean(PL[k][0] - PL[k][-1] for k in G))
