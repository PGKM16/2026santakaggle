"""E23b (drift variant of reg_limit.py, separate log and temp dir): is the 48-register limit what stops our engine on the hard puzzles? Same engine, same settings, same seeds, run with 48 and with 64 registers
(bin/gcp vs bin/gcp64: the engine source of bin/gcp with every register limit 48 -> 64; programs of the 64 arm are NOT valid submissions, they only
measure how much shorter the value sets get when registers are not binding). Logs to runs/reg_limit.jsonl.
usage: python experiments/reg_limit.py IDS_FILE SECS [--start BANK.csv] [--jobs 2] [--seeds 1] [--cfg "..."]"""
import argparse, json, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, is_valid, peak_registers
q = argparse.ArgumentParser(); q.add_argument('ids'); q.add_argument('secs', type=int); q.add_argument('--start', default='data/best.csv'); q.add_argument('--jobs', type=int, default=2)
q.add_argument('--seeds', type=int, default=1); q.add_argument('--cfg', default='c deep=1 h=1 M=200 shi=40 slo=0.01 shr=0.03'); a = q.parse_args()
P = load_puzzles('data/puzzles.csv'); G = read_submission(a.start); ids = Path(a.ids).read_text().strip().split(','); T = Path('runs/rl2_tmp'); T.mkdir(parents=True, exist_ok=True)
def run(job):
    k, exe, sd = job; g = G[k]; t = T / f'{k}_{exe}_{sd}'
    Path(f'{t}.cfg').write_text(a.cfg + '\n'); Path(f'{t}.jobs').write_text(f'J {k} {a.secs} {sd} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g)); Path(f'{t}.out').unlink(missing_ok=True)
    o = subprocess.run([f'bin/{exe}', '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(a.secs), '--cyc', str(a.secs),
                        '--repair', str(max(3, a.secs // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True).stdout
    m = re.search(r'start (\d+) end (\d+) .*?ends (\d+)', o); L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []
    prog = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])] if L and L[0].startswith('R ') else None
    r = dict(k=k, exe=exe, seed=sd, secs=a.secs, old=len(g), end=int(m[2]) if m else None, ends=int(m[3]) if m else None, out=len(prog) if prog else None,
             peak=peak_registers(prog) if prog else None, valid48=is_valid(P[k], prog) if prog else None, cfg=a.cfg)
    with open('runs/reg_limit_drift.jsonl', 'a') as f: f.write(json.dumps(r) + '\n')
    print(k, exe, 'seed', sd, len(g), '->', r['out'], 'peak', r['peak'], 'ends', r['ends'], flush=True); return r
jobs = [(k, exe, sd) for sd in range(1, a.seeds + 1) for k in ids for exe in ('gcp', 'gcp64')]
with ThreadPoolExecutor(a.jobs) as ex: res = list(ex.map(run, jobs))
for exe in ('gcp', 'gcp64'):
    R = [r for r in res if r['exe'] == exe and r['out']]; print(exe, len(R), 'runs, shorter than start:', sum(r['out'] < r['old'] for r in R), 'saved', sum(r['old'] - r['out'] for r in R), 'mean peak', round(sum(r['peak'] for r in R) / max(1, len(R)), 1))
