"""Exp 21: can an exact multi-target distance score recognise the scaffold values the best programs chose?
Replay each best program; at every non-target step take the real register contents as the pool and the open
targets, and rank the value the program actually computed among a random sample of all one-op alternatives
(bin/rank: benefit = drop in exact distance to the open targets when the value is an operand of a target's
final op or one level below). Percentile 50 = the score is blind; near 100 = a constructive search can see it.
usage: python experiments/scaffold_rank.py [N_PER_FAMILY] [SAMPLE] [MAX_STEPS]
"""
import sys, csv, random, subprocess, collections, statistics
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, apply_op

P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
FAM = {r['id']: r['fam'] for r in csv.DictReader(open('data/raw/santa-2026-dag-lns-programs/families.csv'))}


def steps_of(p, prog):
    """yield (step, pool, open targets, value, fanout) for each non-target instruction"""
    regs = list(p.starts) + [None] * (p.registers - len(p.starts))
    vals, ops = [], []
    for op, i, j, d in prog:
        v = apply_op(op, regs[i], regs[j]); ops.append((regs[i], regs[j])); regs[d] = v; vals.append(v)
    use = collections.Counter(x for a, b in ops for x in (a, b))
    T = set(p.targets); regs = list(p.starts) + [None] * (p.registers - len(p.starts)); made = set(p.starts)
    for s, (op, i, j, d) in enumerate(prog):
        v = vals[s]
        if v not in T:
            pool = sorted({r for r in regs if r is not None})
            yield s, pool, [t for t in dict.fromkeys(p.targets) if t not in made], v, use[v]
        regs[d] = v; made.add(v)


def heights(p, prog):
    """value -> fewest edges from the value up to a target that (transitively) uses it"""
    regs = list(p.starts) + [None] * (p.registers - len(p.starts)); users = collections.defaultdict(set)
    for op, i, j, d in prog:
        a, b = regs[i], regs[j]; v = apply_op(op, a, b); users[a].add(v); users[b].add(v); regs[d] = v
    T = set(p.targets); H = {}
    def h(v, seen=()):
        if v in H: return H[v]
        if v in T: H[v] = 0; return 0
        best = 99
        for u in users[v]:
            if u not in seen: best = min(best, 1 + h(u, seen + (v,)))
        H[v] = best; return best
    sys.setrecursionlimit(10000)
    for v in list(users): h(v)
    return H


def job(args):
    k, ns, maxs = args
    p = P[k]; rows = list(steps_of(p, B[k])); H = heights(p, B[k])
    if len(rows) > maxs: rows = [rows[i * len(rows) // maxs] for i in range(maxs)]
    inp = ''.join(f"R {p.limit} {len(pool)} {' '.join(map(str, pool))} {len(ot)} {' '.join(map(str, ot))} {v} {ns} {s}\n"
                  for s, pool, ot, v, fo in rows)
    out = subprocess.run(['bin/rank'], input=inp, capture_output=True, text=True).stdout.split('\n')
    res = []
    for (s, pool, ot, v, fo), ln in zip(rows, out):
        f = ln.split(); cb, ch = float(f[1]), float(f[2]); nvis = int(f[5]); samp = [tuple(map(float, x.split(':'))) for x in f[6:]]
        def pct(c, xs): return 100 * (sum(x < c for x in xs) + 0.5 * sum(x == c for x in xs)) / len(xs)
        res.append((s, len(B[k]), fo, cb, ch, pct(cb, [b for b, h in samp]), pct(ch, [h for b, h in samp]),
                    sum(b > 0 for b, h in samp) / len(samp), H.get(v, 99), nvis, len(ot)))
    return k, res


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3; ns = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    maxs = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    ids = []
    for fam in ('independent', 'mixed', 'shared'):
        f = [k for k in sorted(P) if FAM[k] == fam and len(P[k].targets) >= 28]; ids += random.Random(7).sample(f, n)
    allr = collections.defaultdict(list); allr_raw = {}
    with Pool(4) as pool:
        for k, res in pool.imap_unordered(job, [(k, ns, maxs) for k in ids]):
            allr_raw[k] = res
            sh = [r for r in res if r[2] >= 2]; pr = [r for r in res if r[2] < 2]
            def summ(rs, i): return f"{statistics.mean(r[i] for r in rs):5.1f}" if rs else '   - '
            print(f"{k} {FAM[k]:12s} L={len(B[k])} steps {len(res)}: shared n={len(sh)} pct ben {summ(sh, 5)} hc {summ(sh, 6)}"
                  f" | private n={len(pr)} pct ben {summ(pr, 5)} hc {summ(pr, 6)} | sample with ben>0 {summ(res, 7)}", flush=True)
            for r in res: allr[(FAM[k], 'shared' if r[2] >= 2 else 'private', 'early' if r[0] < r[1] / 3 else 'late')].append(r)
    import json; json.dump({k: v for k, v in allr_raw.items()}, open('runs/scaffold_rank.json', 'w'))
    print("\nearly shared values by height (levels below the nearest target): n, chosen ben>0, mean open targets within horizon")
    byh = collections.defaultdict(list)
    for key, rs in allr.items():
        if key[1] == 'shared' and key[2] == 'early':
            for r in rs: byh[min(r[8], 6)].append(r)
    for hh in sorted(byh):
        rs = byh[hh]; print(f"  height {hh}: n={len(rs):4d}  chosen ben>0 {sum(r[3] > 0 for r in rs) / len(rs):.2f}  visible targets {statistics.mean(r[9] for r in rs):4.1f} of {statistics.mean(r[10] for r in rs):4.1f}")
    print("\nfamily / kind / phase: n, mean percentile (ben, hc), share of chosen values with ben > 0, top-5% hits")
    for key in sorted(allr):
        rs = allr[key]
        print(f"  {'/'.join(key):30s} n={len(rs):4d}  pct {statistics.mean(r[5] for r in rs):5.1f} {statistics.mean(r[6] for r in rs):5.1f}"
              f"  chosen ben>0 {sum(r[3] > 0 for r in rs) / len(rs):.2f}  top5% {sum(r[6] >= 95 for r in rs) / len(rs):.2f}")


if __name__ == '__main__':
    main()
