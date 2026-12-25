"""What do improvements change inside a program? Compares the intermediate values of old and new programs for every row of
data/improvements.csv, and of runs that did NOT win. Writes data/improvement_anatomy.csv and prints the tables of docs/META_ANALYSIS.md.

    python3 experiments/meta_anatomy.py STARTS     # STARTS: data/puzzles.csv, or a text file 'v,v,v;v,v;...' in id order (not committed)

helper = value that is neither a starting value nor a target. kept = share of the NEW program's helpers that the old one also has.
Only the starting values are needed, not the targets: every target is in both programs, so
  shared helpers = shared values - number of targets (column n of data/bounds.csv), exactly.
The split by size needs the targets themselves; there, unused values (sinks) of any known program are taken as targets, and only the
band below 16 bits is reported, where big puzzles have few targets."""
import collections, csv, io, json, re, statistics as st, subprocess, sys
csv.field_size_limit(10 ** 9)
def git(*a): return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout
def show(b, f): return git("show", f"origin/claude/{b}:{f}")
def values(starts, prog):
    R = list(starts) + [None] * 48; out = []
    for op, i, j, d in prog:
        a, b = R[i], R[j]
        v = a + b if op == "+" else a - b if op == "-" else a * b if op == "*" else a // b if a % b == 0 else None
        if v is None or v < 1: raise ValueError("bad program or starting values")
        R[d] = v; out.append(v)
    return out
def load_starts(f):
    txt = open(f, encoding="utf-8-sig").read()
    if txt.startswith("id,"):
        rows = list(csv.DictReader(io.StringIO(txt)))
        return {r["id"]: json.loads(r["starting_values"]) for r in rows}, {r["id"]: set(json.loads(r["targets"])) for r in rows}
    return {f"scored_{k + 1:04d}": [int(x) for x in p.split(",")] for k, p in enumerate(txt.strip().split(";"))}, {}
def dag(x):                                   # gcg text output -> program
    return [[l.split()[0], *map(int, l.split()[1:])] for l in x.splitlines()[1:] if l.strip()]
med = lambda v: round(st.median(v), 2) if v else None

def main():
    S, T = load_starts(sys.argv[1]); B = {}
    def bank(h):
        if h not in B: B[h] = {k: json.loads(p) for k, p in list(csv.reader(io.StringIO(git("show", f"{h}:data/best.csv"))))[1:]}
        return B[h]
    I = list(csv.DictReader(open("data/improvements.csv"))); fam = {r["id"]: r for r in csv.DictReader(io.StringIO(show("beautiful-tesla-g27rjs", "data/bounds.csv")))}
    first = "6be7119"; cur = dict(bank(first)); hist = collections.defaultdict(list); bad = 0
    for k, p in cur.items(): hist[k].append(p)
    pairs = []
    for r in I:
        k, new = r["puzzle"], bank(r["commit"])[r["puzzle"]]; pairs.append((r, cur[k], new)); cur[k] = new; hist[k].append(new)
    V = {k: [set(values(S[k], p)) for p in ps] for k, ps in hist.items()}      # raises if a starting value is wrong
    print("programs replayed:", sum(map(len, V.values())))
    N = {k: int(fam[k]["n"]) for k in V}; low = [k for k, v in V.items() if len(set.intersection(*v) | set(S[k])) < N[k]]
    print("puzzles whose programs share fewer values than there are targets (must be 0):", len(low))
    def sinks(k, p):
        v = values(S[k], p); R = list(S[k]) + [None] * 48; used = set()
        for (op, i, j, d), x in zip(p, v): used |= {R[i], R[j]}; R[d] = x
        return set(v) - used
    T = {k: set().union(*(sinks(k, p) for p in ps)) & set.intersection(*V[k]) for k, ps in hist.items()}
    def helpers(k, p): return set(values(S[k], p)) - set(S[k])             # with targets; keep() takes them out by count
    def keep(k, a, b): return (len(a & b) - N[k]) / max(1, len(b) - N[k])
    rows = []
    for r, a, b in pairs:
        k = r["puzzle"]; ha, hb = helpers(k, a), helpers(k, b); sa, sb = ha - T[k], hb - T[k]
        band = lambda h, lo, hi: {v for v in h if lo <= v.bit_length() < hi}
        sh = lambda lo, hi: round(len(band(sa & sb, lo, hi)) / len(band(sb, lo, hi)), 3) if band(sb, lo, hi) else ""
        rows.append(dict(puzzle=k, commit=r["commit"], family=r["family"], source=r["source"], method=r["method"], group=r["group"], before=r["before"], after=r["after"], saved=int(r["saved"]), helpers_new=len(hb) - N[k], kept=round(keep(k, ha, hb), 3),
            values_added=len(hb - ha), values_dropped=len(ha - hb), kept_small_lt16bit=sh(0, 16)))
    w = csv.DictWriter(open("data/improvement_anatomy.csv", "w", newline=""), list(rows[0]), lineterminator="\n"); w.writeheader(); w.writerows(rows)
    def line(name, q):
        if q: print(f"  {name:34s} n {len(q):3d}  kept median {med([x['kept'] for x in q])}  <20% {sum(x['kept'] < .2 for x in q):3d}  20-80% {sum(.2 <= x['kept'] < .8 for x in q):3d}  >=80% {sum(x['kept'] >= .8 for x in q):3d} | small {med([x['kept_small_lt16bit'] for x in q if x['kept_small_lt16bit'] != ''])} | added {med([x['values_added'] for x in q])}")
    for src in ("own", "public"):
        for s, q in (("1", lambda d: d == 1), ("2", lambda d: d == 2), ("3", lambda d: d == 3), ("4+", lambda d: d >= 4)): line(f"{src} step {s}", [x for x in rows if x["source"][:3] == src[:3] and q(x["saved"])])
    for m in sorted({x["method"] for x in rows if x["source"] == "own"}): line(m[:34], [x for x in rows if x["method"] == m])
    for f in ("independent", "mixed", "structured"): line("own " + f, [x for x in rows if x["source"] == "own" and x["family"] == f]); line("public " + f, [x for x in rows if x["source"] != "own" and x["family"] == f])
    print("steps of 3 or more:"); [print("  ", x["puzzle"][-4:], x["before"], ">", x["after"], x["source"][:6], x["group"] or x["method"][:20], "kept", x["kept"], "added", x["values_added"], "small kept", x["kept_small_lt16bit"]) for x in rows if x["saved"] >= 3]
    # runs that did not win: brave-euler keeps every end program
    print("hot runs of brave-euler, end program against start (kept share):"); E = collections.defaultdict(list); ends = {}
    C = sorted((int(l.split()[1]), l.split()[0]) for l in git("log", "--remotes=origin/claude/*", "--full-history", "--format=%h %ct", "--", "data/best.csv").splitlines())
    known = {}                                                                 # length -> a bank program of that length
    for _, h in C:
        try:
            for k, p in bank(h).items(): known.setdefault((k, len(p)), p)
        except subprocess.CalledProcessError: pass
    for r in map(json.loads, show("brave-euler-9dkm67", "runs/popjobs.jsonl").splitlines()):
        k, p = r["k"], dag(r["out"]); s0 = known.get((k, r["start"]))
        if len(p) < 60: continue                                               # one end program was stored truncated
        try: h = helpers(k, p)
        except ValueError: continue
        ends[k, r["seed"]] = (h, len(p), r["start"])
        if s0 is None or len(p) == r["start"] and helpers(k, s0) == h: E[r["secs"], "returned the start program"].append((1.0, 0)); continue
        E[r["secs"], "won" if len(p) < r["start"] else "tie or longer"].append((keep(k, helpers(k, s0), h), len(p) - r["start"]))
    for q, v in sorted(E.items(), key=str): print("  ", q, "n", len(v), "kept median", med([x for x, _ in v]), "min", round(min(x for x, _ in v), 2), "max", round(max(x for x, _ in v), 2))
    # several steps on one puzzle: same family of solutions?
    ch = collections.defaultdict(list)
    for x, (r, a, b) in zip(rows, pairs): ch[x["puzzle"]].append((x, a, b))
    con = [(k, len(v), int(v[0][0]["before"]) - int(v[-1][0]["after"]), round(keep(k, helpers(k, v[0][1]), helpers(k, v[-1][2])), 2), [(x["saved"], x["kept"], x["source"][:3]) for x, _, _ in v]) for k, v in ch.items() if len(v) >= 3]
    print("puzzles with 3+ steps (steps, total saved, first->last kept, per step (saved, kept, source)):"); [print("  ", *c) for c in sorted(con, key=lambda c: -c[2])]
    two = [(int(v[0][0]["before"]) - int(v[-1][0]["after"]), keep(k, helpers(k, v[0][1]), helpers(k, v[-1][2]))) for k, v in ch.items()]
    for lo, hi in ((1, 1), (2, 2), (3, 3), (4, 5), (6, 99)): q = [x for d, x in two if lo <= d <= hi]; print(f"  total saved since 21 Dec {lo}-{hi}: {len(q)} puzzles, helpers of 21 Dec still there: median {med(q)}, <20%: {sum(x < .2 for x in q)}")
if __name__ == "__main__": main()
