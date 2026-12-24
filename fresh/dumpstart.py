"""dumpstart.py puzzles.csv starts.csv outdir : DAG files of every program in a submission-like csv (id,...,program)"""
import sys, os, csv, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from santa.core import load_puzzles, recipes_of, needed_recipes, replay
csv.field_size_limit(1 << 30)
P = load_puzzles(sys.argv[1]); os.makedirs(sys.argv[3], exist_ok=True)
for r in csv.DictReader(open(sys.argv[2])):
    p = P[r["id"]]; prog = json.loads(r["program"]); n = replay(p, prog)
    rec = recipes_of(p, prog); need = needed_recipes(p, rec)
    with open(f"{sys.argv[3]}/{p.id}.dag", "w") as f:
        for v, (o, a, b) in rec.items():
            if v in need: f.write(f"N {v} {o} {a} {b}\n")
    print(p.id, n, len(need))
