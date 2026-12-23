"""Do the values a known improvement needs already exist in the gene pool? For pairs old bank -> present bank: 'needed' = values of the
shortest edit (runs/ga_exact_core.jsonl) that are not in the old program. Pool = programs of the same puzzle that are NOT shorter than the old one
(so the improvement itself is excluded). Control = values the pool offers in total, and pool programs' overlap with the old program."""
import json, sys, collections, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import *
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); O = read_submission('runs/bank_124127.csv'); V = lambda k, g: set(needed_recipes(P[k], recipes_of(P[k], g)))
pool = collections.defaultdict(list)
for l in open('runs/pool.jsonl'): r = json.loads(l); pool[r['k']].append(r)
E = {}
for l in open('runs/ga_exact_core.jsonl'):
    r = json.loads(l)
    if r['S']: E[r['k']] = r
tot = cov = 0; full = 0; rows = []
for k, r in sorted(E.items()):
    o = V(k, O[k]); need = set(r['S']) - o; have = set(); np = 0
    for q in pool[k]:
        if q['n'] >= len(o): have |= V(k, q['p']); np += 1
    c = len(need & have); tot += len(need); cov += c; full += c == len(need); rows.append((c / len(need), len(need), k, np, len(have - o), r['status']))
for x in sorted(rows, reverse=True): print(f'{x[2]} needs {x[1]:3d} new values, {x[0]:4.0%} in pool ({x[3]} programs, {x[4]} other values) {x[5]}')
print(f'covered {cov}/{tot} = {cov / tot:.1%}; fully covered puzzles {full}/{len(E)}')
