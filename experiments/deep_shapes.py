"""Shapes of the private endings with m instructions: private operands by position, sizes in digits, helpers used twice. argv: bank csv, m, puzzles"""
import sys; sys.path[:0] = ['.', 'experiments']
from collections import Counter; from santa.core import *; from exam import puzzle; from deep_test import cones
B = read_submission(sys.argv[1]); tot = Counter()
for k in sys.argv[3:]:
    p = puzzle(k); prog = B['scored_' + k]; C = cones(p, prog); v = values_of(p, prog)
    for t in p.targets:
        I = C[t][0]
        if len(I) != int(sys.argv[2]): continue
        V = set(C[t][1]); reg = dict(enumerate(p.starts)); name = {}; txt = []; use = Counter(); sub = {}
        for i, (op, a, b, d) in enumerate(prog):
            if i in I:
                f = lambda x: name.get(x) if x not in V else 'v'; x, y = reg[a], reg[b]; name[v[i]] = chr(97 + len(name)); txt.append(f'{name[v[i]]}={f(x)}{op}{f(y)}'); [use.update([z]) for z in (x, y) if z not in V]; sub[v[i]] = {i}.union(*[sub[z] for z in (x, y) if z not in V])
            reg[d] = v[i]
        twice = [name[z] for z, n in use.items() if n > 1]; s3 = any(len(s) == 3 for s in sub.values()); ok = s3 and not twice; tot['tree' if not twice else 'twice', 's3' if s3 else 'no s3'] += 1; print(k, ' '.join(txt), '| used twice', twice, '| subtree of 3', s3, '| sizes', sorted(len(s) for s in sub.values()), '| digits', [len(str(z)) for z in name])
print(dict(tot))
