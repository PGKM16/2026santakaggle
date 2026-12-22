"""Paired test of register-aware search (bin/rw, src/regwalk.cpp) on puzzles with a KNOWN shorter program: start = old bank (124,127),
reference = present bank. Arm text starting with 'rc ' = bin/rc (src/regcool.cpp), 'gcg ' = the unchanged slow-cooling engine from the same starts.
Programs shorter than data/best.csv are merged.  Every result is appended to runs/reg_runs.jsonl.
usage: python experiments/reg_arms.py NAME SECS "arm=cfg;arm=gcg cfg" [--puzzles N] [--seeds N] [--ids a,b] [--jobs 4] [--sel known|tight]"""
import argparse, json, random, re, subprocess, sys, threading, statistics as st
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, write_submission, is_valid
q = argparse.ArgumentParser(); q.add_argument('name'); q.add_argument('secs', type=int); q.add_argument('arms'); q.add_argument('--puzzles', type=int, default=8); q.add_argument('--seeds', type=int, default=1)
q.add_argument('--seed0', type=int, default=1); q.add_argument('--ids', default=''); q.add_argument('--jobs', type=int, default=4); q.add_argument('--pick', type=int, default=7); q.add_argument('--start', default='runs/bank_124127.csv'); a = q.parse_args()
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); O = read_submission(a.start)
def peak(k):
    g = O[k]; cur = {i: i for i in range(len(P[k].starts))}; iv = [[0, 0] for _ in cur]
    for t, (o, x, y, d) in enumerate(g, 1): iv[cur[x]][1] = t; iv[cur[y]][1] = t; cur[d] = len(iv); iv.append([t, t])
    return max(sum(s <= t < e for s, e in iv) for t in range(len(g) + 1))
ids = a.ids.split(',') if a.ids else sorted(k for k in P if len(P[k].targets) >= 28 and len(B[k]) < len(O[k]) and peak(k) >= 47)
if not a.ids: random.Random(a.pick).shuffle(ids); ids = ids[:a.puzzles]
ARM = dict(x.split('=', 1) for x in a.arms.split(';')); T = Path('runs/reg_tmp'); T.mkdir(parents=True, exist_ok=True); lock = threading.Lock(); D = {}; ref = {k: len(B[k]) for k in ids}
def job(j):
    k, s, arm = j; t = T / f'{a.name}_{k}_{s}_{arm}'; g = O[k]; c = ARM[arm]
    Path(f'{t}.jobs').write_text(f'J {k} {a.secs} {s} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g)); Path(f'{t}.out').unlink(missing_ok=True)
    if c.startswith('gcg'):
        Path(f'{t}.cfg').write_text(arm + ' ' + (c[3:].strip() or 'deep=1 h=1 M=200 shi=1 slo=0.01 shr=0.03') + '\n')
        cmd = ['bin/gcg', '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(a.secs), '--cyc', str(a.secs), '--repair', str(max(3, a.secs // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out']
    else: cmd = ['bin/rc' if c.startswith('rc') else 'bin/rw', '--jobs', f'{t}.jobs', '--out', f'{t}.out', '--cfg', c.removeprefix('rc').strip()]
    r = subprocess.run(cmd, capture_output=True, text=True); L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []; prog = None
    if L and L[0].startswith('R '): prog = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    if prog is None or not is_valid(P[k], prog): prog = None
    n = len(prog) if prog else None
    with lock:
        D[k, s, arm] = n if n else len(g); print(k, arm, 'seed', s, len(g), '->', n, 'known', ref[k], '|', ' '.join(re.findall(r'tbest \d+ kept [\d.]+|blocks.*?unfit \d+|batches \d+ undone \d+|layout \d+%|add \d+ rej \d+|ends.*', r.stdout))[:260] if not c.startswith('gcg') else '', r.stderr[:200], flush=True)
        with open('runs/reg_runs.jsonl', 'a') as f: f.write(json.dumps(dict(name=a.name, secs=a.secs, k=k, seed=s, arm=arm, cfg=c, start=len(g), known=ref[k], len=n, p=prog), separators=(',', ':')) + '\n')
        if prog and n < len(B[k]): print(f'** NEW BEST {k} {len(B[k])} -> {n} [{arm}]', flush=True); B[k] = prog; write_submission('data/best.csv', P, B)
J = [(k, s, arm) for s in range(a.seed0, a.seed0 + a.seeds) for k in ids for arm in ARM]
with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(job, J))
for arm in ARM:
    R = [(k, D[k, s, arm]) for k in ids for s in range(a.seed0, a.seed0 + a.seeds)]
    print(f'{arm:10s} runs {len(R)}  improved {sum(v < len(O[k]) for k, v in R)}  reached known {sum(v <= ref[k] for k, v in R)}  below known {sum(v < ref[k] for k, v in R)}  mean change {st.mean(v - len(O[k]) for k, v in R):+.2f}  known change {st.mean(ref[k] - len(O[k]) for k, _ in R):+.2f}')
