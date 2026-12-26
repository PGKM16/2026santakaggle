"""Diagnosis only, uses the bank of development puzzles (tags or*, never in a pool): how much do correct held helpers shorten a 250 s run on full mixed puzzles?
V = helpers with 3+ votes (as a blind method would hold), R = the right ones among them, U10/U30 = most used bank helpers, Q30 = random bank helpers. Reference: vote_250 with the same seeds."""
import random
from vote_lib import uses
from mv import *
B = read_submission('data/best.csv'); G = collections.defaultdict(dict)
for r in map(json.loads, LOG.open()):
    if r['tag'] == 'vote_250' and r['prog']: G[r['k']][r['seed']] = r
J = []
for z in (1, 2, 3):
    for k in ('scored_0605', 'scored_0291', 'scored_0671', 'scored_0621'):
        p = P[k]; u = uses(p, B[k]); b = sorted(u, key=lambda v: (-u[v], v)); c = counts(p, [r['prog'] for r in G[k].values()]); X = [v for v in c if c[v] >= 3]
        J += [dict(k=k, tag='orm' + n, seed=z, secs=250, freeze=F) for n, F in (('V', X), ('R', [v for v in X if v in u]), ('U10', b[:10]), ('U30', b[:30]), ('Q30', random.Random(z).sample(b, 30)))]
R = go(J); D = collections.defaultdict(list)
for r in R: D[r['tag'], r['k']].append((r['cut'] or r['set']) - (G[r['k']][r['seed']]['cut'] or G[r['k']][r['seed']]['set']))
for n in ('V', 'R', 'U10', 'U30', 'Q30'):
    d = {k: D['orm' + n, k] for k in G}; a = sum(d.values(), []); import statistics as st
    print('RES', n, {k[-4:]: v for k, v in d.items()}, 'mean', round(st.mean(a), 2), 'se', round(st.stdev(a) / len(a) ** .5, 2))
