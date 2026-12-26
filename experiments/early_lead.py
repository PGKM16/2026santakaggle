"""Does an early lead in a growth run carry through? Within puzzle and arm: slope and correlation of the final length on the best length at each stage. argv: fair logs"""
import re, sys, statistics as st; from collections import defaultdict
G = defaultdict(list)
for f in sys.argv[1:]:
    for l in open(f):
        a, _, e = l.partition('|'); a = a.split()
        if len(a) < 5 or a[4] == 'None' or 'per run' not in e or a[0] in ('base', 'compact', 'grow1', 'one'): continue
        S = {int(n): min(map(int, x.split(', '))) for n, x in re.findall(r'(\d+):\[([\d, ]+)\]', e)}
        if S: G[f, a[1], a[0]].append((S, int(a[4])))
D = defaultdict(list); N = defaultdict(list)
P = defaultdict(list)
for (f, k, m), v in G.items(): P[k, m in ('q2', 'g2f'), m].extend(v)
for key, v in P.items():
    n0 = min(min(S) for S, _ in v)
    for d in sorted({n for S, _ in v for n in S}):
        x = [(S[d], F) for S, F in v if d in S]
        if len(x) >= 2: mx, mf = st.mean(a for a, _ in x), st.mean(b for _, b in x); D[(d - n0)].extend((a - mx, b - mf) for a, b in x); N[d - n0].append(len(x) - 1)
for d in sorted(D):
    v = D[d]; sx = sum(a * a for a, _ in v); sf = sum(b * b for _, b in v); c = sum(a * b for a, b in v); n = sum(N[d])
    if n >= 8 and sx and sf: print(f'+{d} targets: runs {len(v)} (free {n}), sd here {(sx / n) ** .5:.2f}, sd final {(sf / n) ** .5:.2f}, r {c / (sx * sf) ** .5:.2f}, slope {c / sx:.2f}')
