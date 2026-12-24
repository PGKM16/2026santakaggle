"""Which puzzles (bank >= 60) had a long hot run (q8, >= 1300 s here or >= 2300 s on Kaggle)? Writes data/hot_coverage.csv and prints a table.
Reads our logs, the job lists in kaggle_runs/, elegant-euler's logs (git show); adoring-maxwell's data/hot_runs_adoring.csv."""
import csv, json, subprocess, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import read_submission
B = {k: len(v) for k, v in read_submission("data/best.csv").items()}; R = {r["id"]: r for r in csv.DictReader(open("data/bounds.csv"))}; runs = defaultdict(list)
show = lambda b, f: subprocess.run(["git", "show", f"origin/claude/{b}:{f}"], capture_output=True, text=True, check=True).stdout
def add(k, who, secs, where, st="done"): runs[k].append((who, secs, where, st))
for l in open("runs/popjobs.jsonl"): r = json.loads(l); add(r["k"], f"s{r['seed']}", r["secs"], "local")
for n in ("k1-ind", "k3-time", "k4-pop", "k5-long", "k6-longmix", "k7-mixrest", "k8-mix3"):
    for j in json.load(open(f"kaggle_runs/{n}/jobs.json")): add(j["id"], n, j["secs"], "kaggle", "done" if n[:2] in ("k3", "k4") else "not downloaded")
for f, w in (("experiments/indep_log.jsonl", "G19"), ("experiments/mixed_seed27_log.jsonl", "s27")):
    for l in show("elegant-euler-zhbik0", f).splitlines(): r = json.loads(l); add(r["k"], w, r["secs"], "local")
T3 = [x if isinstance(x, str) else x["id"] for x in json.load(open("data/mixed_t3.json"))]
for a, b, w, st in ((20, 40, "s24", "done"), (40, 60, "s26", "done"), (80, 96, "s27", "running")):
    for k in T3[a:b]: add(k, w, 1300, "local", st)
fam = {k: R[k]["family"] for k in B}; bin_ = lambda n: next(f"{lo}-{hi}" for lo, hi in ((60, 89), (90, 139), (140, 159), (160, 179), (180, 219), (220, 999)) if lo <= n <= hi)
for r in csv.DictReader(show("adoring-maxwell-q6u3r8", "data/hot_runs_adoring.csv").splitlines()):   # exp 39-43; growing target sets and runs under 1300 s do not count
    if float(r["secs"]) >= 1300 and "grow" not in r["arm"]: add(r["id"], f"exp{r['exp']} s{r['seed']}", int(float(r["secs"])), r["where"], r["status"])
for k in ("0993", "0251", "0786", "0444"): add("scored_" + k, "E15", 3300, "local")
g = defaultdict(list); rows = []
for k in sorted(B):
    if B[k] < 60: continue
    h = max(0.0, float(R[k]["headroom"] or 0) - (int(R[k]["best"]) - B[k])); q = runs[k]; g[fam[k], bin_(B[k])].append((k, h, len(q)))
    rows.append([k, fam[k], B[k], bin_(B[k]), round(h, 1), len(q), "; ".join(f"{a} {s}s {w} ({st})" for a, s, w, st in q)])
with open("data/hot_coverage.csv", "w", newline="") as f: w = csv.writer(f); w.writerow(["id", "family", "bank", "group", "est_headroom", "long_hot_runs", "runs"]); w.writerows(rows)
print("| family | bank | puzzles | est. headroom | never run hot | their headroom |\n|---|---|---|---|---|---|")
for a in sorted(g, key=lambda x: (x[0], int(x[1].split("-")[0]))):
    v = g[a]; n = [x for x in v if not x[2]]; print(f"| {a[0]} | {a[1]} | {len(v)} | {sum(x[1] for x in v):.0f} | **{len(n)}** | {sum(x[1] for x in n):.0f} |")
for k in ("scored_0442", "scored_0468"): print(k, runs[k])
