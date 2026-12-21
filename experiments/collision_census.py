"""Exp 14: collision census. For a field F (values in registers) and each target t, the backward cloud
    C(t) = { w : t is finished from F + w with <= 2 private ops }:
        t = w o e        with e in F (1 op) or e one op from F (2 ops)
        t = (w o e1) o e2 with e1, e2 in F       (2 ops)
Values w lying in the clouds of k >= 2 targets are aimed shared values. For the best candidates we get the
exact cost to build w from F and the exact distance of every target from F (bin/mitm, <= K ops), so each
candidate gets: per-target cost = (cost(w) + sum of private ops) / k, and the drop in the distance profile.
Fields: 'ref' = live registers after W instructions of the best program (sanity: are its later scaffold
values found as collisions?), 'free' = starts + every value one op from the starts (no reference).
usage: python experiments/collision_census.py N_PUZZLES [W] [K]
"""
import csv, sys, subprocess, collections
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, apply_op
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pool_depth import pool_at

P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
FAM = {r['id']: r['fam'] for r in csv.DictReader(open('data/raw/santa-2026-dag-lns-programs/families.csv'))}


def inv(t, a, lim):
    """all b with a o b = t or b o a = t"""
    out = []
    if t > a: out.append(t - a)
    if t + a <= lim: out.append(t + a)
    if a > t: out.append(a - t)
    if t % a == 0: out.append(t // a)
    if t * a <= lim: out.append(t * a)
    if a % t == 0: out.append(a // t)
    return out


def one_op(F, lim):
    out = {}
    for a in F:
        for b in F:
            for op in '+-*/':
                try: v = apply_op(op, a, b)
                except Exception: continue
                if v is not None and 1 <= v <= lim and v not in F: out.setdefault(v, (op, a, b))
    return out


def mitm(F, lim, vals, K):
    if not vals: return {}
    line = f"J {lim} {len(F)} {' '.join(map(str, F))} {len(vals)} {' '.join(map(str, vals))} {K}\n"
    out = subprocess.run(['bin/mitm'], input=line, capture_output=True, text=True).stdout.split('\n')
    return {int(l.split()[1]): int(l.split()[2]) for l in out if l.startswith('T ')}


def census(F, p, targets, K, topn=400):
    lim = p.limit; F = list(dict.fromkeys(F)); Fs = set(F); E1 = one_op(Fs, lim)
    cloud = collections.defaultdict(dict)  # w -> {t: private ops}
    def add(w, t, c):
        if 1 <= w <= lim and w not in Fs and w != t:
            d = cloud[w]
            if c < d.get(t, 9): d[t] = c
    for t in targets:
        for e in F:
            for w in inv(t, e, lim): add(w, t, 1)
        for e in E1:
            for w in inv(t, e, lim): add(w, t, 2)
        for e2 in F:
            for u in inv(t, e2, lim):
                if u in Fs: continue
                for e1 in F:
                    for w in inv(u, e1, lim): add(w, t, 2)
    multi = {w: d for w, d in cloud.items() if len(d) >= 2}
    mult = collections.Counter(min(len(d), 6) for d in multi.values())
    # candidates: highest multiplicity, then lowest private sum
    cand = sorted(multi, key=lambda w: (-len(multi[w]), sum(multi[w].values())))[:topn]
    dist = mitm(F, lim, list(targets), K)
    cw = mitm(F, lim, cand, K)
    rows = []
    for w in cand:
        d = multi[w]; k = len(d); cost = cw[w]
        gain = sum(max(0, dist[t] - c) for t, c in d.items())  # drop in distance profile (dist capped at K+1)
        rows.append((w, k, cost, sum(d.values()), (cost + sum(d.values())) / k, gain - cost))
    return dict(cloud=len(cloud), multi=len(multi), mult=mult, dist=collections.Counter(dist.values()), rows=rows, multi_set=multi)


def job(args):
    k, W, K = args; p = P[k]; prog = B[k]
    F, made = pool_at(p, prog, W, 45)
    rest = [t for t in dict.fromkeys(p.targets) if t not in made]
    # later scaffold values of the reference that serve >= 2 remaining targets (sanity check)
    regs = list(p.starts) + [None] * (p.registers - len(p.starts)); later = []
    for s, (op, i, j, d) in enumerate(prog):
        regs[d] = apply_op(op, regs[i], regs[j])
        if s >= W: later.append(regs[d])
    R = census(F, p, rest, K)
    found = sum(1 for v in set(later) if v in R['multi_set'] and v not in set(p.targets))
    S0 = list(p.starts); free = list(dict.fromkeys(S0 + list(one_op(set(S0), p.limit))))[:45]
    Rf = census(free, p, list(dict.fromkeys(t for t in p.targets if t not in free)), K)
    for r in (R, Rf): del r['multi_set']
    return k, len(prog), W, len(rest), len(set(later)), found, R, Rf, len(free)


def main():
    n = int(sys.argv[1]); W = int(sys.argv[2]) if len(sys.argv) > 2 else 40; K = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    ids = [k for k in sorted(P) if FAM.get(k) == 'independent' and len(P[k].targets) >= 28]
    ids = ids[::max(1, len(ids) // n)][:n]
    with Pool(4) as pool: res = pool.map(job, [(k, W, K) for k in ids])
    for label, idx in (('ref field (W=%d)' % W, 6), ('free field (starts + 1 op)', 7)):
        print(f"\n== {label}")
        mult = collections.Counter(); dist = collections.Counter(); best = []; nt = 0
        for r in res:
            R = r[idx]; mult.update(R['mult']); dist.update(R['dist']); nt += sum(R['dist'].values())
            rows = sorted(R['rows'], key=lambda x: x[4])
            best.append((r[0], rows[0][4] if rows else None, sum(1 for x in rows if x[4] < 5.5), max((x[5] for x in rows), default=0)))
        print(f"  targets {nt}; distance from field (K={K}, {K + 1}=more): {sorted(dist.items())}")
        print(f"  values in >= k clouds (summed over puzzles): {sorted(mult.items())}  (6 = 6+)")
        pts = sorted(b[1] for b in best if b[1] is not None)
        print(f"  puzzles with any candidate {len(pts)}/{len(best)}; best per-target cost (cost(w)+private)/k: {[round(x, 2) for x in pts]}; "
              f"candidates under 5.5: {sum(b[2] for b in best)}; best profile gains: {sorted(b[3] for b in best)}")
        if idx == 6:
            print(f"  reference: remaining per-target cost (L-W)/rest median {sorted((r[1] - r[2]) / r[3] for r in res)[len(res) // 2]:.2f}; "
                  f"later reference values that are census collisions: {sum(r[5] for r in res)} of {sum(r[4] for r in res)}")
        for r in res[:6]:
            rows = sorted(r[idx]['rows'], key=lambda x: x[4])[:3]
            print(f"   {r[0]} " + "; ".join(f"w={w} k={kk} cost={c} priv={ps} per={pt:.2f} gain={g}" for w, kk, c, ps, pt, g in rows))


if __name__ == '__main__':
    main()
