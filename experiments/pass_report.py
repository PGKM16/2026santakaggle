"""Report one finished seed of seed_pass.py: set, program, share of the start program's values still in the end program; appends the end programs to a jsonl.
usage: PYTHONPATH=. python3 experiments/pass_report.py SEED SHI ENDS.jsonl   (without a win the end program is the last copy, not the shortest)"""
import json, sys, statistics as st
from pathlib import Path
from santa.core import load_puzzles, is_valid, values_of
seed, shi, out = int(sys.argv[1]), float(sys.argv[2]), Path(sys.argv[3]); P = load_puzzles('data/puzzles.csv'); rows = []
rd = lambda L: [[x[0], *map(int, x[1:])] for x in map(str.split, L)]
have = {(r['k'], r['seed'], r['shi']) for r in map(json.loads, out.open())} if out.exists() else set()
for r in map(json.loads, open('runs/seed_pass.jsonl')):
    if r['seed'] != seed: continue
    k = r['k']; f = Path(f'runs/seed_pass/{k}_{seed}.out'); S = f.read_text().split('\n') if f.exists() else []; a = rd([l for l in f.with_suffix('.jobs').read_text().split('\n') if l][1:]); G = []
    for i, l in enumerate(S):
        if l.startswith('R '):
            c = rd(S[i + 1:i + 1 + int(l.split()[3])])
            if is_valid(P[k], c): G.append(c)
    A = set(values_of(P[k], a)); g = min(G, key=len) if G else None; s = len(A & set(values_of(P[k], g))) / len(A) if g else None
    rows.append((r['set'] - len(a), s)); print(k, 'start', len(a), 'set', r['set'], 'program', r['len'], 'bank', r['bank'], 'kept', None if s is None else f'{s:.0%}')
    if (k, seed, shi) not in have: out.open('a').write(''.join(json.dumps(dict(k=k, seed=seed, start=len(a), len=len(c), shi=shi, p=c), separators=(',', ':')) + '\n' for c in G))
print(len(rows), 'runs, set - start: mean', round(st.mean(d for d, _ in rows), 2), 'median kept', round(st.median(s for _, s in rows if s is not None), 2))
