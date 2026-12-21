"""Exp 4: ACO parameter sweep. Runs each config on the same puzzles (parallel processes), reports min tour length found.
usage: python experiments/aco_sweep.py SECS PUZ1,PUZ2 'cfg1' 'cfg2' ..."""
import subprocess, sys, time, re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, replay
from tools.run_engine import encode, parse
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
secs, ids, cfgs = sys.argv[1], sys.argv[2].split(','), sys.argv[3:]
def run(job):
    cfg, k = job
    r = subprocess.run(['bin/elf', '--mode', 'aco', '--time', secs, '--verbose', *cfg.split()], input=encode(P[k], B[k]), capture_output=True, text=True)
    best = min([replay(P[k], prog) for _, _, prog in parse(r.stdout)] or [len(B[k])])
    hist = re.search(r"tour-len - ref:(.*)", r.stderr); tours = re.search(r"tours (\d+)", r.stderr)
    return cfg, k, best, (hist.group(1).split()[0] if hist else "?"), tours.group(1) if tours else "?"
jobs = [(c, k) for c in cfgs for k in ids]
with ThreadPoolExecutor(4) as ex:
    for cfg, k, best, mn, tours in ex.map(run, jobs):
        print(f"{cfg:45s} {k}: ref {len(B[k])} best {best}  min-tour-delta {mn}  tours {tours}", flush=True)
