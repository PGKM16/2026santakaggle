"""Rebuild search on the bank: hold M RANDOM helpers of the bank program (first idea, the most used ones, holds the solution less well), forget everything else, neutral start, 250 s. This works ON the bank (for the score), it is not a blind test.
draw N SEED : fixed random draw of mixed puzzles (families.csv), bank 140-175, not used elsewhere, neutral start fits.   run TAG SECS SEEDS M,M,M PUZZLE.. (bank = env BANK)   show TAG"""
import random
from vote_lib import uses
from mv import *
from chain2 import plan
B = read_submission(os.environ.get('BANK', 'data/best.csv'))
def top(k, n=30): u = uses(P[k], B[k]); return sorted(u, key=lambda v: (-u[v], v))[:n]
def fits(p, F):
    q = replace(p, targets=tuple(sorted(set(p.targets) | set(F)))); return len(values(q, chain2(q))) + len(p.starts) <= 500
c, a = sys.argv[1], sys.argv[2:]
if c == 'draw':
    fam = {r['id']: r['fam'] for r in __import__('csv').DictReader(open('data/families.csv'))}; J = json.load(open('data/k24_far_jobs.json')); used = {'scored_' + x for x in '0605 0291 0671 0621 0054 0531 0504 0090 0854 0991 0442 0935 0849 0508 0764 0573 0663 0466 0397 0915 0012 0795 0030 0670'.split()} | {j['id'] for j in J}
    C = [k for k in sorted(P) if k in B and fam.get(k) == 'mixed' and 140 <= len(B[k]) <= 175 and k not in used]; D = [k for k in C if fits(P[k], top(k))]; print('candidates', len(C), 'fitting', len(D)); print(*(k[-4:] for k in sorted(random.Random(int(a[1])).sample(D, int(a[0])))))
elif c == 'run':
    J = []
    for z in range(1, int(a[2]) + 1):
        for m in map(int, a[3].split(',')):
            for x in a[4:]:
                k = 'scored_' + x; h = sorted(top(k, 999)); F = random.Random(1000 * m + z).sample(h, m); J.append(dict(k=k, tag=a[0], short=1, seed=100 * m + z, secs=int(a[1]), freeze=F, src=dict(m=m, left=[v for v in h if v not in F], bank=len(B[k]))))
    [plan(t, P[j['k']].limit) for j in J for t in sorted({*P[j['k']].targets, *j['freeze']})]; print('planned', flush=True); go(J); c, a = 'show', a[:1]
if c == 'show':
    import statistics as st; D = collections.defaultdict(list)
    for r in map(json.loads, LOG.open()):
        if r['tag'] == a[0]:
            if not r['prog']: print('NO PROGRAM', r['k'], r['seed'], r['set']); continue
            v = set(values(P[r['k']], r['prog'])); b = set(values(P[r['k']], B[r['k']])); h = b - set(P[r['k']].targets); d = r['cut'] - r['src']['bank']; D[r['src']['m']].append((d, len(set(r['src']['left']) & v) / len(r['src']['left']), len(v & h) / len(h), r['k'][-4:], r['seed']))
            if d < 0: print('RES WIN', r['k'], r['seed'], r['src']['bank'], '->', r['cut'], 'helpers not held that came back', len(set(r['src']['left']) & v), 'of', len(r['src']['left']), f'bank helpers kept {len(v & h) / len(h):.0%}')
    for m, x in sorted(D.items()): print('RES held', m, 'runs', len(x), 'below', sum(min(0, y[0]) for y in x), 'equal', sum(y[0] == 0 for y in x), f'mean {st.mean(y[0] for y in x):+.2f}', 'not held, came back', f'{st.mean(y[1] for y in x):.0%}', 'bank helpers kept', f'{st.mean(y[2] for y in x):.0%}', '| at bank length: came back', [round(y[1], 1) for y in x if y[0] == 0], '|', sorted(y[0] for y in x))
