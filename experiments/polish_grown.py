"""Second step of exp M31: q8 at shi=5 from the ends of the growth (runs/grown/ID_LEN_g2f_239_1600.txt), n=8, one core each.
python3 experiments/polish_grown.py run SECS SEED ID.. | show     log data/polish_grown.jsonl (lengths only), programs runs/polish/
Start = grown program (the engine loads its values). Every shorter program is replayed; new = values of the end that the bank program lacks."""
import csv, json, os, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import *
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); W = Path('runs/polish'); W.mkdir(exist_ok=True); LOG = Path('data/polish_grown.jsonl'); lock = threading.Lock()
rd = lambda t: [[x[0], *map(int, x[1:])] for x in map(str.split, t) if x]
def one(x, secs, seed):
    k = 'scored_' + x; p = P[k]; s = rd(next(Path('runs/grown').glob(x + '_*')).open()); assert is_valid(p, s); f = {e: W / f'{x}_{secs}_{seed}.{e}' for e in ('csv', 'best', 'cfg', 'jobs', 'out', 'sets', 'txt', 'prog')}
    for e in ('out', 'sets'): f[e].unlink(missing_ok=True)
    with f['csv'].open('w', newline='') as h: w = csv.writer(h); w.writerow(['id', 'starting_values', 'targets', 'value_limit', 'registers']); w.writerow([k, json.dumps(list(p.starts)), json.dumps([int(v) for v in p.targets]), p.limit, 48])
    f['best'].write_text('id,program\n'); f['cfg'].write_text('q8 deep=1 h=1 M=200 shi=5 slo=0.08 shr=0.03 plan=7 seg=24 n=8 k=2\n'); f['jobs'].write_text(f'J {k} {secs} {seed} {len(s)}\n' + ''.join('%s %d %d %d\n' % tuple(q) for q in s))
    r = subprocess.run(['bin/gcset', '--puzzles', f['csv'], '--best', f['best'], '--jobs', f['jobs'], '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--repair', '60', '--rb', '0.5', '--cpu', '1', '--cfg', f['cfg'], '--out', f['out']], capture_output=True, text=True, env={**os.environ, 'GC_OUTSET': str(f['sets'])}); f['txt'].write_text(r.stdout + r.stderr)
    L = f['out'].read_text().split('\n') if f['out'].exists() else ['']; g = rd(L[1:1 + int(L[0].split()[3])]) if L[0].startswith('R ') else None; g = g if g and is_valid(p, g) and len(g) < len(s) else s
    V = set(values_of(p, B[k])); f['prog'].write_text(json.dumps(g)); d = dict(k=k, secs=secs, seed=seed, bank=len(B[k]), start=len(s), end=len(g), new=len(set(values_of(p, g)) - V), sets=sorted(len(l.split()) for l in f['sets'].open()) if f['sets'].exists() else [])
    with lock: print(d, flush=True); LOG.open('a').write(json.dumps(d) + '\n')
def show():
    R = [json.loads(l) for l in LOG.open()]
    for r in R: print(r['k'][-4:], 'bank', r['bank'], 'grown %+d' % (r['start'] - r['bank']), 'polished %+d' % (r['end'] - r['bank']), 'other values', r['new'], 'copies (values, unpruned)', r['sets'])
    n = len(R); print(n, 'runs: grown %+.2f, polished %+.2f' % (sum(r['start'] - r['bank'] for r in R) / n, sum(r['end'] - r['bank'] for r in R) / n), 'instructions won', sum(max(0, r['bank'] - r['end']) for r in R))
if sys.argv[1] == 'run':
    secs, seed = int(sys.argv[2]), int(sys.argv[3]); D = {(r['k'][-4:], r['secs'], r['seed']) for r in map(json.loads, LOG.open())} if LOG.exists() else set()
    with ThreadPoolExecutor(4) as e: list(e.map(lambda x: one(x, secs, seed), [x for x in sys.argv[4:] if (x, secs, seed) not in D]))
show()
