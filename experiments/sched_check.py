"""Exp 2: can our scheduler re-fit every public program (value DAG) into 48 registers?
usage: python experiments/sched_check.py [engine flags...]"""
import subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, replay, peak_registers
from tools.run_engine import encode, parse
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
inp = "".join(encode(P[k], B[k]) for k in sorted(P))
t = time.time()
r = subprocess.run(['bin/elf', '--mode', 'resched', '--iters', '1', *sys.argv[1:]], input=inp, capture_output=True, text=True)
got = {pid: prog for _, pid, prog in parse(r.stdout)}
for pid, prog in got.items(): replay(P[pid], prog)
fail = [k for k in P if k not in got]
print(f"{len(got)}/1000 rescheduled and referee-valid in {time.time()-t:.0f}s; failures: {len(fail)}")
print("failures at 48-register peak:", sum(peak_registers(B[k]) >= 48 for k in fail), "| lengths:", sorted(len(B[k]) for k in fail)[:20])
