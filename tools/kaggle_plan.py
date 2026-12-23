"""Job lists of the first Kaggle wave (exp K1-K6), written to runs/kjobs/*.json. q8 = population cooling, shi 20 -> slo 0.08 (exp 40)."""
import csv, json, random
from pathlib import Path
R = [r for r in csv.DictReader(open("data/bounds.csv"))]; sys_path = __import__("sys").path.insert(0, ".")
from santa.core import read_submission
B = {k: len(v) for k, v in read_submission("data/best.csv").items()}; F = {r["id"]: r["family"] for r in R}; H = {r["id"]: float(r["headroom"] or 0) for r in R}
Q = "shi=20 slo=0.08 plan=7 seg=24 "; O = Path("runs/kjobs"); O.mkdir(parents=True, exist_ok=True); rnd = random.Random(1)
tried = {"scored_" + x for x in "0012 0054 0076 0148 0154 0275 0294 0332 0438 0491 0917 0098 0860 0757 0161 0080 0740 0608 0708 0201 0059 0105 0516 0185 0382 0756".split()}
hard8 = ["scored_" + x for x in "0012 0054 0076 0148 0154 0275 0294 0332".split()]
J = lambda ids, secs, seed, tag, n=8, k=2: [dict(id=i, cfg=f"{Q}n={n} k={k}", secs=secs, seed=seed, tag=tag) for i in ids]
# mixed puzzles of 90-179 are covered by the sister session's exp 42 (santa-pop-a-1..3): not repeated here
key = lambda i: -H[i] / B[i]
ind = sorted((i for i in B if i not in tried and F.get(i) == "independent" and B[i] < 180), key=key); long_i = sorted((i for i in B if i not in tried and F.get(i) == "independent" and B[i] >= 180), key=key)
long_m = sorted((i for i in B if i not in tried and F.get(i) == "mixed" and B[i] >= 180), key=key)
W = {"k1-ind": J(ind[:32], 4800, 11, "q8"), "k3-time": J(hard8, 18000, 11, "q8"), "k4-pop": J(hard8, 18000, 11, "q32", 32, 8), "k5-long": J(long_m[:6] + long_i[:6], 11400, 11, "q8"), "k6-longmix": J(long_m[6:38], 4800, 11, "q8")}
for n, j in W.items(): json.dump(j, open(O / f"{n}.json", "w")); print(n, len(j), "jobs", round(sum(x["secs"] for x in j) * 1.05 / 14400, 1), "h on 4 threads; bank", min(B[x["id"]] for x in j), "-", max(B[x["id"]] for x in j))
print("independent < 180:", len(ind), "independent >= 180:", len(long_i), "mixed >= 180:", len(long_m), "families", {f: sum(F.get(i) == f for i in B) for f in set(F.values())})
