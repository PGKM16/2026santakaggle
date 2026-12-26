"""Diagnosis on training puzzles: how many instructions of the best known program are needed for the first k targets (random order, mean of 200), against the stage lengths of growth runs.
argv: bank csv, growth logs"""
import re, sys, random, statistics as st; sys.path[:0] = ['.', 'experiments']
from santa.core import *; from exam import puzzle
B = read_submission(sys.argv[1]); G = {}
for f in sys.argv[2:]:
    for l in open(f):
        a = l.split()
        if len(a) > 4 and a[0] != 'base' and 'per run' in l: G.setdefault(a[1], []).append((a[0], a[4], {int(n): min(map(int, x.split(', '))) for n, x in re.findall(r' (\d+):\[([\d, ]+)\]', l)}))
r = random.Random(1)
for k, runs in sorted(G.items()):
    p = puzzle(k); prog = B.get('scored_' + k) or B.get(k); t = list(p.targets); v = values_of(p, prog); reg = {i: ('s', i) for i in range(p.registers)}; dep = []; at = {}
    for i, (op, a, b, d) in enumerate(prog): dep.append((reg.get(a), reg.get(b))); reg[d] = i; at.setdefault(v[i], i)
    cl = {}
    for x in t:
        S = set(); Q = [at[x]] if x in at else []
        while Q:
            i = Q.pop()
            if i in S: continue
            S.add(i); Q += [y for y in dep[i] if isinstance(y, int)]
        cl[x] = S
    from collections import Counter
    L = Counter(len(str(x)) for x in t).most_common(1)[0][0]; rnd = [x for x in t if len(str(x)) == L]; base = set().union(*[cl[x] for x in t if x not in rnd]) if len(rnd) < len(t) else set(); n0 = len(t) - len(rnd)
    cur = {}
    for _ in range(200):
        o = r.sample(rnd, len(rnd)); S = set(base); cur.setdefault(n0, []).append(len(S))
        for i, x in enumerate(o): S |= cl[x]; cur.setdefault(n0 + i + 1, []).append(len(S))
    c = Counter(i for x in t for i in cl[x]); own = [sum(c[i] == 1 for i in cl[x]) for x in rnd]
    print(f'{k} digits {L} targets {len(t)} ({len(rnd)} random) bank {len(prog)}: depth of a target {st.mean(len(cl[x]) for x in rnd):.0f} helpers, used by it alone {st.mean(own):.1f}, by over a third of targets {sum(n * 3 > len(t) for n in c.values())}')
    for name, fin, s in runs: print('  ', name, 'end', fin, '| targets:growth/best program', ' '.join(f'{n}:{s[n]}/{st.mean(cur[n]):.0f}' for n in sorted(s) if n in cur))
