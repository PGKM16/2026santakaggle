"""Is a hot run a step onwards from its start program, or a fresh draw? Uses run logs only (no search). python3 experiments/meta_draws.py
End = shortest value set of the run. 'hand' = ends that are only in PLAN.md / COORDINATION.md texts."""
import collections as c, csv, io, json, re, statistics as st, subprocess, itertools
show = lambda b, f: subprocess.run(["git", "show", f"origin/claude/{b}:{f}"], capture_output=True, text=True, check=True).stdout
ELE, BRA = "elegant-euler-zhbik0", "brave-euler-9dkm67"
B = {r["id"]: r for r in csv.DictReader(io.StringIO(show("beautiful-tesla-g27rjs", "data/bounds.csv")))}
R, tr = [], []                                             # order, puzzle, secs, start, end
for l in show(BRA, "runs/popjobs.jsonl").splitlines():
    r = json.loads(l); R.append((r["seed"], r["k"], r["secs"], r["start"], r["set"]))
    tr.append((r["secs"], r["start"], r["set"], [(float(a), [int(x.split("/")[0]) for x in b.split()]) for a, b in re.findall(r"POP s ([\d.]+) len ([^\n]+)", r["log"])]))
for f in ("ratio_seed32", "mixed_seed27", "indep", "rough68_seed70", "mixed160_seed46", "long_mixed_seed29", "long_mixed_seed61", "structured_ratio_seed3"):
    for l in show(ELE, f"experiments/{f}_log.jsonl").splitlines(): r = json.loads(l); R.append((r["seed"] if r["seed"] != 3 else 45, r["k"], r["secs"], r["bank"], r["set"]))
def hand(seed, secs, t):
    for x in t.split(): k, s, e = x.split(":"); R.append((seed, "scored_" + k, secs, int(s), int(e)))
hand(47, 6000, "0037:182:182 0692:185:184 0345:184:182 0917:192:196 0876:182:175 0964:183:182 0179:188:186 0088:189:191")
hand(57, 6000, "0037:182:177 0692:184:181 0345:182:181 0917:192:197"); hand(66, 6000, "0037:177:177 0692:181:185 0345:181:180 0917:192:204")
hand(64, 2000, "0849:174:174 0508:173:174 0764:177:179 0573:162:161 0663:162:165 0466:167:166 0397:167:170 0915:166:168 0012:161:161 0795:164:170 0030:173:175 0670:156:159")
hand(63, 6000, "0788:200:203 0944:189:196 0403:203:205 0208:201:203"); hand(52, 6000, "0580:203:211 0640:184:187 0493:208:216 0826:184:188")
R = sorted(set(R)); print("runs from a bank program with known start and end:", len(R))
grp = c.defaultdict(list)
for s, k, secs, a, e in R: grp[B[k]["family"], "2000 s" if secs < 3000 else "6000 s"].append((e - a, a))
for g, v in sorted(grp.items()):
    d = [x for x, _ in v]; print(" ", *g, "n", len(d), "end - start: mean %+.2f sd %.2f" % (st.mean(d), st.stdev(d)), " below start %.0f %%, 3+ below %.0f %%, 5+ below %.1f %%" % tuple(100 * sum(x <= -q for x in d) / len(d) for q in (1, 3, 5)))
print("the same 8 long puzzles, 6000 s, three seeds in a row (47; 57/58; 66/68):")
top = ["0037", "0345", "0692", "0917", "0876", "0964", "0179", "0088"]; t = {(s, k[-4:]): (a, e) for s, k, secs, a, e in R if secs == 6000}
for ss in ((47,), (57, 58), (66, 68)):
    v = [t[s, k] for k in top for s in ss if (s, k) in t]; print("   n", len(v), "mean start %.2f mean end %.2f" % (st.mean(a for a, _ in v), st.mean(e for _, e in v)))
def panel(secs, name):
    """later run from a shorter start against an earlier run, same puzzle and length; earlier runs that won are left out (they were selected)"""
    P = []
    by = c.defaultdict(list)
    for s, k, se, a, e in R:
        if se in secs and B[k]["family"] == "mixed": by[k].append((s, a, e))
    for k, v in by.items():
        q = [(x[1] - y[1], x[2] - y[2]) for y, x in itertools.combinations(sorted(v), 2) if x[1] < y[1] and y[2] >= y[1]]
        if q: P.append((st.mean(a for a, _ in q), st.mean(b for _, b in q)))
    if len(P) > 1: print(f"{name}: {len(P)} puzzles, start fell by {-st.mean(a for a, _ in P):.2f}, end changed by {st.mean(b for _, b in P):+.2f} (se {st.stdev([b for _, b in P]) / len(P) ** .5:.2f}); a full step onwards would be {st.mean(a for a, _ in P):+.2f}, a fresh draw 0")
panel((1300, 2000, 2200, 2300), "2000 s"); panel((6000,), "6000 s")
print("does the length during the run predict the end? (48 runs of 2000 s, length against start)")
q = [x for x in tr if x[0] == 2000]
for i in range(0, 15, 2): print("   s = %.2f  correlation with end %.2f" % (q[0][3][i][0], st.correlation([st.mean(x[3][i][1]) / x[1] for x in q], [x[2] / x[1] for x in q])))
