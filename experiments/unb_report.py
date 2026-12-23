"""Fair score for gc_arms.py runs (exp 44). usage: python experiments/unb_report.py NAME [NAME...]
gc_arms.py writes the START length for a run without a 48-register program, which flatters runs started from the bank. Here:
set  = size of the final value set, every run (ignores registers); prog = real program length, only pairs where both arms have a program."""
import json, sys, statistics as st, collections
from santa.core import read_submission
B = {k: len(g) for k, g in read_submission('data/best.csv').items()}; D = collections.defaultdict(dict)
for l in open('runs/gc_runs.jsonl'):
    r = json.loads(l)
    if r['name'] in sys.argv[1:]: D[r['name'], r['k'], r['s'], r['seed']][r['arm']] = r
A = list(dict.fromkeys(a for d in D.values() for a in d)); b = A[0] if 'base' not in A else 'base'
for key, d in sorted(D.items()): print(*key, 'bank', B[key[1]], {a: (d[a]['set'], d[a]['len'] if d[a]['placed'] else None) for a in A if a in d})
f = lambda v: f"{st.mean(v):+.2f} (se {st.stdev(v) / len(v) ** .5:.2f}, n {len(v)}, {sum(x < 0 for x in v)}/{sum(x == 0 for x in v)}/{sum(x > 0 for x in v)})" if len(v) > 1 else str(v)
for a in A:
    R = [(k[1], d[a], d[b]) for k, d in D.items() if a in d and b in d]
    print(f"{a}: set excess {st.mean(100 * (x['set'] / B[k] - 1) for k, x, _ in R):+.2f} % | vs {b} set {f([100 * (x['set'] - y['set']) / B[k] for k, x, y in R])} | prog {f([100 * (x['len'] - y['len']) / B[k] for k, x, y in R if x['placed'] and y['placed']])} | unplaced {sum(not x['placed'] for _, x, _ in R)}")
