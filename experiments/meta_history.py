"""Rebuild the history of our best total from git and list every improvement once -> data/improvements.csv, data/run_groups.csv, data/hot_runs_all.csv.

    git fetch --unshallow origin; git fetch origin '+refs/heads/claude/*:refs/remotes/origin/claude/*'
    python3 experiments/meta_history.py [CUTOFF_COMMIT_TIME_UNIX]

An improvement = a commit whose data/best.csv holds a program shorter than every data/best.csv committed earlier on any branch.
Time and branch are those of the first commit, so a run can be up to about 2 h older. Methods come from commit texts and PLAN.md logs
(ATTR below, by hand); `confirmed` says whether a raw run log on some branch shows that length for that puzzle."""
import bisect, collections, csv, datetime, io, json, re, subprocess, sys
csv.field_size_limit(10 ** 9)
CUT = int(sys.argv[1]) if len(sys.argv) > 1 else 1798188300   # 25 Dec 2026, 08:45 UTC
def git(*a): return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout
def show(b, f): return git("show", f"origin/claude/{b}:{f}")
def sid(x): return "scored_" + x
ADO, TES, ELE, BRA = "adoring-maxwell-q6u3r8", "beautiful-tesla-g27rjs", "elegant-euler-zhbik0", "brave-euler-9dkm67"

# ---- run groups: name, start (day.hour UTC), secs per run, where, shi, n, start, core-h per run in local units, puzzles
KG = 0.27          # one Kaggle core hour in local core hours (0.22-0.32 measured by beautiful-tesla, 24 Dec 17:26 UTC)
def groups():
    G = []
    def add(name, t, secs, where, ps, shi=20, n=8, start="bank", kind="hot"):
        G.append(dict(group=name, start_time=t, secs=secs, where=where, shi=shi, n=n, start=start, kind=kind, puzzles=[p if p.startswith("scored") else sid(p) for p in ps]))
    T3 = [j["id"] for j in json.loads(show(TES, "data/mixed_t3.json"))]
    jobs = lambda n: [j["id"] for j in json.loads(show(TES, f"kaggle_runs/{n}/jobs.json"))]
    log = lambda b, f, s=None: [r["k"] for r in map(json.loads, show(b, f).splitlines()) if s is None or r["seed"] == s]
    A = [r for r in csv.DictReader(io.StringIO(show(ADO, "data/hot_runs_adoring.csv"))) if r["status"] == "done"]
    T = {"39": 23.02, "40": 23.10, "41": 23.14, "41b-e": 24.00, "41f": 24.07, "41g": 24.11, "41h": 24.13, "42": 23.16, "42b": 24.08, "45": 24.18, "46": 24.22, "47": 25.00, "48": 25.02, "49": 25.04, "50": 25.06}
    g = collections.defaultdict(list)
    for r in A:
        if r["exp"] in T and r["where"] in ("local",) or r["where"].startswith("kaggle"): g[r["exp"], r["seed"], r["secs"], r["where"].split(":")[0], r["start"], r["arm"]].append(r["id"])
    for (e, s, secs, w, st, arm), ps in g.items():
        if e in T: add(f"exp{e}-s{s}" + ("-rough" if st == "rough" else "") + ("" if arm == "q8" else "-" + arm), T[e], int(float(secs)), w, ps, shi=40 if arm == "p8" else 20, start=st)
    add("k1-ind", 23.23, 4800, "kaggle", jobs("k1-ind")); add("k5-long", 23.23, 11400, "kaggle", jobs("k5-long")); add("k6-longmix", 23.23, 4800, "kaggle", jobs("k6-longmix"))
    add("k3k4", 23.15, 18000, "kaggle", jobs("k3-time") + jobs("k4-pop"), start="rough")
    add("k7-s21", 24.02, 2400, "kaggle", jobs("k7-mixrest")); add("k8-s22", 24.02, 2400, "kaggle", jobs("k8-mix3")); add("k9-s31", 24.17, 4800, "kaggle", jobs("k9-mix160"))
    add("T3-s21", 24.00, 1300, "local", T3[:40]); add("T3-s23", 24.04, 1300, "local", T3); add("T3-s25", 24.12, 1300, "local", T3[:24] + T3[60:80])
    add("M3-s24", 24.14, 1300, "local", T3[20:60]); add("P30-s26", 24.14, 1300, "local", T3[40:60] + T3[:20]); add("G20-s27", 24.14, 1300, "local", log(ELE, "experiments/mixed_seed27_log.jsonl"))
    add("G19-ind-s31", 24.08, 2200, "local", log(ELE, "experiments/indep_log.jsonl"))
    P = lambda s: log(BRA, "runs/popjobs.jsonl", s)
    add("s28", 24.17, 2000, "local", P(28) + "0262 0369 0088 0198 0111 0815 0328 0870 0254 0374 0428 0476".split())
    add("s29", 24.17, 2000, "local", log(ELE, "experiments/long_mixed_seed29_log.jsonl") + "0037 0179 0375 0217 0964 0580 0698 0820 0263 0159 0790 0751 0003 0345 0692 0826 0119 0932 0725 0876 0793 0403 0208 0373 0993 0251".split())
    add("s32", 24.18, 2000, "local", P(32) + log(ELE, "experiments/ratio_seed32_log.jsonl"))
    add("s34", 24.19, 2000, "local", "0076 0413 0644 0605 0290 0161 0238 0936 0206 0047 0609 0662".split())
    add("s35", 24.20, 2000, "local", "0573 0764 0849 0117 0518 0915 0012 0466 0508 0397 0531 0663".split())
    add("s36", 24.20, 1300, "local", "0838 0860 0194 0062".split())       # 8 more puzzles are not named in the logs
    add("s38", 24.20, 2000, "local", P(38)); add("s39", 24.21, 2000, "local", "0173 0571 0244 0632 0386 0671 0090 0712 0482 0965 0335 0504".split())
    add("s40", 24.22, 2000, "local", "0573 0764 0849 0117 0518 0915 0012 0466 0508 0397 0531 0663".split())
    add("s41", 24.23, 2000, "local", "0680 0293 0257 0645 0440 0998 0287 0120".split()); add("s42", 24.225, 2000, "local", P(42))
    add("s46", 24.235, 2000, "local", log(ELE, "experiments/mixed160_seed46_log.jsonl")); add("s45x-struct", 24.21, 2300, "local", log(ELE, "experiments/structured_ratio_seed3_log.jsonl") + "0884 0220 0337 0743 0967 0549 0463 0462 0081 0429 0642 0758".split())
    TOP1, TOP2 = "0037 0345 0692 0917".split(), "0876 0964 0179 0088".split()
    add("s47-6000", 25.00, 6000, "local", "0345 0876 0037 0692 0917 0964 0179 0088".split()); add("s48-6000", 25.001, 6000, "local", P(48))
    add("s52-6000", 25.03, 6000, "local", "0788 0944 0403 0208 0580 0640 0493 0826 0819 0725 0342 0751".split()); add("s50s51-ind-6000", 25.01, 6000, "local", log(ELE, "experiments/long_indep_log.jsonl"), start="old bank")
    add("s55-ind-6000", 25.03, 6000, "local", "0112 0856 0115 0702".split()); add("s56-6000", 25.03, 6000, "local", "0198 0993 0204 0592".split())
    add("s57-6000", 25.034, 6000, "local", TOP1); add("s58-6000", 25.038, 6000, "local", TOP2); add("s60s61-6000", 25.045, 6000, "local", "0119 0820 0527 0235 0857 0133 0494 0264".split())
    add("s63-6000", 25.049, 6000, "local", "0788 0944 0403 0208".split()); add("s64", 25.049, 2000, "local", "0849 0508 0764 0573 0663 0466 0397 0915 0012 0795 0030 0670".split())
    add("s65", 25.051, 2000, "local", "0573 0764 0012 0475 0054 0491 0671 0229".split()); add("s66-6000", 25.052, 6000, "local", TOP1); add("s68-6000", 25.055, 6000, "local", TOP2)
    add("s69-6000-cool", 25.062, 6000, "local", TOP1, shi=10); add("s70", 25.062, 2000, "local", log(ELE, "experiments/rough68_seed70_log.jsonl")); add("s71-6000-n16", 25.066, 6000, "local", TOP2, n=16)
    add("s72", 25.068, 2000, "local", "0140 0854 0353 0194 0673 0407 0861 0969 0062 0291 0038 0934".split())
    for x in G:
        x["core_h_per_run"] = x["secs"] / 3600 * (KG if x["where"].startswith("kaggle") else 1); x["where"] = x["where"].split(":")[0]
    return sorted(G, key=lambda x: x["start_time"])

# ---- attribution: commit -> (group or method) for all its puzzles; "commit:puzzle" overrides
PUB = "public file"; CONE = "drift + cone rebuild"
ATTR = {"e15f94f": PUB, "161ce56": PUB, "810f7f7": PUB, "7354bf4": PUB, "c9d13a6": PUB, "1543d38": PUB, "1543d38:0871": "exp41b-e-s3", "fcf7a01": PUB, "3f72913": PUB, "e049c4e": PUB, "e049c4e:0764": "exp50-s59", "0e73a2b": PUB + " (inferred)",
 "68836e9": "single hot run", "047866e": "single hot run", "d0e5003": "single hot run", "35e0575": "reheat of the bank (shi 0.1-1)", "2cdc92b": "single hot run",
 "1857b16": "equal-length drift", "c48003e": CONE, "643362e": CONE, "67afabd": CONE, "be5fe94": CONE, "3ee191e": CONE, "06a930e": CONE,
 "6c5034e": "exp39-s4-p8", "7566e2d": "exp39-s4-p8", "5c321d9": "exp40-s3-p8", "66ddd99": "exp40-s3", "a8fc7ed": "exp40-s3", "054d22e": "exp41-s3", "04923b0": "exp42-s5",
 "6be44c9": "T3-s21", "94fa5bc": "k3k4", "405988e": "exp41b-e-s3", "462e98b": "T3-s21", "747602a": "exp41b-e-s3", "be04688": "T3-s23", "68e6416": "T3-s23", "0510177": "T3-s23", "3343b8c": "T3-s23", "b5c1281": "exp41f-s3",
 "13163c5": "G19-ind-s31", "7b13bdf": "T3-s23", "c55478c": "T3-s23", "e52d930": "T3-s23", "ada89ad": "T3-s25", "8e29076": "exp41h-s7", "8fb2aa4": "M3-s24", "50761f6": "P30-s26", "291b574": "G20-s27", "d4dd287": "exp41h-s7", "988f26f": "exp42b-s7",
 "8703928": "k6-longmix", "8703928:0410": "k1-ind", "8703928:0670": "region cooling (T4 pilot)", "8703928:0375": "k5-long", "8703928:0876": "k5-long", "648fec3": "G20-s27", "a4b56c3": "P30-s26", "6fd8c2c": "exp42b-s7", "173717c": "s32",
 "85d5837:0142": "exp42b-s7", "85d5837:0236": "exp45-s3", "9fa776a": "s32", "fcefad7": "exp45-s3", "0f150ae": "s36", "62a841b": "s35", "41b2da0": "s32", "3eee887": "s38", "cdcfc7d": "s38", "fefa99f": "s39", "5ed8a10": "s38",
 "3c593e1:0141": "exp42b-s7", "3c593e1:0889": "exp45-s3", "11a28d6": "s39", "56429eb": "s40", "92ee346": "s42", "c4a0699": "exp46-s43", "a9abde5": "s41", "80e0dc9": "s47-6000", "9a3d283": "exp47-s49", "fde633d": "s47-6000",
 "f72c1d6": "s48-6000", "9879671": "exp48-s52", "8dba15b": "s50s51-ind-6000", "e8a3b0e": "k9-s31", "fe1df6f": "s57-6000", "6b9c7e7": "s58-6000", "ac7ab5d": "exp49-s54", "97745c2": "s65", "ef841fd": "exp49-s54", "eed9d10": "s64",
 "d0ff49d": "s66-6000", "fcf8324": "s72", "f26cc31": "s69-6000-cool", "a091f4a": "s70", "27e8a33": "s71-6000-n16", "371b7da": "s72", "f3405bf": "s73"}

def logged():
    """(puzzle, program length) pairs seen in raw run logs"""
    S = set()
    for r in csv.DictReader(io.StringIO(show(ADO, "data/hot_runs_adoring.csv"))):
        if r["program"]: S.add((r["id"], int(float(r["program"]))))
    for r in csv.DictReader(io.StringIO(show(TES, "kaggle_runs/results.csv"))):
        if r["program"]: S.add((r["id"], int(r["program"])))
    for b, f in [(BRA, "runs/popjobs.jsonl")] + [(ELE, f"experiments/{x}_log.jsonl") for x in ("ratio_seed32", "mixed_seed27", "indep", "long_indep", "rough68_seed70", "mixed160_seed46")]:
        for r in map(json.loads, show(b, f).splitlines()):
            for v in (r.get("win"), r.get("len"), r.get("fit"), r.get("set")):
                if isinstance(v, int): S.add((r["k"], v))
            m = re.match(r"R \S+ (\d+) (\d+)", r.get("out") or "")
            if m: S |= {(r["k"], int(m[1])), (r["k"], int(m[2]))}
    return S

def main():
    fam = {r["id"]: r for r in csv.DictReader(io.StringIO(show(TES, "data/bounds.csv")))}
    br = collections.defaultdict(list)
    for r in git("for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/claude").split():
        if "meta-analysis" in r: continue
        for h in git("log", "--first-parent", "--format=%H", r).split(): br[h].append(r.split("/")[-1])
    C = []
    for l in git("log", "--remotes=origin/claude/*", "--full-history", "--format=%H|%ct|%P", "--", "data/best.csv").splitlines():
        h, t, p = l.split("|"); C.append((int(t), h, p.split()))
    C.sort(); C = [c for c in C if c[0] <= CUT]
    cache = {}
    def bank(h):
        if h not in cache:
            try: cache[h] = dict(list(csv.reader(io.StringIO(git("show", f"{h}:data/best.csv"))))[1:])
            except subprocess.CalledProcessError: cache[h] = {}
        return cache[h]
    n = lambda x: x.count("[") - 1
    G = {g["group"]: g for g in groups()}; L = logged(); best, origin, ev, un = {}, {}, [], set()
    for t, h, ps in C:
        for i, x in bank(h).items():
            if i not in best: best[i] = x; origin[i] = "public"; continue
            if n(x) >= n(best[i]): continue
            a = ATTR.get(h[:7] + ":" + i[-4:]) or ATTR.get(h[:7]); un |= {h[:7] + ":" + i[-4:]} if a is None else set()
            a = a or "?"; g = G.get(a); own = not a.startswith("public")
            loc = min([n(bank(p)[i]) for p in ps if i in bank(p)] or [n(best[i])])
            kind = ("own" if own else "public"); m = a if g is None else ("hot run, Kaggle" if g["where"] == "kaggle" else "hot run 6000 s, shi=10" if g["shi"] == 10 else "hot run 6000 s" if g["secs"] >= 6000 else "hot run 900-2400 s")
            if a.startswith(("s73", "exp39", "exp40")): m = "hot run 900-2400 s"
            ev.append(dict(time_utc=datetime.datetime.fromtimestamp(t, datetime.UTC).strftime("%Y-%m-%d %H:%M"), commit=h[:7], branch=br[h][0] if br[h] else "shared early history", puzzle=i, family=fam[i]["family"], targets=fam[i]["n"],
                before=n(best[i]), after=n(x), saved=n(best[i]) - n(x), length_at_run_start=loc, source=kind, method=m, group=a if g or a == "s73" else "", seed=(re.search(r"-?s(\d+)", a) or [None, ""])[1] if own and (g or a == "s73") else "",
                secs=g["secs"] if g else (2000 if a == "s73" else ""), shi=g["shi"] if g else (20 if a == "s73" else ""), start=g["start"] if g else ("bank" if a == "s73" else ""), start_program_from=origin[i], ratio_before=round(n(best[i]) / float(fam[i]["random_thr"]), 3) if fam[i]["random_thr"] else "",
                confirmed="log" if (i, n(x)) in L else ("" if own else "n/a")))
            best[i] = x; origin[i] = "own" if own else "public"
    if un: print("not attributed:", sorted(un))
    w = csv.DictWriter(open("data/improvements.csv", "w", newline=""), list(ev[0]), lineterminator="\n"); w.writeheader(); w.writerows(ev)
    by = collections.defaultdict(list)
    for e in ev: by[e["group"]].append(e)
    seen, rows, runs = collections.Counter(), [], []
    ln = {}
    for g in G.values():
        E = by[g["group"]]; won = {e["puzzle"]: e for e in E}
        rows.append({k: g[k] for k in ("group", "start_time", "where", "secs", "shi", "n", "start")} | dict(runs=len(g["puzzles"]), wins=len(E), instructions=sum(e["saved"] for e in E), core_h_local=round(len(g["puzzles"]) * g["core_h_per_run"], 1)))
        for p in g["puzzles"]:
            seen[p] += 1; e = won.get(p)
            runs.append(dict(puzzle=p, family=fam[p]["family"], bank_22dec=fam[p]["best"], group=g["group"], start_time=g["start_time"], where=g["where"], secs=g["secs"], shi=g["shi"], start=g["start"], pass_no=seen[p], core_h_local=round(g["core_h_per_run"], 3), saved=e["saved"] if e else 0))
    for f, r in (("data/run_groups.csv", rows), ("data/hot_runs_all.csv", runs)):
        w = csv.DictWriter(open(f, "w", newline=""), list(r[0]), lineterminator="\n"); w.writeheader(); w.writerows(r)
    print(len(ev), "improvements,", sum(e["saved"] for e in ev), "instructions; total now", sum(map(n, best.values())), "| runs", len(runs))
    miss = [e["group"] + ":" + e["puzzle"][-4:] for e in ev if e["group"] and e["group"] != "s73" and e["puzzle"] not in G[e["group"]]["puzzles"]]
    print("win not in the run list of its group:", miss)
if __name__ == "__main__": main()
