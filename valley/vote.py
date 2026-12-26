"""Do short runs from a neutral start agree on the right helpers on full mixed puzzles? Development puzzles only; the bank is used for measuring precision, never as input.
run SECS SEEDS PUZZLE.. : makes the voting runs (tag vote_SECS).   show PUZZLE.. : precision by votes, by number of uses in the voting solutions."""
from mv import *
def uses(p, g):   # helper -> number of instructions that read it
    reg = dict(enumerate(p.starts)); u = collections.Counter()
    for o, a, b, d in g:
        x, y = reg[a], reg[b]; u[x] += 1; u[y] += x != y; reg[d] = x + y if o == '+' else x - y if o == '-' else x * y if o == '*' else x // y
    return {v: n for v, n in u.items() if v not in p.starts and v not in p.targets}
if sys.argv[1] == 'run':
    done = {(r['k'], r['tag'], r['seed']) for r in map(json.loads, LOG.open()) if r['prog']}; go([j for j in [dict(k='scored_' + x, tag='vote_' + sys.argv[2], seed=z, secs=int(sys.argv[2])) for z in range(1, int(sys.argv[3]) + 1) for x in sys.argv[4:]] if (j['k'], j['tag'], j['seed']) not in done])
else:
    B = read_submission('data/best.csv'); G = collections.defaultdict(list)
    for r in map(json.loads, LOG.open()):
        if r['tag'].startswith('vote_') and r['prog']: G[r['k'][-4:], r['secs']].append(r['prog'])
    for (x, s), V in sorted(G.items()):
        if x not in sys.argv[2:]: continue
        k = 'scored_' + x; p = P[k]; b = set(values(p, B[k])) - set(p.targets); c = counts(p, V); U = [uses(p, g) for g in V]; mu = {v: sum(u.get(v, 0) for u in U) / c[v] for v in c}
        print(x, f'{s}s runs', len(V), 'lengths', sorted(map(len, V)), 'bank', len(B[k]), 'helpers', len(b), '| votes: held/right', {m: (len(q), sum(v in b for v in q)) for m in range(2, len(V) + 1) for q in [[v for v in c if c[v] >= m]]}, '| 4+ uses', {m: (len(q), sum(v in b for v in q)) for m in range(1, len(V) + 1) for q in [[v for v in c if c[v] >= m and mu[v] >= 4]]})
