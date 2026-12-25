"""How many valid hot runs has every puzzle had? Writes data/hot_coverage.csv (one row per puzzle) and data/hot_runs_valid.csv (one row per run), prints yields by pass.
  git fetch origin '+refs/heads/claude/*:refs/remotes/origin/claude/*'; python3 tools/hot_coverage.py

Base: data/hot_runs_all.csv of claude/meta-analysis (1,637 runs up to 25 Dec 08:45 UTC, rebuilt from logs and plans), plus the runs after that (NEW, below).
Corrected here: Kaggle runs k1-k13 on the 68 puzzles of fleongg's starts.csv began from rough programs (flaw in kaggle_run.py), so they are 'rough', not 'bank'.
valid = started from the bank of its day. proper = valid and at least 1,950 s in local time; a Kaggle second counts as 0.27 local ones.
won = shorter than the bank at the start of the run (saved: instructions, credited to the run that brought them first for the base list)."""
import collections, csv, io, json, subprocess, sys
csv.field_size_limit(10 ** 9); KG = .27
def show(b, f): return subprocess.run(["git", "show", f"origin/claude/{b}:{f}"], capture_output=True, text=True, check=True).stdout
def rows(b, f): return list(csv.DictReader(io.StringIO(show(b, f))))
def jl(b, f): return [json.loads(l) for l in show(b, f).splitlines()]
ADO, TES, ELE, META, FF, GIF = "adoring-maxwell-q6u3r8", "beautiful-tesla-g27rjs", "elegant-euler-zhbik0", "meta-analysis", "nifty-feynman-8p5dgv", "gifted-mayer-d34bvk"
BANK = {r["id"]: r["program"].count("[") - 1 for r in csv.DictReader(open("data/best.csv"))}
BD = {r["id"]: r for r in csv.DictReader(open("data/bounds.csv"))}
ROUGH = {r["id"] for r in rows("kaggle-downloads", "fleongg/santa-2026-slow-cooling-engine-and-programs/starts.csv")}
jobs = lambda n: [j["id"] for j in json.loads(show(TES, f"kaggle_runs/{n}/jobs.json"))]
IMP = collections.defaultdict(list)
for r in rows(META, "data/improvements.csv"): IMP[r["puzzle"]].append((int(r["time_utc"][8:10]) + (int(r["time_utc"][11:13]) + int(r["time_utc"][14:]) / 60) / 100, int(r["after"]), int(r["before"])))
def length(p, t):   # bank length at day.hour (minutes as a fraction of the hour)
    v = sorted(IMP[p]); a = [x[1] for x in v if x[0] <= t]
    return min(a) if a else (v[0][2] if v else int(BD[p]["best"]))
R = []
def add(p, g, t, where, secs, shi, start, saved, begin=None): R.append(dict(puzzle=p, family=BD[p]["family"], group=g, start_time=t, where=where, secs=secs, local_secs=round(secs * (KG if where == "kaggle" else 1)), shi=shi, start=start, bank_then=begin or length(p, t), saved=saved))
for r in rows(META, "data/hot_runs_all.csv"):
    st = "rough" if r["start"] == "bank" and r["group"][0] == "k" and r["puzzle"] in ROUGH else r["start"]
    add(r["puzzle"], r["group"], float(r["start_time"]), r["where"], int(r["secs"]), int(r["shi"]), st, int(r["saved"]))
for n in ("0993", "0251", "0786", "0444"): add("scored_" + n, "E15", 23.12, "local", 3300, 20, "bank", 0)
P = lambda s: ["scored_" + x for x in s.split()]
S12, TOP1, TOP2 = P("0849 0508 0764 0573 0663 0466 0397 0915 0012 0795 0030 0670"), P("0037 0345 0692 0917"), P("0876 0964 0179 0088")
# after 08:45 UTC, or Kaggle results that came in later: name, start, secs, shi, puzzles, {puzzle: saved}
NEW = [("s73", 25.07, 2000, 20, P("0734 0903 0468 0935 0666 0782 0920 0426 0489 0384 0458 0157"), {"0734": 1}), ("exp51-s86", 25.07, 6000, 20, P("0117 0663 0397 0915"), {"0915": 1}),
  ("s87", 25.08, 6000, 10, TOP2, {}), ("s88", 25.08, 6000, 5, TOP1, {"0037": 3}), ("G28-s89", 25.08, 2000, 10, S12, {"0764": 2, "0508": 2, "0012": 2, "0670": 2, "0466": 1}),
  ("s90", 25.083, 6000, 10, P("0788 0944 0403 0208"), {"0403": 1}), ("s92", 25.081, 6000, 10, P("0580 0640 0493 0826"), {}), ("s93", 25.082, 6000, 10, P("0375 0106 0725 0751"), {"0375": 1}),
  ("s94-n16", 25.084, 6000, 10, TOP1, {}), ("s120", 25.097, 6000, 10, P("0698 0594 0819 0342"), {}), ("G29-s121", 25.098, 2000, 10, S12, {})]
for g, t, s, h, ps, w in NEW:
    for p in ps: add(p, g, t, "local", s, h, "bank", w.get(p[-4:], 0))
for r in jl("fresh-optimizer", "fresh/r0411_popjobs.jsonl"): add(r["k"], "s74-85", 25.071, "local", 2000, 20, "bank", 2 if r["seed"] == 78 else 0, 162)
KR = {(r["run"], r["id"]): r for r in rows(TES, "kaggle_runs/results.csv")}
for n, t, s in (("k10-ratio", 24.193, 4800), ("k11-ratio160", 24.2087, 7600), ("k12-ratio127", 24.228, 7600), ("k13-fresh160", 24.2295, 7600)):
    for p in jobs(n): b, q = length(p, t), int(KR[n, p]["program"]); add(p, n, t, "kaggle", s, 20, "rough" if p in ROUGH else "bank", max(0, b - q) if q > 0 and p not in ROUGH else 0, b)
R.sort(key=lambda r: r["start_time"]); seen, prop, exp = collections.Counter(), collections.Counter(), collections.Counter()
for r in R:
    p = r["puzzle"]; r["valid"] = int(r["start"] == "bank"); r["proper"] = int(r["valid"] and r["local_secs"] >= 1950)
    r["valid_before"], r["proper_before"], r["local_secs_before"] = seen[p], prop[p], exp[p]
    r["ratio_then"] = round(r["bank_then"] / float(BD[p]["random_thr"]), 3) if BD[p]["random_thr"] else ""
    seen[p] += r["valid"]; prop[p] += r["proper"]; exp[p] += r["valid"] * r["local_secs"]
# shortest final set on record (any run whose length is logged)
SET = collections.defaultdict(list)
def s_(p, v):
    if v not in (None, "", "0", 0): SET[p].append(int(float(v)))
for b, f in ((ELE, "data/hot_ends_elegant.jsonl"), ("brave-euler-9dkm67", "runs/popjobs.jsonl"), ("quirky-shannon-abs0vj", "runs/popjobs.jsonl"), ("pensive-bohr-9tnqdc", "logs/pensive-bohr/popjobs_summary.jsonl"), (FF, "logs/coordination/seed90.jsonl"), ("fresh-optimizer", "fresh/r0411_popjobs.jsonl")):
    for r in jl(b, f): s_(r["k"], r.get("set"))
for r in jl(ELE, "experiments/indep_log.jsonl") + jl(ELE, "experiments/long_indep_log.jsonl") + jl(ELE, "experiments/mixed_seed27_log.jsonl") + jl(ELE, "experiments/ratio_seed32_log.jsonl"): s_(r["k"], r["set"])
for r in jl(GIF, "fresh/ends/gifted_mayer.jsonl"): s_(r["k"], r["len"])
for r in rows(TES, "kaggle_runs/results.csv"): s_(r["id"], r["shortest_set"])
for r in rows(ADO, "data/hot_runs_adoring.csv"):
    if r["status"] == "done" and r["arm"] != "grow": s_(r["id"], r["value_set"])
RUN = collections.defaultdict(list)   # running or queued at the time of the audit
for n in ("k14-long", "k15-top8", "k16-cool160", "k17-cool105", "k18-cool127"):
    for p in jobs(n): RUN[p].append(n)
for n, ps in (("s95", "0879 0236 0039 0716 0533 0872 0615 0713 0078 0071 0574 0783"), ("s136", "0621 0673 0935 0518 0117 0047 0475 0662 0979 0706 0441 0964"), ("s137-139", "0345 0037 0692 0876"), ("s140", " ".join(p[-4:] for p in S12)), ("s141", "0876 0964 0179 0088")):
    for p in P(ps): RUN[p].append(n)
by = collections.defaultdict(list)
for r in R: by[r["puzzle"]].append(r)
with open("data/hot_runs_valid.csv", "w", newline="") as f: w = csv.DictWriter(f, list(R[0]), lineterminator="\n"); w.writeheader(); w.writerows(R)
T = []
for p in sorted(BANK):
    q = by[p]; v = [r for r in q if r["valid"]]; pr = [r for r in v if r["proper"]]; th = float(BD[p]["random_thr"] or 0)
    T.append(dict(id=p, family=BD[p]["family"], bank=BANK[p], ratio=round(BANK[p] / th, 3) if th else "", proper_runs=len(pr), short_runs=len(v) - len(pr), rough_runs=len(q) - len(v), local_core_h=round(sum(r["local_secs"] for r in v) / 3600, 2),
        wins=sum(r["saved"] > 0 for r in v), instructions=sum(r["saved"] for r in v), closest_set_to_bank=min(SET[p]) - BANK[p] if SET[p] else "", running=" ".join(RUN[p]), runs=" ".join(r["group"] + ("*" if not r["valid"] else "" if r["proper"] else "~") for r in q)))
with open("data/hot_coverage.csv", "w", newline="") as f: w = csv.DictWriter(f, list(T[0]), lineterminator="\n"); w.writeheader(); w.writerows(T)
if __name__ == "__main__":
    print(len(R), "runs;", sum(r["valid"] for r in R), "valid;", sum(r["proper"] for r in R), "proper")
    def line(t, q): c = sum(r["local_secs"] for r in q) / 3600; s = sum(r["saved"] for r in q); w = sum(r["saved"] > 0 for r in q); print(f"{t:58s} runs {len(q):4d} wins {w:3d} ({100 * w / max(1, len(q)):4.1f} %) instr {s:3d} core h {c:6.1f} each {c / s if s else float('inf'):5.1f}")
    for g in ("k10-ratio", "k11-ratio160", "k12-ratio127", "k13-fresh160"): line(g, [r for r in R if r["group"] == g and r["valid"]])
    for key, sel, name in (("proper_before", "proper", "proper runs by number of earlier proper ones"), ("valid_before", "valid", "all valid runs by number of earlier valid ones")):
        print("\n" + name)
        for fam, lo, hi, a, b in (("mixed", 0, 130, 1.10, 9), ("mixed", 130, 160, 1.10, 9), ("mixed", 130, 160, 0, 1.10), ("mixed", 160, 180, 1.10, 9), ("mixed", 160, 180, 1.05, 1.10), ("mixed", 180, 220, 1.12, 9), ("mixed", 180, 220, 0, 1.12), ("structured", 0, 999, 1.05, 9), ("structured", 0, 999, 0, 1.05)):
            for i, j in ((0, 0), (1, 1), (2, 2), (3, 99)): line(f"{fam} {lo}-{hi - 1} ratio {a}-{b}: {i}{'+' if j > i else ''} before", [r for r in R if r[sel] and r["family"] == fam and lo <= r["bank_then"] < hi and r["ratio_then"] != "" and a <= r["ratio_then"] < b and i <= r[key] <= j])
