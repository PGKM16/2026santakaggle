"""Exp 22: is the early dictionary generic or tuned to the targets?
Dictionary = every value a best program builds before its first target. Exact min cost (bin/mitm, depth <= K;
K+1 = farther) of each target from starts + dictionary, in three arms:
  real      original dictionary, real targets
  rand-tgt  original dictionary, random targets of the same bit lengths (is the dictionary close to *these* targets?)
  rand-dic  random size-matched dictionary (same length, each value a random one-op value over the growing pool with
            the original value's bit length +-1), real targets (does any dictionary of these sizes do?)
(The slower variant, a full joint-decoding rebuild per arm, is experiments/dict_swap.py.)
usage: python experiments/dict_tuned.py [N_PER_FAMILY] [REPS] [K]
"""
import sys, csv, random, subprocess, statistics, collections
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dict_swap import P, B, prefix_of, random_prefix

FAM = {r['id']: r['fam'] for r in csv.DictReader(open('data/raw/santa-2026-dag-lns-programs/families.csv'))}


def costs(p, dic, targets, K):
    pool = list(dict.fromkeys(list(p.starts) + dic))
    line = f"J {p.limit} {len(pool)} {' '.join(map(str, pool))} {len(targets)} {' '.join(map(str, targets))} {K}\n"
    out = subprocess.run(['bin/mitm'], input=line, capture_output=True, text=True).stdout
    return [int(l.split()[2]) for l in out.split('\n') if l.startswith('T ')]


def job(args):
    k, reps, K = args
    p = P[k]; W, pre = prefix_of(p, B[k]); dic = [v for v, _ in pre]
    T = [t for t in dict.fromkeys(p.targets) if t not in p.starts]
    res = {'real': [costs(p, dic, T, K)]}
    rng = random.Random(1)
    res['rand-tgt'] = []
    for r in range(reps):
        RT = []
        for t in T:
            b = t.bit_length()
            while True:
                x = rng.randrange(1 << (b - 1), 1 << b)
                if x <= p.limit: break
            RT.append(x)
        res['rand-tgt'].append(costs(p, dic, RT, K))
    res['rand-dic'] = [costs(p, [v for v, _ in random_prefix(p, pre, random.Random(100 + r))], T, K) for r in range(reps)]
    return k, len(B[k]), W, res


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4; reps = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    K = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    ids = []
    for fam in ('independent', 'mixed', 'shared'):
        f = [k for k in sorted(P) if FAM[k] == fam and len(P[k].targets) >= 28]; ids += random.Random(7).sample(f, n)
    agg = collections.defaultdict(lambda: collections.defaultdict(list))
    print(f"mean exact cost per target from starts + dictionary (cost {K + 1} = more than {K}); reached = share within {K}")
    with Pool(3) as pool:
        for k, L, W, res in pool.imap_unordered(job, [(k, reps, K) for k in ids]):
            line = f"{k} {FAM[k]:12s} L={L:3d} W={W:2d}"
            for arm in ('real', 'rand-tgt', 'rand-dic'):
                cs = [c for rep in res[arm] for c in rep]
                line += f" | {arm} {statistics.mean(cs):4.2f} reached {sum(c <= K for c in cs) / len(cs):.2f}"
                agg[FAM[k]][arm] += cs
            print(line, flush=True)
    print("\nby family: mean cost, share reached, cost histogram")
    for fam, d in agg.items():
        for arm in ('real', 'rand-tgt', 'rand-dic'):
            cs = d[arm]; h = collections.Counter(cs)
            print(f"  {fam:12s} {arm:8s} {statistics.mean(cs):4.2f}  {sum(c <= K for c in cs) / len(cs):.2f}  "
                  + ' '.join(f"{c}:{h[c]}" for c in sorted(h)))


if __name__ == '__main__':
    main()
