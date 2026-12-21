"""Exp 21b: why are early scaffold values invisible to a one-value score? For every early (first third) shared
value v that is a direct operand of a target's final op t = v op X, record when the partner X is built, X's
fanout, the op, and the bit sizes. Same 12 puzzles as experiments/scaffold_rank.py."""
import sys, collections, statistics, random
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scaffold_rank import P, B, FAM
from santa.core import apply_op

ids = []
for fam in ('independent', 'mixed', 'shared'):
    f = [k for k in sorted(P) if FAM[k] == fam and len(P[k].targets) >= 28]; ids += random.Random(7).sample(f, 4)
st = collections.defaultdict(list)
for k in ids:
    p = P[k]; prog = B[k]; L = len(prog); T = set(p.targets)
    regs = list(p.starts) + [None] * (p.registers - len(p.starts)); born = {v: -1 for v in p.starts}; ins = []
    for s, (op, i, j, d) in enumerate(prog):
        a, b = regs[i], regs[j]; v = apply_op(op, a, b); ins.append((op, a, b, v)); born.setdefault(v, s); regs[d] = v
    fan = collections.Counter(x for op, a, b, v in ins for x in (a, b))
    first_t = min(s for s, (op, a, b, v) in enumerate(ins) if v in T)
    for s, (op, a, b, t) in enumerate(ins):
        if t not in T: continue
        for v, X in ((a, b), (b, a)):
            if v in T or fan[v] < 2 or born[v] < 0 or born[v] >= L / 3: continue
            fam = FAM[k]
            st[fam].append((born[X] - born[v], fan[X], op, X.bit_length(), v.bit_length(), t.bit_length(), born[X] < 0, s - born[v]))
    st['_first'].append(first_t / L)
print(f"first target at {100 * statistics.mean(st.pop('_first')):.0f}% of the program on average")
for fam, rs in st.items():
    later = [r for r in rs if r[0] > 0]
    print(f"{fam:12s} n={len(rs):4d}  partner built later {len(later) / len(rs):.2f} (median {statistics.median([r[0] for r in later]) if later else 0:.0f} steps later)"
          f"  partner shared {sum(r[1] >= 2 for r in rs) / len(rs):.2f}  partner is a start {sum(r[6] for r in rs) / len(rs):.2f}"
          f"  target made {statistics.median(r[7] for r in rs):.0f} steps after v")
    print(f"{'':12s} ops {dict(collections.Counter(r[2] for r in rs))}  bits median: v {statistics.median(r[4] for r in rs):.0f}"
          f"  partner {statistics.median(r[3] for r in rs):.0f}  target {statistics.median(r[5] for r in rs):.0f}")
