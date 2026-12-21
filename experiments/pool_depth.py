"""Exp 12: generic pool + deep exact completion. Take the live registers after the first W instructions of the
best program (capped at CAP values, dropping those used farthest in the future), then ask bin/mitm for the exact
minimum number of ops (tree expressions, <= K) that build each not-yet-produced target from that fixed pool.
Estimated program = W + sum of per-target minima (targets with no expression <= K count as K+1, optimistic).
Every returned expression is re-checked here (operands available, results in range, final value = target).
usage: python experiments/pool_depth.py N_PUZZLES W1,W2,.. [K] [CAP]
"""
import csv, sys, subprocess, collections
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, apply_op

P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
FAM = {r['id']: r['fam'] for r in csv.DictReader(open('data/raw/santa-2026-dag-lns-programs/families.csv'))}


def pool_at(p, prog, W, cap):
    regs = list(p.starts) + [None] * (p.registers - len(p.starts)); made = set(p.starts)
    for op, i, j, d in prog[:W]:
        regs[d] = apply_op(op, regs[i], regs[j]); made.add(regs[d])
    live = [v for v in dict.fromkeys(regs) if v is not None]
    nxt = {}
    for s, (op, i, j, d) in enumerate(prog[W:]):
        pass
    # next use of each live value in the remaining program (by value)
    regs2 = list(regs); nu = {}
    for s, (op, i, j, d) in enumerate(prog[W:]):
        for v in (regs2[i], regs2[j]): nu.setdefault(v, s)
        regs2[d] = apply_op(op, regs2[i], regs2[j])
    live.sort(key=lambda v: nu.get(v, 10**9))
    return live[:cap], made


def check(pool, lim, t, steps):
    have = set(pool)
    for op, a, b, r in steps:
        if a not in have or b not in have: return False
        try:
            if apply_op(op, a, b) != r or not 1 <= r <= lim: return False
        except Exception: return False
        have.add(r)
    return t in have


def job(args):
    k, W, K, cap = args; p = P[k]; prog = B[k]
    pool, made = pool_at(p, prog, W, cap)
    rest = [t for t in dict.fromkeys(p.targets) if t not in made]
    line = f"J {p.limit} {len(pool)} {' '.join(map(str, pool))} {len(rest)} {' '.join(map(str, rest))} {K}\n"
    out = subprocess.run(['bin/mitm'], input=line, capture_output=True, text=True).stdout.split('\n')
    ks = []
    for ln in out:
        if not ln.startswith('T '): continue
        f = ln.split(); t, kk = int(f[1]), int(f[2]); st = [(f[i], int(f[i + 1]), int(f[i + 2]), int(f[i + 3])) for i in range(3, len(f), 4)]
        if kk <= K: assert len(st) == kk and check(pool, p.limit, t, st), (k, t, kk)
        ks.append(kk)
    return k, W, len(prog), len(pool), len(rest), ks


def main():
    n = int(sys.argv[1]); Ws = [int(x) for x in sys.argv[2].split(',')]
    K = int(sys.argv[3]) if len(sys.argv) > 3 else 5; cap = int(sys.argv[4]) if len(sys.argv) > 4 else 45
    ids = [k for k in sorted(P) if FAM.get(k) == 'independent' and len(P[k].targets) >= 28]
    ids = ids[::max(1, len(ids) // n)][:n]
    with Pool(4) as pool: R = pool.map(job, [(k, W, K, cap) for k in ids for W in Ws])
    for W in Ws:
        rs = [r for r in R if r[1] == W]; L = sum(r[2] for r in rs); est = sum(W + sum(r[5]) for r in rs)
        hist = collections.Counter(x for r in rs for x in r[5])
        nt = sum(r[4] for r in rs)
        print(f"W={W:3d}: puzzles {len(rs)}  best total {L}  estimate {est} ({est - L:+d}, {(est - L) / L:+.1%})  "
              f"remaining targets {nt}  mean ops {sum(x for r in rs for x in r[5]) / nt:.2f}  hist {sorted(hist.items())}")
        for r in rs: print(f"   {r[0]} L={r[2]} pool={r[3]} rest={r[4]} est={W + sum(r[5])}")


if __name__ == '__main__':
    main()
