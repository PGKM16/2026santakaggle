"""Exp E16: compare an older bank with a newer one, puzzle by puzzle: how much of the program did the improvement change?
usage: python experiments/diff_anatomy.py OLD.csv NEW.csv FAMILIES_CSV SOURCES_CSV [SOURCE]"""
import csv, sys, collections, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes, peak_registers
P = load_puzzles('data/puzzles.csv'); A = read_submission(sys.argv[1]); B = read_submission(sys.argv[2])
F = {r['id']: r['fam'] for r in csv.DictReader(open(sys.argv[3]))}; S = {r['id']: r['source'] for r in csv.DictReader(open(sys.argv[4]))}; only = sys.argv[5] if len(sys.argv) > 5 else None
def rec(k, g): return needed_recipes(P[k], recipes_of(P[k], g))
rows = []
for k in P:
    d = len(A[k]) - len(B[k])
    if d <= 0 or (only and S[k] != only): continue
    a, b = rec(k, A[k]), rec(k, B[k]); T = set(P[k].targets) | set(P[k].starts); ha, hb = set(a) - T, set(b) - T; new = hb - ha; gone = ha - hb
    # size of the largest connected group of new values (linked by recipes), = how large a joint move would have to be
    par = {v: v for v in new}
    def f(x):
        while par[x] != x: x = par[x]
        return x
    for v in b:
        g = [x for x in (v, *b[v][1:]) if x in new]
        for x in g[1:]: par[f(x)] = f(g[0])
    comp = collections.Counter(f(v) for v in new); tch = sum(1 for t in P[k].targets if t in a and t in b and sorted(map(str, a[t])) != sorted(map(str, b[t])))
    rows.append(dict(k=k, fam=F[k], src=S[k], ipt=len(A[k]) / len(P[k].targets), d=d, new=len(new), gone=len(gone), share=len(ha & hb) / len(hb), big=max(comp.values(), default=0), groups=len(comp), targets_changed=tch, peak=peak_registers(B[k])))
print(len(rows), 'puzzles', sum(r['d'] for r in rows), 'saved; by family', collections.Counter(r['fam'] for r in rows), 'by source', collections.Counter(r['src'] for r in rows).most_common(6))
print('>= 6 instr/target:', sum(r['ipt'] >= 6 for r in rows), ' 5-6:', sum(5 <= r['ipt'] < 6 for r in rows), ' < 5:', sum(r['ipt'] < 5 for r in rows))
for lo, hi, n in ((.9, 1.01, 'local, >= 90 % of helpers kept'), (.5, .9, '50-90 % kept'), (.1, .5, '10-50 % kept'), (-1, .1, 'new program, < 10 % kept')):
    q = [r for r in rows if lo <= r['share'] < hi]
    if q: print(f"  {n:34s} {len(q):3d} puzzles, saved {sum(r['d'] for r in q):3d}, median new values {st.median(r['new'] for r in q)}, largest linked group {st.median(r['big'] for r in q)}, separate groups {st.median(r['groups'] for r in q)}, targets with a new recipe {st.median(r['targets_changed'] for r in q)}, at 48 registers {sum(r['peak'] >= 48 for r in q)}")
q = sorted(r['new'] for r in rows if r['share'] >= .9); print('new values in local wins:', q)
