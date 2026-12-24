"""Exp 28: joint repair (exact, several targets at once) as a move between slow-cooling segments.
jr(): pick k targets (a seed target + the targets whose cones overlap most with it, or random), remove them and every
value used only by them (F values), enumerate cheapest trees for each over the remaining pool (bin/jenum: <= 3 new values per
target, cost <= min + slack), CP-SAT picks one tree per target with the fewest distinct new values, schedule into 48 registers, referee.
Returns (program, new - F) or None."""
import sys, os, random, subprocess, time
from pathlib import Path
from ortools.sat.python import cp_model
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from santa.core import recipes_of, needed_recipes, replay
from santa.schedule import schedule

def enum(pool, lim, targets, cap, slack):
    line = f"{lim} {len(pool)} {' '.join(map(str, pool))} {len(targets)} {' '.join(map(str, targets))} {slack} {cap}\n"
    out = subprocess.run([str(ROOT / 'bin/jenum')], input=line, capture_output=True, text=True).stdout
    opts, cur = {}, None
    for ln in out.split('\n'):
        if ln.startswith('O '):
            cur = int(ln.split()[1]); opts[cur] = []
        elif ln.strip() and cur is not None:
            opts[cur].append([(int(f[0]), f[1], int(f[2]), int(f[3])) for f in (x.split() for x in ln.split(' ; '))])
    return opts

def select(opts, pool, secs=5):
    T = list(opts); m = cp_model.CpModel()
    uniq = {t: list({frozenset(v for v, *_ in o if v not in pool): o for o in opts[t]}.values()) for t in T}
    V = {v for t in T for o in uniq[t] for v, *_ in o if v not in pool}
    x = {v: m.NewBoolVar('') for v in V}; z = {}
    for t in T:
        z[t] = [m.NewBoolVar('') for _ in uniq[t]]; m.AddExactlyOne(z[t])
        for zi, o in zip(z[t], uniq[t]):
            for v, *_ in o:
                if v in x: m.AddImplication(zi, x[v])
    m.Minimize(sum(x.values()))
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = secs; s.parameters.num_workers = 1
    if s.Solve(m) not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
    ch = {}
    for t in T:
        o = next(o for zi, o in zip(z[t], uniq[t]) if s.Value(zi))
        for v, op, a, b in o:
            if v not in pool: ch.setdefault(v, (op, a, b))
    return ch

def jr(p, prog, k, rng, cap=60, slack=1, related=True):
    rec = needed_recipes(p, recipes_of(p, prog)); S = set(p.starts)
    users = {}
    for v, (_, a, b) in rec.items():
        for u in (a, b): users.setdefault(u, set()).add(v)
    T = [t for t in p.targets if t in rec and not users.get(t)]   # leaf targets only (a used target stays)
    if len(T) < k: return None
    cone = {}
    def cn(v):
        if v in S: return frozenset()
        if v not in cone: _, a, b = rec[v]; cone[v] = frozenset([v]) | cn(a) | cn(b)
        return cone[v]
    t0 = rng.choice(T)
    if related:
        others = sorted((t for t in T if t != t0), key=lambda t: (-len(cn(t) & cn(t0)) + rng.random()))
    else:
        others = rng.sample([t for t in T if t != t0], len(T) - 1)
    D = [t0] + others[:k - 1]
    Tset = set(p.targets)
    Rm = set(D)
    changed = True
    while changed:                                      # fixed point: values whose every user is removed
        changed = False
        for v in rec:
            if v in Rm or v in Tset: continue
            if users.get(v) and users[v] <= Rm: Rm.add(v); changed = True
    for t in D:                                         # a removed target must not feed a kept value
        if users.get(t, set()) - Rm: return None
    F = len(Rm)
    pool = sorted(S | (set(rec) - Rm))
    opts = enum(pool, p.limit, D, cap, slack)
    for t in D:                                         # the original cone (removed part) is always an option
        orig, st = [], [t]
        while st:
            v = st.pop()
            if v in Rm and v not in [x for x, *_ in orig]:
                op, a, b = rec[v]; orig.append((v, op, a, b)); st += [a, b]
        opts.setdefault(t, []).append(orig[::-1])
    ch = select(opts, set(pool))
    if ch is None: return None
    new = {v: r for v, r in rec.items() if v not in Rm}; new.update(ch)
    new = needed_recipes(p, new)
    g = schedule(p, new, tries=32, seed=rng.randrange(1 << 30))
    if g is None: return None
    replay(p, g)
    return g, len(g) - len(prog), F, set(new) != set(rec)

if __name__ == '__main__':      # quick probe: python3 experiments/joint_repair.py STARTS_CSV|best ID TRIES K
    import csv, json
    from santa.core import load_puzzles, read_submission
    csv.field_size_limit(1 << 30)
    P = load_puzzles(ROOT / 'data/puzzles.csv'); src, pid, n, kk = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    if src == 'best': g = read_submission(ROOT / 'data/best.csv')[pid]
    else: g = next(json.loads(r['program']) for r in csv.DictReader(open(src)) if r['id'] == pid)
    p = P[pid]; rng = random.Random(1); hist = {}
    t = time.time()
    for i in range(n):
        r = jr(p, g, kk, rng)
        d = 'fail' if r is None else (r[1], 'chg' if r[3] else 'same'); hist[d] = hist.get(d, 0) + 1
    print(pid, src[-10:], 'len', len(g), 'k', kk, 'deltas', sorted(hist.items(), key=str), f'{(time.time()-t)/n:.2f}s/try')
