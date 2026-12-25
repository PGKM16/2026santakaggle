"""Yield of the hot runs by group and by pass over the same puzzle, from data/hot_runs_all.csv (written by meta_history.py).
Only runs that started from the bank of their day; core hours in local units (a Kaggle core hour counts as 0.27). python3 experiments/meta_yield.py"""
import csv
R = [r for r in csv.DictReader(open("data/hot_runs_all.csv")) if r["start"] == "bank"]
for r in R: r["L"], r["s"] = int(r["bank_22dec"]), int(r["secs"])
def show(name, q):
    s, c = sum(int(r["saved"]) for r in q), sum(float(r["core_h_local"]) for r in q)
    print(f"{name:44s} runs {len(q):4d} wins {sum(r['saved'] != '0' for r in q):3d} instructions {s:3d} core h {c:6.1f} per core h {s / c if c else 0:.2f}")
f = lambda fam, lo, hi, where="", shi="20", smin=0, smax=99999: [r for r in R if r["family"] == fam and lo <= r["L"] < hi and where in ("", r["where"]) and shi in ("", r["shi"]) and smin <= r["s"] <= smax]
show("mixed 90-159, local, up to 2400 s", f("mixed", 0, 160, "local", smax=2400)); show("mixed 160-179, local, up to 2400 s", f("mixed", 160, 180, "local", smax=2400))
show("mixed 180-219, local, up to 2400 s", f("mixed", 180, 220, "local", smax=2400)); show("mixed 180-219, local, 6000 s", f("mixed", 180, 220, "local", smin=6000)); show("mixed, shi=10", f("mixed", 0, 999, shi="10"))
for w in ("local", "kaggle"): show("mixed, " + w, f("mixed", 0, 999, w, "")); show("structured, " + w, f("structured", 0, 999, w)); show("structured 90-139, " + w, f("structured", 90, 140, w))
show("independent", f("independent", 0, 999))
for lo, hi in ((90, 160), (160, 180), (180, 220)):
    for a, b in ((1, 1), (2, 2), (3, 3), (4, 4), (5, 5), (6, 6), (7, 99), (1, 2), (3, 99)): show(f"mixed {lo}-{hi - 1}, pass {a}-{b}", [r for r in f("mixed", lo, hi, shi="") if a <= int(r["pass_no"]) <= b])
