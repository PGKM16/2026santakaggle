"""Exp 28: does joint decoding shorten annealer END states? (It never shortened best programs, exp 16.)
Reads the R blocks of runs/ends.txt (written by tools/campaign.py), decodes the tail after L-10, L-20, L-35 jointly and
compares the referee length with the end state and the bank. Decides whether a joint move inside the annealer can pay.
usage: python3 experiments/end_repair.py [N] [K] [CAP] [TAILS]
"""
import contextlib, io, re, sys, time
sys.argv, av = sys.argv[:1], sys.argv[1:]
import joint_decode as J
from joint_decode import P, B, replay

n = int(av[0]) if av else 20; K = av[1] if len(av) > 1 else "5"; cap = av[2] if len(av) > 2 else "200"
tails = [int(x) for x in (av[3] if len(av) > 3 else "10,20,35").split(",")]
ends, cur = [], None
for l in open("runs/ends.txt"):
    x = l.split()
    if x[0] == "R": cur = []; ends.append((x[1], cur))
    elif x[0] in "+-*/" and cur is not None: cur.append([x[0], *map(int, x[1:])])
    else: cur = None
tot = {}
for i, prog in ends[:n]:
    replay(P[i], prog); bank = len(B[i]); keep = B[i]; row = []
    for t in tails:
        B[i] = prog; f = io.StringIO(); sys.argv = ["x", i, str(len(prog) - t), K, cap]; t0 = time.time()
        with contextlib.redirect_stdout(f): J.main()
        m = re.search(r"\(([+-]\d+)\)", f.getvalue()); ok = re.search(r"referee length (\d+)", f.getvalue())
        d = int(m[1]) if m else None; row.append(f"{d:+d}{'' if d > 0 or ok else '?'}({time.time() - t0:.0f}s)")
        tot.setdefault(t, []).append(d)
    B[i] = keep
    print(f"{i} bank {bank} end {len(prog)} joint tail {tails}: {' '.join(row)}", flush=True)
for t, v in tot.items(): print(f"tail {t}: n {len(v)}, shorter {sum(x < 0 for x in v)}, equal {sum(x == 0 for x in v)}, longer {sum(x > 0 for x in v)}")
