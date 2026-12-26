"""Second part of oracle_mixed.py: 20 most used (U20) or 20 random (Q20) bank helpers held. Start = the plain 250 s program of the same seed plus base-32 chains for the held helpers, because
the neutral start with 30 long extra targets exceeds the engine's 512 values (all Q30 runs and U30 on 0671 of part 1 did not start). show: share of the gap to the bank closed, all arms."""
import random, statistics as st
from dataclasses import replace
from vote_lib import uses
from mv import *
B = read_submission('data/best.csv'); G = collections.defaultdict(dict); KS = ('scored_0605', 'scored_0291', 'scored_0671', 'scored_0621'); L = [json.loads(l) for l in LOG.open()]
for r in L:
    if r['tag'] == 'vote_250' and r['prog']: G[r['k']][r['seed']] = r
def start(p, g, F):   # g, then a chain for every held value; starting registers are no longer needed
    q = replace(p, targets=tuple(F)); s = len(p.starts); c = chain(replace(q, starts=(1,) * s)); return [list(x) for x in g] + c
if sys.argv[1:] != ['show']:
    J = []
    for z in (1, 2, 3):
        for k in KS:
            u = uses(P[k], B[k]); b = sorted(u, key=lambda v: (-u[v], v)); J += [dict(k=k, tag='orm' + n, seed=z, secs=250, freeze=F, prog=start(P[k], G[k][z]['prog'], F)) for n, F in (('U20', b[:20]), ('Q20', random.Random(z).sample(b, 20)))]
    L += go(J)
for n in ('V', 'R', 'U10', 'U20', 'U30', 'Q20'):
    s = []; o = []
    for k in KS:
        q = [r for r in L if r['k'] == k and r['tag'] == 'orm' + n and r['prog']]; b = len(B[k])
        if len(q) < 3: o.append((k[-4:], 'failed')); continue
        g = sum(G[k][z]['cut'] - b for z in (1, 2, 3)) / 3; l = st.mean(r['cut'] - b for r in q); s.append(1 - l / g); o.append((k[-4:], q[0]['nf'], f'{g:.1f} -> {l:.1f}', f'{1 - l / g:.0%}'))
    if s: print('RES', n, f'mean {st.mean(s):.0%}', *o)
