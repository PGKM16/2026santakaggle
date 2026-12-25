"""Exp 53b: do the forecast (data/next_win_pred.csv, fixed 25 Dec 11:37 UTC), the ratio and the value limit rank the runs that reported later? Pairs (winner, loser) inside each list; win = program shorter than its own start.
  git fetch origin; python3 experiments/next_win_check.py"""
import sys; sys.path[:0] = ['experiments', '.']
from next_win import *
F0 = {r['id']: r for r in csv.DictReader(open('data/next_win_pred.csv'))}; LIM = {r['id']: float(r['value_limit']) for r in csv.DictReader(open('data/puzzles.csv'))}; low = lambda k: float(LIM[k] < 8e17)
Q = []   # list, puzzle, start length, end length
def put(g, k, s, e): Q.append(dict(g=g, k=k, s=int(s), e=int(e) if int(e) > 0 else int(s) + 9))   # -1 = no program for 48 registers = no win
RES = rows(TES, 'kaggle_runs/results.csv')
for n in ('k14-long', 'k15-top8', 'k16-cool160', 'k17-cool105', 'k18-cool127'):
    st = {j['id']: j.get('start') or int(F0[j['id']]['bank']) for j in json.loads(show(TES, f'kaggle_runs/{n}/jobs.json'))}
    for r in RES:
        if r['run'] == n: put(n[:3], r['id'], st[r['id']], r['program'] or int(r['shortest_set']) + 9)
for r in jl(GIF, 'fresh/ends/gifted_mayer.jsonl'):
    if r['seed'] == 140: put('s140', r['k'], r['start'], r['len'])
for r in rows(DH, 'fresh/gcg_ends.csv'):
    if r['seed'] == '144': put('s144', r['id'], r['start'], r['length'] or int(r['set']) + 9)
for i, s, e in (('0876', 175, 173), ('0179', 184, 181), ('0964', 178, 175), ('0088', 189, 190)): put('s141', 'scored_' + i, s, e)
for l in open('data/hot_ends_adoring.jsonl'):
    d = json.loads(l)
    if d['seed'] == 145: put('s145', d['k'], d['start'], d['len'])
A = [r for r in R if r['fam'] == 'mixed' and r['t'] < H(25.0)]   # fit of ratio and limit together: only runs before 25 Dec
for r in A: r['f']['low'] = low(r['k'])
w = fit(A, ['ratio', 'low'] + CTRL); print('fit on', len(A), 'mixed runs before 25 Dec: ratio %.2f, low limit %.2f' % (w[1], w[2]))
for q in Q: q['ratio'] = float(F0[q['k']]['ratio']); q['p'] = float(F0[q['k']]['p_win']); q['low'] = low(q['k']); q['fit'] = w[1] * (q['ratio'] - 1.1) / .03 + w[2] * q['low']; q['low, then ratio'] = 10 * q['low'] + q['ratio']; q['low, then forecast'] = 10 * q['low'] + q['p']; q['y'] = q['s'] > q['e']
def pairs(Q, m):
    a = b = 0
    for g in {q['g'] for q in Q}:
        G = [q for q in Q if q['g'] == g]
        for x in G:
            for z in G:
                if x['y'] and not z['y']: a += (x[m] > z[m]) + .5 * (x[m] == z[m]); b += 1
    return a, b
MS = ['ratio', 'p', 'low', 'fit', 'low, then ratio', 'low, then forecast']
for g in dict.fromkeys(q['g'] for q in Q):
    G = [q for q in Q if q['g'] == g]; print(g, len(G), 'runs, low limit', int(sum(q['low'] for q in G)), '| wins', [(q['k'][-4:], q['s'], q['e'], 'low' if q['low'] else 'HIGH') for q in G if q['y']], '| forecast %.1f wins |' % sum(q['p'] for q in G), {m: '%g/%d' % pairs(G, m) for m in MS[:4]})
rng = np.random.default_rng(1)
for nm, Z in (('k16-k18', [q for q in Q if q['g'] in ('k16', 'k17', 'k18')]), ('all lists', Q)):
    ks = sorted({q['k'] for q in Z}); by = collections.defaultdict(list); [by[q['k']].append(q) for q in Z]; base = pairs(Z, 'ratio')
    BS = [[dict(q, g=q['g']) for i in rng.choice(len(ks), len(ks)) for q in by[ks[i]]] for _ in range(300)]
    print(nm, len(Z), 'runs', sum(q['y'] for q in Z), 'wins', sum(max(0, q['s'] - q['e']) for q in Z), 'instructions; low limit: %d of %d won, high: %d of %d' % tuple(x for v in (1, 0) for x in (sum(q['y'] for q in Z if q['low'] == v), sum(q['low'] == v for q in Z))))
    for m in MS:
        a, b = pairs(Z, m); d = [pairs(z, m)[0] / max(1, pairs(z, m)[1]) - pairs(z, 'ratio')[0] / max(1, pairs(z, 'ratio')[1]) for z in BS] if m != 'ratio' else [0]
        print('  %-20s %.2f (%g of %d) | against ratio %+.2f [%+.2f, %+.2f]' % (m, a / b if b else 0, a, b, a / b - base[0] / base[1], *np.quantile(d, [.025, .975])))
