"""dumpdag.py puzzles.csv bank.csv id out.txt : write value DAG of a bank program as 'N v op a b' lines (topological)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes
P = load_puzzles(sys.argv[1]); S = read_submission(sys.argv[2]); p = P[sys.argv[3]]
rec = recipes_of(p, S[p.id]); need = needed_recipes(p, rec)
with open(sys.argv[4], "w") as f:
    for v, (o, a, b) in rec.items():
        if v in need: f.write(f"N {v} {o} {a} {b}\n")
