"""Growth against the single-chain controls, both seeds (118 here, 119 on the slower machine of beautiful-tesla; corrected = its controls 0.55 % shorter).   python3 grow/both.py"""
import json, statistics as st
import run as g
P = g.load_puzzles(g.r.PUZ); D = {x['tag']: x for f in ('plain.jsonl', 'plain_119_beautiful.jsonl') for x in map(json.loads, open(g.R / 'grow' / f))}; G = g.done()
for t, x in D.items():
    if x['prog']: assert g.replay(P[x['k']], x['prog']) == x['proglen'], t
def show(n, d): print(f'{n:44} {st.mean(d):+.2f} (se {st.stdev(d) / len(d)**.5:.2f}) shorter {sum(x < 0 for x in d)} equal {sum(x == 0 for x in d)} of {len(d)}')
for cor in (0, 1):
    for zs in ((118,), (119,), (118, 119)):
        if cor and zs == (118,): continue
        for a in ('P1', 'P2', 'min'):
            d = {}
            for n, ks in (('18', g.LONG), ('15', g.MID)):
                d[n] = [G[f'grow_{z}_{k}']['set'] - min(D[f'{b}_{z}_{k}']['set'] for b in (('P1', 'P2') if a == 'min' else (a,))) * (1 - .0055 * cor * (z == 119)) for z in zs for k in ks]
            show(f'seeds {zs} {"corrected " if cor else ""}grow - {a}', d['18'] + d['15'])
            if len(zs) == 2: [show(f'     {n} digits', d[n]) for n in d]
A = lambda z: [sum(D[f'P{a}_{z}_{k}']['adds']) for a in (1, 2) for k in g.LONG + g.MID]; print('adds 119/118', round(sum(A(119)) / sum(A(118)), 2))
B = g.read_submission(g.R / 'data/best.csv')
for n, ks in (('18', g.LONG), ('15', g.MID)):
    print(n, 'above the bank %', {a: round(100 * st.mean(X[f'{a}_{z}_{k}']['set'] / len(B[k]) - 1 for z in (118, 119) for k in ks), 1) for a, X in (('grow', G), ('P1', D), ('P2', D))}, 'programs of 8:', {a: sum(bool(X[f'{a}_{z}_{k}']['proglen']) for z in (118, 119) for k in ks) for a, X in (('grow', G), ('P1', D), ('P2', D))})
sd = lambda X, a: (sum((X[f'{a}_118_{k}']['set'] - X[f'{a}_119_{k}']['set'])**2 for k in g.LONG + g.MID) / 16)**.5; print('scatter between seeds', round(sd(G, 'grow'), 1), round(sd(D, 'P1'), 1), round(sd(D, 'P2'), 1))
