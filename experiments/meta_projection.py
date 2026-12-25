"""Projection to 28 January from the measured spread of run results: every run is a draw (end = mu + sd * noise), only the shortest counts.
Reads data/improvements.csv, data/hot_runs_all.csv; python3 experiments/meta_projection.py"""
import csv, math, random, collections as c
random.seed(1)
# measured by experiments/meta_draws.py: mean and sd of end - bank for one local 2000 s run
GAP = {"mixed": (2.12, 2.41), "independent": (5.80, 2.79), "structured": (0.50, 0.52)}   # n 145, 40, 12 runs
REF = {"mixed": 160, "independent": 160, "structured": 107}                              # median length of those runs; gap grows with length, spread with its root
DBL = 0.0075                                  # shorter by this share of the length per doubling of the run time (exp 27, k3/k4)
Phi = lambda z: .5 * (1 + math.erf(z / 2 ** .5)); phi = lambda z: math.exp(-z * z / 2) / (2 * math.pi) ** .5
CAL = {"mixed": 94 / 150, "independent": 1, "structured": 1}   # found / modelled on past runs, see the check below; structured: no gain from longer runs assumed (exp 41g, G23)
gain = lambda gap, sd: sd * (phi(gap / sd) - gap / sd * (1 - Phi(gap / sd)))      # expected instructions of one run
Q = {r["puzzle"]: r for r in csv.DictReader(open("data/hot_runs_all.csv"))}
fam = {}; L = {}
for r in csv.DictReader(open("data/hot_runs_all.csv")): fam[r["puzzle"]] = r["family"]; L[r["puzzle"]] = int(r["bank_22dec"])
def one(p, t): return CAL[p[4]] * gain(p[0] - (p[4] != "structured") * DBL * p[2] * math.log2(t), p[1])
def total(core_h, memory, cap=(209, 215, 426)):
    """spend core_h greedily; memory = share of every gain that also shifts the next draws (0 = fresh draw, 1 = full step onwards)"""
    P = []
    for f, n in zip(("mixed", "independent", "structured"), cap):
        ls = [L[p] for p in L if fam[p] == f and L[p] >= 90]
        for _ in range(n):
            m, sd = GAP[f]; l = random.choice(ls)
            P.append([m * l / REF[f], sd * (l / REF[f]) ** .5, l, 1, f])
    import heapq
    def best(p):                                                                    # best run length in units of 2000 s
        return max((one(p, t) / (t * 2000 / 3600), t) for t in (1, 3, 9, 27))
    h = []; 
    for i, p in enumerate(P): r, t = best(p); h.append((-r, i, t))
    heapq.heapify(h); used = got = 0; by = c.Counter()
    while used < core_h:
        r, i, t = heapq.heappop(h); p = P[i]; g = one(p, t); used += t * 2000 / 3600; got += g; by[p[4]] += g; p[0] += g * (1 - memory)
        r, t = best(p); heapq.heappush(h, (-r, i, t))
    return got, by
act = [r for r in csv.DictReader(open("data/hot_runs_all.csv")) if r["where"] == "local" and r["start"] == "bank" and int(r["secs"]) < 3000]
for f in GAP:
    a = [r for r in act if r["family"] == f and int(r["bank_22dec"]) >= 90]; pr = sum(gain(GAP[f][0] * L[r["puzzle"]] / REF[f], GAP[f][1] * (L[r["puzzle"]] / REF[f]) ** .5) for r in a)
    print(f"check on local runs under 3000 s, {f}: {len(a)} runs, model {pr:.0f} instructions, found {sum(int(r['saved']) for r in a)}")
for ch, name in ((600,"the last 33 h, for comparison: 158 found"), (4000, "about 5 cores without a break"), (16000, "20 cores, the rate of 25 Dec"), (32000, "40 cores"), (160000, "200 cores"), (1000000, "1,200 cores")):
    print(f"{ch:8d} core h ({name}):", " | ".join(f"memory {m}: -{total(ch, m)[0]:.0f} {dict((k, round(v)) for k, v in total(ch, m)[1].items())}" for m in (0, .17)))
