"""Collects the end program of every local cooling run of pop_cool.py (runs/pop_tmp/*.out) in data/hot_ends_adoring.jsonl.
Same fields as runs/popjobs.jsonl on brave-euler: k, secs, seed, set, start (length), out; plus arm, family, len, valid.
Without a win gcpop writes the program of its LAST copy, not of the shortest (found by relay-runs), so len can exceed min(ends)."""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, '.')
from santa.core import load_puzzles, is_valid
P = load_puzzles('data/puzzles.csv'); F = {r['id']: r['family'] for r in csv.DictReader(open('runs/bounds.csv'))}; n = bad = skip = 0; fam = {}
with open('data/hot_ends_adoring.jsonl', 'w') as w:
    for d in map(json.loads, open('runs/pop.jsonl')):
        t = f"runs/pop_tmp/{d['k']}_{d['arm']}_{d['secs']}_{d['seed']}"; o = Path(t + '.out')
        if not o.exists() or not o.read_text().strip(): continue
        out = o.read_text().strip(); L = out.split('\n')
        if L[0][0] != 'R': skip += 1; continue   # V = value set without a 48-register program; holds the targets, so not stored
        start = int(Path(t + '.jobs').read_text().split('\n')[0].split()[-1])
        m = int(L[0].split()[3]); prog = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + m])]
        v = is_valid(P[d['k']], prog); n += 1; bad += not v; fam[F[d['k']]] = fam.get(F[d['k']], 0) + 1
        w.write(json.dumps(dict(k=d['k'], family=F[d['k']], arm=d['arm'], secs=d['secs'], seed=d['seed'], start=start, set=d['set'], ends=d['ends'], len=len(prog), valid=v, cfg=d.get('cfg'), out=out)) + '\n')
print(n, 'programs,', bad, 'invalid,', skip, 'without a program', fam)
