"""Structure of several programs of one puzzle against their length (study for the coordination session, 0411).
python3 -I fresh/feat0411.py BT_DIR PROGS.json   (PROGS.json: list of [label, program])
Features fixed before looking at results:
 F1 topfan  mean number of operand uses of the 5 most used helpers
 F2 once    share of helpers used exactly once
 F3 depth   mean depth of the targets (starts depth 0)
 F4 muldiv  share of * and / among the needed recipes
 F5 hsize   median log10 of the helper values
 F6 t2t     number of targets whose recipe uses another target
 F7 shared  mean number of helper values shared with each other program
Spearman rank correlation with length, two-sided permutation p (20000 shuffles); threshold p < 0.007."""
import sys, json, math, random, statistics as st
sys.path.insert(0, sys.argv[1])
from santa.core import load_puzzles, recipes_of, needed_recipes, replay
P = load_puzzles(sys.argv[1] + '/data/puzzles.csv')['scored_0411']; T = set(P.targets); S = set(P.starts)
rows = []
for lab, prog in json.load(open(sys.argv[2])):
    replay(P, prog); R = needed_recipes(P, recipes_of(P, prog)); H = [v for v in R if v not in T]
    use = {v: 0 for v in R}
    for op, a, b in R.values():
        for x in (a, b):
            if x in use: use[x] += 1
    d = {s: 0 for s in S}
    def dep(v):
        if v not in d: _, a, b = R[v]; d[v] = 1 + max(dep(a), dep(b))
        return d[v]
    sys.setrecursionlimit(10000)
    hu = sorted((use[h] for h in H), reverse=True)
    rows.append(dict(lab=lab, len=len(prog), H=set(H), topfan=st.mean(hu[:5]), once=sum(u == 1 for u in hu) / len(H),
                     depth=st.mean(dep(t) for t in T if t not in S), maxdepth=max(dep(t) for t in T if t not in S),
                     muldiv=sum(r[0] in '*/' for r in R.values()) / len(R), hsize=st.median(math.log10(h) for h in H),
                     t2t=sum(1 for t in T if t in R and (R[t][1] in T or R[t][2] in T))))
for r in rows: r['shared'] = st.mean(len(r['H'] & q['H']) for q in rows if q is not r)
F = ['topfan', 'once', 'depth', 'muldiv', 'hsize', 't2t', 'shared']
def rank(x):
    o = sorted(range(len(x)), key=lambda i: x[i]); r = [0.0] * len(x); i = 0
    while i < len(x):
        j = i
        while j + 1 < len(x) and x[o[j + 1]] == x[o[i]]: j += 1
        for k in range(i, j + 1): r[o[k]] = (i + j) / 2
        i = j + 1
    return r
def pear(a, b):
    ma, mb = st.mean(a), st.mean(b); c = sum((x - ma) * (y - mb) for x, y in zip(a, b))
    s = math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b)); return c / s if s else 0.0
print('%-14s %4s %4s' % ('program', 'len', 'help') + ''.join('%8s' % f for f in F + ['maxdepth']))
for r in sorted(rows, key=lambda r: r['len']):
    print('%-14s %4d %4d' % (r['lab'], r['len'], len(r['H'])) + ''.join('%8.3f' % r[f] for f in F + ['maxdepth']))
L = rank([r['len'] for r in rows]); rnd = random.Random(1)
print('\nSpearman with length, n=%d' % len(rows))
for f in F:
    x = rank([r[f] for r in rows]); rho = pear(L, x); y = x[:]; c = 0
    for _ in range(20000):
        rnd.shuffle(y); c += abs(pear(L, y)) >= abs(rho) - 1e-12
    print('%-8s rho %+.3f  p %.4f %s' % (f, rho, (c + 1) / 20001, '*' if (c + 1) / 20001 < 0.007 else ''))
