"""Exp 18: hidden multiplicative structure. bin/hidden factors t - r for every target and offset |r| <= W and
collects divisors d that divide (t - r) for >= 3 targets with distinct quotients q >= QMIN. Each candidate gets a
surprise score -log10 P(Poisson(lambda) >= support), lambda = n_targets * (2W+1)/d. A per-puzzle null threshold is
the max surprise over NULLS replicates with random targets of the same sizes. Reports significant candidates and
whether the best program already contains d (or d * q for its supporters).
usage: python experiments/hidden_census.py PER_FAMILY [W] [NULLS]
"""
import sys, csv, math, random, subprocess
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, needed_recipes, recipes_of

P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
FAM = {r['id']: r['fam'] for r in csv.DictReader(open('data/raw/santa-2026-dag-lns-programs/families.csv'))}
DMIN, QMIN = 100000, 100


def cands(T, lim, W):
    out = subprocess.run(['bin/hidden', str(W), str(DMIN), str(lim), '3'], input=f"x {len(T)} {' '.join(map(str, T))}\n",
                         capture_output=True, text=True).stdout
    res = []
    for ln in out.split('\n'):
        if not ln.startswith('H '): continue
        f = ln.split(); d = int(f[2]); byq = {}
        for x in f[4:]:
            t, r, q = map(int, x.split(':'))
            if q >= QMIN: byq.setdefault(q, (t, r, q))
        sup = len(byq)
        if sup < 3: continue
        lam = len(T) * min(1, (2 * W + 1) / d)
        pv = 1 - sum(math.exp(-lam) * lam ** i / math.factorial(i) for i in range(sup))
        res.append((-math.log10(max(pv, 1e-300)), d, list(byq.values())))
    return res


def job(args):
    k, W, nulls = args; p = P[k]; T = sorted(set(p.targets) - set(p.starts))
    real = cands(T, p.limit, W)
    rng = random.Random(hash(k) & 0xffff); thr = 0
    for _ in range(nulls):
        R = sorted(rng.randrange(t // 2, t) | 1 for t in T)
        thr = max([thr] + [c[0] for c in cands(R, p.limit, W)])
    dag = set(needed_recipes(p, recipes_of(p, B[k]))) | set(p.starts)
    sig = [c for c in real if c[0] > thr]
    # collapse divisor families: keep the largest d per group of supporters
    groups = {}
    for s, d, sup in sig:
        key = frozenset(t for t, r, q in sup)
        if key not in groups or d > groups[key][1]: groups[key] = (s, d, sup)
    rows = []
    for s, d, sup in groups.values():
        used = d in dag or any((t - r) in dag for t, r, q in sup)
        rows.append((round(s, 1), d, len(sup), used))
    return k, FAM[k], len(T), round(thr, 1), max([c[0] for c in real], default=0), rows


def main():
    n = int(sys.argv[1]); W = int(sys.argv[2]) if len(sys.argv) > 2 else 3000; nulls = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    ids = []
    for fam in ('independent', 'mixed', 'shared', 'multiplicative'):
        f = [k for k in sorted(P) if FAM[k] == fam and len(P[k].targets) >= 28]; ids += f[::max(1, len(f) // n)][:n]
    with Pool(4) as pool:
        for k, fam, nt, thr, top, rows in pool.imap_unordered(job, [(k, W, nulls) for k in ids]):
            new = [r for r in rows if not r[3]]
            print(f"{k} {fam:14s} nT={nt} null-thr {thr:5.1f} top {top:5.1f}  significant groups {len(rows)}, not in best program {len(new)}: "
                  + ", ".join(f"d={d} sup={s} ({sc})" for sc, d, s, u in sorted(new, reverse=True)[:4]), flush=True)


if __name__ == '__main__':
    main()
