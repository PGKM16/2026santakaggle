"""Paired result of two arms on the 10-target cuts (runs/bench/log.jsonl of experiments/bench_cuts.py): same puzzle, same seed, same engine file, run next to each other.   python3 census/pairs.py NEW OLD"""
import collections, json, statistics as st, sys
D = {(d['name'], d['k'], d['seed']): d for d in map(json.loads, open('runs/bench/log.jsonl'))}; new, old = sys.argv[1:3]
for key in ('set', 'len'):
    G = collections.defaultdict(list)
    for (n, k, z), d in D.items():
        if n == new and (old, k, z) in D and d[key] and D[old, k, z][key]: G[k].append(d[key] - D[old, k, z][key])
    a = [x for v in G.values() for x in v]
    if len(a) > 1: print(f'{key}: pairs {len(a)} {new} - {old} {st.mean(a):+.2f} (se {st.stdev(a) / len(a)**.5:.2f}) shorter {sum(x < 0 for x in a)} equal {sum(x == 0 for x in a)} longer {sum(x > 0 for x in a)}', {k[-4:]: round(st.mean(v), 2) for k, v in sorted(G.items())})
for n in (new, old): print(n, {k[-4:]: (min(v), round(st.mean(v), 1)) for k in sorted({x[1] for x in D}) if (v := [d['set'] for (m, q, z), d in D.items() if m == n and q == k])})
