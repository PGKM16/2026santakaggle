"""Can parts of two programs of one puzzle be mixed, and do short programs look different? No search, existing end programs only.
python3 experiments/meta_rigid.py STARTS"""
import bisect, collections as c, csv, io, itertools, json, random, statistics as st, sys
sys.path.insert(0, "experiments"); import meta_anatomy as A
S, _ = A.load_starts(sys.argv[1]); show = A.show; random.seed(1)
N = {r["id"]: int(r["n"]) for r in csv.DictReader(io.StringIO(show("beautiful-tesla-g27rjs", "data/bounds.csv")))}
E = c.defaultdict(list)
for r in map(json.loads, show("brave-euler-9dkm67", "runs/popjobs.jsonl").splitlines()):
    v = set(A.values(S[r["k"]], A.dag(r["out"]))) | set(S[r["k"]])
    if len(v) > 60: E[r["k"]].append((len(v) - len(S[r["k"]]), v))
F = c.defaultdict(list)
for f in ("bench600_base", "m7b_seed12"):
    for r in map(json.loads, show("pensive-bohr-9tnqdc", f"data/{f}.jsonl").splitlines()):
        try: p = eval(r["p"]) if isinstance(r["p"], str) else r["p"]; v = set(A.values(S[r["k"]], p)) | set(S[r["k"]]); F[r["k"]].append((len(v) - len(S[r["k"]]), v))
        except (ValueError, TypeError, KeyError): pass
def ways(x, V):                              # number of recipes x = a op b with a, b in V
    n = 0
    for a in V:
        if a == x: continue
        if a < x and x - a in V and a <= x - a: n += 1
        if a > x and a - x in V and a - x != x: n += 1
        if x % a == 0 and x // a in V and a <= x // a and a > 1: n += 1
        if x * a in V and a > 1: n += 1
    return n
def test(D, name):
    own, for_, rnd = [], [], []
    for k, v in D.items():
        for (_, a), (_, b) in itertools.islice(itertools.combinations(v, 2), 6):
            big = [x for x in b - a if x.bit_length() >= 32]
            for x in random.sample(big, min(12, len(big))): own.append(ways(x, b - {x}) > 0); for_.append(ways(x, a) > 0); rnd.append(ways(x + random.randrange(-x // 8, x // 8), a) > 0)
    f = lambda q: f"{100 * sum(q) / len(q):.1f} %"
    print(f"{name}: large helpers of program B that program A lacks, n {len(own)}: buildable in one step from B {f(own)}, from A {f(for_)}; random numbers of that size from A {f(rnd)}")
test(E, "end programs of long hot runs"); test(F, "end programs of 600 s runs from rough starts")
x = []                                       # spare recipes per value against length, within one puzzle
for k, v in list(F.items()):
    if len(v) < 3: continue
    L = [n for n, _ in v]; T = [sum(ways(y, V - {y}) for y in V) / len(V) for _, V in v]
    x += [(l - st.mean(L), t - st.mean(T)) for l, t in zip(L, T)]
print("recipes per value against length, within puzzles (600 s runs): correlation %.2f, n %d" % (st.correlation([a for a, _ in x], [b for _, b in x]), len(x)))
