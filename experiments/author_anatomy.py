"""Exp E15: do the authors who win the hardest puzzles build their programs differently? Independent family, >= 6 instr/target.
usage: python experiments/author_anatomy.py FAMILIES_CSV CREDITS_CSV"""
import csv, sys, math, collections, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes
csv.field_size_limit(1 << 30); P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
F = {r['id']: r['fam'] for r in csv.DictReader(open(sys.argv[1]))}; C = {r['id']: r['author'].split(' (')[0] for r in csv.DictReader(open(sys.argv[2]))}
G = collections.defaultdict(list)
for k in P:
    if len(P[k].targets) < 28 or F[k] != 'independent': continue
    p = P[k]; S = set(p.starts); T = set(p.targets) - S; rec = needed_recipes(p, recipes_of(p, B[k])); use = collections.Counter(x for v in rec for x in set(rec[v][1:]))
    order = [v for v in rec if v not in S]; ops = collections.Counter(rec[v][0] for v in order); first = next(i for i, v in enumerate(order) if v in T)
    pos = [i / len(order) for i, v in enumerate(order) if v in T]; bits = [math.log2(v) for v in order]; hel = [v for v in order if v not in T]
    # how much bigger is a value than its larger operand, and how small is the smaller operand
    small = [min(math.log2(max(1, rec[v][1])), math.log2(max(1, rec[v][2]))) for v in order if rec[v][0] == '*']
    G[C[k]].append(dict(rate=sum(math.log2(t) for t in T) / len(order), it=len(order) / len(T), mul=ops['*'] / len(order), div=ops['/'] / len(order), sub=ops['-'] / len(order), first=first / len(order), half=st.median(pos),
        used1=sum(use[v] == 1 for v in hel) / len(hel), hub=max(use.values()), hub5=sum(c >= 5 for c in use.values()), tuse=sum(use[t] > 0 for t in T) / len(T), helpbits=st.median(math.log2(v) for v in hel), over=sum(v > max(T) for v in order) / len(order), smallmul=st.median(small), pal=sum(math.log2(v) <= 12 for v in hel) / len(T)))
keys = list(next(iter(G.values()))[0]); print('author'.ljust(16), 'n '.rjust(4), *(x.rjust(8) for x in keys))
for a, v in sorted(G.items(), key=lambda x: -len(x[1])):
    if len(v) >= 4: print(a[:16].ljust(16), str(len(v)).rjust(4), *(f'{st.mean(r[x] for r in v):8.2f}' for x in keys))
