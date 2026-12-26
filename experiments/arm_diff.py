"""Paired comparison of two arms in runs/seed_pass.jsonl (same start, seed, seconds, start temperature). usage: python3 experiments/arm_diff.py SEED SECS SHI OPT   (OPT = e.g. fr1=1, against the runs without option)"""
import json, statistics as st, sys
seed, secs, shi, opt = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], sys.argv[4]
R = [r for r in map(json.loads, open('runs/seed_pass.jsonl')) if (r['seed'], r['secs'], str(r.get('shi', 20))) == (seed, secs, shi)]
A = {r['k']: r for r in R if not r.get('opt')}; B = {r['k']: r for r in R if r.get('opt') == opt}; K = [k for k in A if k in B]; assert all(A[k]['start'] == B[k]['start'] for k in K)
best = lambda r: min(x for x in (r['set'], r['len']) if x)
for k in K: print(k, 'start', A[k]['start'], '| old set', A[k]['set'], 'program', A[k]['len'], '| new set', B[k]['set'], 'program', B[k]['len'])
for n, f in (('set', lambda r: r['set']), ('program', lambda r: r['len']), ('shorter of both', best)):
    d = [f(B[k]) - f(A[k]) for k in K]; print(f'{n}: new - old {st.mean(d):+.2f} (se {st.stdev(d) / len(d) ** .5:.2f}, n {len(d)}), shorter {sum(x < 0 for x in d)} equal {sum(x == 0 for x in d)} longer {sum(x > 0 for x in d)}')
