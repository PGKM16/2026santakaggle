"""Exp 22: is the early dictionary of the best programs generic or tuned? See src/swap.cpp.
usage: python experiments/dictionary_swap.py [N_PER_FAMILY=4] [SECS=1.2] [NDICT=5] [SEED=1]"""
import sys, csv, random, subprocess, statistics as st, collections
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission
from tools.run_engine import encode
n, secs, nd, seed = (list(map(float, sys.argv[1:])) + [4, 1.2, 5, 1][len(sys.argv) - 1:])
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
FAM = {r['id']: r['fam'] for r in csv.DictReader(open('data/raw/santa-2026-dag-lns-programs/families.csv'))}
ids = []
for fam in ('independent', 'mixed', 'shared'):
    f = [k for k in sorted(P) if FAM[k] == fam and len(P[k].targets) >= 28]; ids += random.Random(7).sample(f, int(n))
def job(k):
    r = subprocess.run(['bin/swap', str(secs), str(int(nd)), str(int(seed))], input=encode(P[k], B[k]), capture_output=True, text=True, check=True)
    return k, {f[1]: [float(x) for x in f[2:]] for f in map(str.split, r.stdout.splitlines())}
agg = collections.defaultdict(list)
print("cost = instructions, stuck targets charged 7 | ref m | ctrl mean/best/stuck | random dictionaries: mean, best dict mean, worst; stuck | none")
with ThreadPoolExecutor(4) as ex:
    for k, d in ex.map(job, ids):
        c, z = d['ctrl'], d['none']; r = [v for a, v in d.items() if a.startswith('rnd')]; ms = [v[2] for v in r]
        print(f"{k} {FAM[k]:12s} {c[6]:.0f} {c[0]:3.0f} | {c[2]:6.1f} {c[3]:.0f} {c[4]:4.1f} ({c[1]:.0f} tours) | {st.mean(ms):6.1f} {min(ms):6.1f} {max(ms):6.1f}; {st.mean(v[4] for v in r):4.1f} | {z[2]:6.1f}", flush=True)
        agg[FAM[k]].append((st.mean(ms) - c[2], min(ms) - c[2], z[2] - c[2], c[2] - c[6], sum(x < c[2] for x in ms) / len(ms)))
for f, v in list(agg.items()) + [('all', sum(agg.values(), []))]:
    m = [st.mean(x) for x in zip(*v)]; se = st.stdev(x[0] for x in v) / len(v) ** .5
    print(f"{f:12s} random-ctrl {m[0]:+.1f} (se {se:.1f})  best random-ctrl {m[1]:+.1f}  none-ctrl {m[2]:+.1f}  ctrl-ref {m[3]:+.1f}  random dict beats ctrl {m[4]:.0%}")
