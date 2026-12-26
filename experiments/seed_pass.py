"""One seed over a puzzle list with population cooling q8 (exp 40), from the current bank. Merges the banks of all session branches first and before each puzzle, stores wins in data/best.csv.
usage: PYTHONPATH=. python3 experiments/seed_pass.py LIST.json FROM TO SEED [SECS=1300 [SHI=20 [STARTS.csv]]]   (STARTS.csv: start programs from this file instead of the merged bank, for paired tests; environment GC_EXE / GC_OPT: other engine / extra cfg options, e.g. bin/gcban and fr1=1; positions from 1, inclusive; finished runs in runs/seed_pass.jsonl are skipped)"""
import json, os, re, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from santa.core import load_puzzles, read_submission, write_submission, is_valid
L, a, b, seed = json.load(open(sys.argv[1])), *map(int, sys.argv[2:5]); secs = int(sys.argv[5]) if len(sys.argv) > 5 else 1300; shi = sys.argv[6] if len(sys.argv) > 6 else '20'; G0 = read_submission(sys.argv[7]) if len(sys.argv) > 7 else None
EXE, OPT = os.environ.get('GC_EXE', 'bin/gcpop'), os.environ.get('GC_OPT', ''); P = load_puzzles('data/puzzles.csv'); T = Path('runs/seed_pass'); T.mkdir(parents=True, exist_ok=True); LOG = Path('runs/seed_pass.jsonl'); lock = threading.Lock()
def refresh():
    subprocess.run(['git', 'fetch', '-q', 'origin']); B = read_submission('data/best.csv'); t0 = sum(map(len, B.values()))
    for r in subprocess.run(['git', 'for-each-ref', 'refs/remotes/origin', '--format=%(refname:short)'], capture_output=True, text=True).stdout.split():
        s = subprocess.run(['git', 'show', r + ':data/best.csv'], capture_output=True, text=True)
        if s.returncode or len(s.stdout) < 1000: continue
        (T / 'other.csv').write_text(s.stdout)
        for k, g in read_submission(T / 'other.csv').items():
            if len(g) < len(B[k]) and is_valid(P[k], g): B[k] = g
    write_submission('data/best.csv', P, B); print('bank', t0, '->', sum(map(len, B.values())), flush=True)
done = {(r['k'], r['seed'], r['secs'], r.get('opt', '')) for r in map(json.loads, LOG.open())} if LOG.exists() else set()
def run(k):
    if (k, seed, secs, OPT) in done: return
    with lock: refresh(); g = (G0 or read_submission('data/best.csv'))[k]
    t = T / (f'{k}_{seed}' + OPT.replace('=', '').replace(' ', '_')); Path(f'{t}.out').unlink(missing_ok=True)
    Path(f'{t}.cfg').write_text(f'a deep=1 h=1 M=200 shr=0.03 shi={shi} slo=0.08 plan=7 seg=24 n=8 k=2 {OPT}\n')
    Path(f'{t}.jobs').write_text(f'J {k} {secs} {seed} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    o = subprocess.run([EXE, '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--ref', '1000', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--repair', str(max(3, secs // 20)), '--cpu', '1', '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True).stdout
    v = [int(x) for p in (r'ends (\d+)', r'shrink (\d+)', r'REP unfit [1-9]\d* min (\d+)') for x in re.findall(p, o)]; v = [x for x in v if x > 0]
    S = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []; h = None
    for i, l in enumerate(S):
        if l.startswith('R '):
            c = [[x[0], *map(int, x[1:])] for x in map(str.split, S[i + 1:i + 1 + int(l.split()[3])])]
            if is_valid(P[k], c) and (h is None or len(c) < len(h)): h = c
    with lock:
        B = read_submission('data/best.csv'); n0 = len(B[k]); win = h is not None and len(h) < n0
        LOG.open('a').write(json.dumps(dict(k=k, seed=seed, secs=secs, shi=shi, **({'opt': OPT} if OPT else {}), start=len(g), bank=n0, len=len(h) if h else None, set=min(v) if v else None)) + '\n')
        if win: B[k] = h; write_submission('data/best.csv', P, B)
        print('WIN' if win else '   ', k, 'bank', n0, 'program', len(h) if h else None, 'set', min(v) if v else None, flush=True)
with ThreadPoolExecutor(4) as e: list(e.map(run, L[a - 1:b]))
B = read_submission('data/best.csv'); assert all(is_valid(P[k], g) for k, g in B.items()); print('all valid, total', sum(map(len, B.values())))
