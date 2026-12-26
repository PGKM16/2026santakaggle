"""Exact depth-6 (or 5) endings for targets of a finished program: argv BANKCSV puzzle private_count depth threads max_targets [skip]. Bank programs allowed: this improves programs, it is no from-scratch method."""
import os, subprocess, sys, time; sys.path[:0] = ['.', 'experiments']
from santa.core import *; from exam import puzzle
def cones(p, prog):     # target -> (private instructions, values left without them)
    from collections import Counter
    v = values_of(p, prog); reg = {}; dep = []; at = {}
    for i, (op, a, b, d) in enumerate(prog): dep.append([reg[y] for y in {a, b} if y in reg]); reg[d] = i; at.setdefault(v[i], i)
    C = {}; c = Counter()
    for x in p.targets:
        S = set(); Q = [at[x]] if x in at else []
        while Q:
            i = Q.pop()
            if i not in S: S.add(i); Q += dep[i]
        C[x] = S; c.update(S)
    return {x: ([i for i in sorted(C[x]) if c[i] == 1], sorted((set(p.starts) | set(v)) - {v[i] for i in C[x] if c[i] == 1})) for x in p.targets}
def search(p, V, t, depth, threads, hits=20):
    o = subprocess.run(['nice', '-n', '5', os.environ.get('D6', 'bin/deep6'), str(threads), str(depth), str(hits)], input=f'{p.limit} {len(V)} {" ".join(map(str, V))} {t}\n', capture_output=True, text=True); return [[int(x) for x in l.split(':')[1].split()] for l in o.stdout.split('\n') if l.startswith('HIT')], o.stdout.strip().split('\n')[-1], o.stderr.strip()
if __name__ == '__main__':
    b, k, m, D, T, N = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7]); p = puzzle(k); prog = read_submission(b)['scored_' + k]; C = cones(p, prog); X = [t for t in C if len(C[t][0]) == m]; print(k, 'length', len(prog), 'targets with', m, 'private:', len(X), 'all counts', sorted(len(c[0]) for c in C.values()))
    for t in X[int(sys.argv[7]) if len(sys.argv) > 7 else 0:][:N]:
        t0 = time.time(); H, d, e = search(p, C[t][1], t, D, T); own = {values_of(p, prog)[i] for i in C[t][0]}; print(k, len(str(t)), 'digits | other endings', sum(not set(h) <= own for h in H), '| new values', sorted({len(set(h)) for h in H}), 'ending with', min((len(set(h)) + 1 for h in H), default=None), '|', d, '|', e, '| %.0f s' % (time.time() - t0), flush=True)
