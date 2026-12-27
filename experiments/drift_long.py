"""How much of the start program is left at the end of finished long runs: python3 experiments/drift_long.py SEED"""
import csv, glob, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from santa.core import load_puzzles, replay, values_of
from long_run import progs
csv.field_size_limit(10**9); P = load_puzzles('data/puzzles.csv'); F = {r[0]: json.loads(r[2]) for r in list(csv.reader(open('data/former_programs_27dec.csv')))[1:]}
H = lambda k, p: set(values_of(P[k], p)) - set(P[k].starts) - set(P[k].targets)
sh = lambda a, b: round(100 * len(a & b) / len(b))
for f in sorted(glob.glob(f'runs/long/*_{sys.argv[1]}.start')):
    k = Path(f).name.rsplit('_', 1)[0]; s = json.load(open(f)); o = Path(f[:-5] + 'out')
    q = list(progs(o.read_text())) if o.exists() else []; g = Path(f[:-5] + 'done'); d = g.read_text().strip() if g.exists() else 'running'
    c = Path(f[:-5] + 'ck.prog'); q += [[[x[0], *map(int, x[1:])] for x in map(str.split, c.read_text().split('\n')[1:]) if x]] if c.exists() else []
    print(k, 'start', len(s), 'end', d, *[f"| program {len(p)}: keeps {sh(H(k, p), H(k, s))} % of the start's helpers" + (f", {sh(H(k, p), H(k, F[k]))} % of our former" if k in F else '') for p in q])
