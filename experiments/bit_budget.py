"""Exp 10: the bit budget. For every instruction of the best programs:
  capacity_k = log2(# distinct valid values any (op, i, j) over the filled registers could produce at step k)
  delivered  = Σ log2(T) over targets (information the program must encode)
Split by family, program size, register pressure, step position and instruction role (scaffold / private / target),
and chain vs fresh steps (operand produced by the previous instruction).
usage: python experiments/bit_budget.py [N_PUZZLES]
"""
import csv, math, sys, collections
from multiprocessing import Pool
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, needed_recipes, recipes_of, peak_registers, apply_op

P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
FAM = {r['id']: r['fam'] for r in csv.DictReader(open('data/raw/santa-2026-dag-lns-programs/families.csv'))}


def n_choices(vals, lim):
    a = np.array(vals, dtype=np.int64); A, Bm = np.meshgrid(a, a, indexing='ij'); A = A.ravel(); Bm = Bm.ravel()
    out = [A + Bm, A - Bm]
    fp = A.astype(np.float64) * Bm.astype(np.float64); m = fp <= lim * 1.0001
    pr = A[m] * Bm[m]; out.append(pr[(pr >= 1) & (pr <= lim)])
    nz = Bm != 0; dv = A[nz] // Bm[nz]; ok = (A[nz] % Bm[nz]) == 0; out.append(dv[ok])
    allv = np.concatenate(out); allv = allv[(allv >= 1) & (allv <= lim)]
    return len(np.unique(allv))


def analyse(k):
    p = P[k]; prog = B[k]; S = set(p.starts); T = set(p.targets) - S
    rec = needed_recipes(p, recipes_of(p, prog))
    serves = collections.Counter()
    for t in T:
        st, seen = [t], set()
        while st:
            v = st.pop()
            if v in seen or v in S: continue
            seen.add(v); _, a, b = rec[v]; st += [a, b]
        serves.update(seen)
    regs = list(p.starts) + [None] * (p.registers - len(p.starts))
    rows = []; prev = None
    for step, (op, i, j, d) in enumerate(prog):
        filled = [x for x in regs if x is not None]
        cap = math.log2(max(2, n_choices(sorted(set(filled)), p.limit)))
        a, b = regs[i], regs[j]; v = apply_op(op, a, b)
        role = 'target' if v in T else ('scaffold' if serves[v] >= 2 else 'private')
        chain = prev is not None and prev in (a, b)
        rows.append((step, cap, role, chain, len(set(filled))))
        regs[d] = v; prev = v
    return dict(id=k, fam=FAM.get(k, '?'), L=len(prog), peak=peak_registers(prog), delivered=sum(math.log2(t) for t in T),
                nT=len(T), rows=rows, fanout=[serves[v] for v in rec if serves[v] >= 2])


def main():
    ids = [k for k in sorted(P) if len(P[k].targets) >= 28]
    if len(sys.argv) > 1: ids = ids[::max(1, len(ids) // int(sys.argv[1]))]
    with Pool(4) as pool: R = pool.map(analyse, ids, chunksize=8)
    def summ(rs, label):
        L = sum(r['L'] for r in rs); cap = sum(c for r in rs for _, c, *_ in r['rows']); dl = sum(r['delivered'] for r in rs)
        print(f"  {label:26s} n={len(rs):4d} instr/target {L / sum(r['nT'] for r in rs):.2f}  delivered/instr {dl / L:5.2f}  capacity/instr {cap / L:5.2f}  utilisation {dl / cap:5.1%}")
    print("== by family"); [summ([r for r in R if r['fam'] == f], f) for f in sorted({r['fam'] for r in R})]
    print("== by length");
    for lo, hi in ((0, 120), (120, 150), (150, 180), (180, 210), (210, 999)): summ([r for r in R if lo <= r['L'] < hi], f"len {lo}-{hi}")
    print("== by register peak"); summ([r for r in R if r['peak'] < 46], "peak < 46"); summ([r for r in R if r['peak'] >= 46], "peak >= 46")
    print("== capacity by step position (mean bits; mean filled registers)")
    pos = collections.defaultdict(list); fil = collections.defaultdict(list)
    for r in R:
        for step, cap, role, chain, nf in r['rows']:
            b = min(step // 10, 12); pos[b].append(cap); fil[b].append(nf)
    print("  " + "  ".join(f"{b * 10}-:{np.mean(pos[b]):.1f}b/{np.mean(fil[b]):.0f}r" for b in sorted(pos)))
    print("== by role")
    role = collections.defaultdict(lambda: [0, 0.0, 0])
    for r in R:
        for step, cap, rl, chain, nf in r['rows']: role[rl][0] += 1; role[rl][1] += cap; role[rl][2] += chain
    tot = sum(v[0] for v in role.values())
    for rl, (n, c, ch) in role.items(): print(f"  {rl:9s} {n / tot:5.1%} of instructions, mean capacity {c / n:5.2f} bits, chain steps {ch / n:5.1%}")
    fo = collections.Counter(min(x, 10) for r in R for x in r['fanout'])
    print("== scaffold fan-out (targets served per scaffold value):", sorted(fo.items()))
    early = [sum(1 for s, *_ in r['rows'] if s < 20) and sum(c for s, c, *_ in r['rows'] if s < 20) / 20 for r in R]
    print(f"== first 20 instructions: mean capacity {np.mean(early):.2f} bits/instr")


if __name__ == '__main__':
    main()
