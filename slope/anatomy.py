"""Which targets cost most in the bank programs? A helper belongs to target t if every use of it ends in t before it reaches any other target; helpers reaching two or more targets are shared.
Only the shortest known programs of the branch data/best.csv.   python3 slope/anatomy.py"""
import collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from santa.core import load_puzzles, read_submission, replay
from slope import LONG, MID
P, B = load_puzzles('data/puzzles.csv'), read_submission('data/best.csv')
def look(k):
    p = P[k]; T = set(p.targets); replay(p, B[k]); reg = {i: (v, None) for i, v in enumerate(p.starts)}; N = []   # node = instruction number
    for n, (op, i, j, d) in enumerate(B[k]):
        a, b = reg[i], reg[j]; v = {'+': a[0] + b[0], '-': a[0] - b[0], '*': a[0] * b[0], '/': a[0] // max(1, b[0])}[op]; N.append((v, op, a[1], b[1])); reg[d] = (v, n)
    U = collections.defaultdict(set)
    for n, (v, op, a, b) in enumerate(N):
        for x in (a, b): x is None or U[x].add(n)
    first = {}; seen = set()
    isT = [False] * len(N)
    for n, x in enumerate(N): isT[n] = x[0] in T and x[0] not in seen; seen |= {x[0]} & T
    for n in range(len(N) - 1, -1, -1): first[n] = set().union(*[{u} if isT[u] else first[u] for u in U[n]]) if U[n] else set()
    own = collections.Counter(); shared = 0; reach = []
    for n in range(len(N)):
        if isT[n]: own[n] += 1
        elif len(first[n]) == 1: own[next(iter(first[n]))] += 1
        else: shared += 1; reach.append(len(first[n]))
    return p, N, own, shared, reach
S = lambda d: 'to 13' if d <= 13 else '14-16' if d <= 16 else '17-18'
for name, ks in (('long', LONG), ('middle', MID)):
    print(name); tot = collections.defaultdict(lambda: [0, 0, 0.0])
    for k in ks:
        p, N, own, sh, reach = look(k); G = collections.defaultdict(list)
        for n, c in own.items(): G[S(len(str(N[n][0])))].append((c, N[n][0]))
        print(' ', k, len(N), 'shared', sh, *(f'| {g} digits: {len(v)} targets, {sum(c for c, _ in v)} instructions, {sum(c for c, _ in v) / len(v):.1f} each' for g, v in sorted(G.items(), key=lambda x: (x[0] != 'to 13', x[0]))), '| dearest', [(c, len(str(v))) for c, v in sorted((x for v in G.values() for x in v), reverse=True)[:5]], 'cost 1:', sum(c == 1 for v in G.values() for c, _ in v))
