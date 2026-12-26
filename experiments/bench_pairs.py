"""Arms of runs/bench/log.jsonl (and further logs given as arguments) against the stored baseline, paired by puzzle and seed."""
import json, statistics as st, sys, collections
B = {(r['k'], r['seed']): r['set'] for r in map(json.loads, open('data/roomtest_adoring.jsonl'))}; OLD = {'scored_0281': 65, 'scored_0318': 64, 'scored_0481': 67, 'scored_0765': 70}
A = collections.defaultdict(dict)
for f in sys.argv[1:] or ['runs/bench/log.jsonl']:
    for r in map(json.loads, open(f)):
        if r['secs'] == 150 and r['set'] and (r['k'], r['seed']) in B: A[r['name'], r['opt']][r['k'], r['seed']] = r['set']
for n, G in A.items():
    d = {j: G[j] - B[j] for j in G}; v = list(d.values())
    print(n, len(v), 'pairs, mean %+.2f (se %.2f)' % (st.mean(v), st.stdev(v) / len(v) ** .5), {k[-4:]: round(st.mean(x for j, x in d.items() if j[0] == k), 2) for k in OLD}, 'shortest', {k[-4:]: min(x for j, x in G.items() if j[0] == k) for k in OLD}, 'at the old best lengths %d, baseline %d' % (sum(x <= OLD[j[0]] for j, x in G.items()), sum(B[j] <= OLD[j[0]] for j in G)))
