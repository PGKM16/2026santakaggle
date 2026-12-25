"""Run exp 39-41 (population cooling, bin/gcpop) on private Kaggle CPU notebooks.
build   : writes runs/kaggle/NAME-i/{run.py,kernel-metadata.json}; everything is packed into run.py (private, no internet, no GPU)
collect : reads results.jsonl files, checks every program with our own referee, stores the shorter ones in data/best.csv
usage: python experiments/kaggle_pop.py build NAME OWNER --parts 7 --secs 2400 --seed 5 [--ids a,b] [--lo 90 --hi 140] [--bounds runs/bounds.csv --family mixed]
       python experiments/kaggle_pop.py collect FILE...
Nothing here uploads or submits; pushing a notebook is a separate `kaggle kernels push -p DIR`."""
import argparse, base64, csv, io, json, random, sys, tarfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, write_submission, is_valid
RUN = r'''import base64, io, json, os, subprocess, sys, tarfile, threading, time
from concurrent.futures import ThreadPoolExecutor
T0 = time.time(); C = json.loads("""@CFG@"""); W = '/tmp/pop'; os.makedirs(W, exist_ok=True)
tarfile.open(fileobj=io.BytesIO(base64.b64decode("@TAR@")), mode='r:xz').extractall(W)
OUT = 'results.jsonl'; n = os.cpu_count(); lock = threading.Lock()
print('cores', n, [l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name')][:1], 'avx512', 'avx512vl' in open('/proc/cpuinfo').read(), flush=True)
print(subprocess.run(['g++', '--version'], capture_output=True, text=True).stdout.split('\n')[0], flush=True)
subprocess.run(['g++', '-O3', '-march=native', '-std=c++20', '-pthread', '-w', W + '/engine/gcg.cpp', '-o', W + '/gcpop'], check=True)
def run(k):
    if time.time() - T0 + C['secs'] * 1.05 + 60 > C['limit']: print('no time left for', k, flush=True); return
    t = f'{W}/{k}'; s = C['secs']; g = C['starts'][k]
    open(t + '.cfg', 'w').write(C['cfg'] + '\n'); open(t + '.jobs', 'w').write(f'J {k} {s} {C["seed"]} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    p = subprocess.run([W + '/gcpop', '--puzzles', W + '/puzzles.csv', '--best', W + '/best.csv', '--jobs', t + '.jobs', '--threads', '1', '--secs', str(s), '--cyc', str(s), '--repair', str(max(3, s // 20)), '--rb', '0.5', '--cfg', t + '.cfg', '--out', t + '.out'], capture_output=True, text=True)
    L = open(t + '.out').read().split('\n') if os.path.exists(t + '.out') else []; h = None
    if L and L[0].startswith('R '): h = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    e = [[int(x.split('/')[0]) for x in l.split('len')[1].split()] for l in p.stdout.split('\n') if 'POP s' in l]
    r = dict(k=k, arm='q8', secs=s, seed=C['seed'], len=len(h) if h else None, start=len(g), ends=e[-1] if e else None, curve=e, prog=h, rc=p.returncode)
    with lock:
        with open(OUT, 'a') as f: f.write(json.dumps(r) + '\n')
        print(round(time.time() - T0), k, 'len', r['len'], 'ends', r['ends'], 'start', len(g), 'rc', p.returncode, p.stderr[-200:], flush=True)
with ThreadPoolExecutor(n) as ex: list(ex.map(run, C['starts']))
print('finished', round(time.time() - T0), 's', flush=True)
'''
CFG = 'q8 deep=1 h=1 M=200 shi=20 slo=0.08 shr=0.03 plan=7 n=8 seg=24 k=2'
def build(a):
    csv.field_size_limit(1 << 30); B = read_submission('data/best.csv'); S = {}
    for r in csv.DictReader(open('data/raw/slow-cooling/starts.csv')) if a.rough else []: S.setdefault(r['id'], json.loads(r['program']))
    K = ['scored_' + i for i in a.ids.split(',')] if a.ids else sorted(k for k in B if a.lo <= len(B[k]) < a.hi)
    random.Random(a.seed).shuffle(K)
    if a.bounds:   # only one family, largest estimated headroom relative to the length first
        R = {r['id']: r for r in csv.DictReader(open(a.bounds))}; K = sorted((k for k in K if R[k]['family'] == a.family), key=lambda k: -float(R[k]['headroom']) / len(B[k]))
    rows = list(csv.reader(open('data/puzzles.csv')))
    for i in range(a.parts):
        ks = K[i::a.parts]; d = Path(f'runs/kaggle/{a.name}-{i + 1}'); d.mkdir(parents=True, exist_ok=True); b = io.BytesIO(); p = d / 'puzzles.csv'; q = d / 'best.csv'
        with p.open('w', newline='') as f: w = csv.writer(f); w.writerow(rows[0]); w.writerows(r for r in rows[1:] if any(x in ks for x in r))
        with open('data/best.csv') as f, q.open('w') as g: g.writelines(l for j, l in enumerate(f) if j == 0 or l.split(',', 1)[0] in ks)
        with tarfile.open(fileobj=b, mode='w:xz') as t: t.add('runs/gcpop_src', 'engine'); t.add('data/raw/slow-cooling/LICENSE', 'engine/LICENSE'); t.add(p, 'puzzles.csv'); t.add(q, 'best.csv')
        c = dict(secs=a.secs, seed=a.seed, cfg=CFG, limit=a.limit, starts={k: S.get(k) or B[k] for k in ks})
        (d / 'run.py').write_text(RUN.replace('@CFG@', json.dumps(c, separators=(',', ':')).replace('\\', '\\\\')).replace('@TAR@', base64.b64encode(b.getvalue()).decode())); p.unlink(); q.unlink()
        (d / 'kernel-metadata.json').write_text(json.dumps(dict(id=f'{a.owner}/{a.name}-{i + 1}', title=f'{a.name}-{i + 1}', code_file='run.py', language='python', kernel_type='script', is_private='true', enable_gpu='false', enable_tpu='false', enable_internet='false', dataset_sources=[], competition_sources=[], kernel_sources=[], model_sources=[]), indent=1))
        print(d, len(ks), 'puzzles', (d / 'run.py').stat().st_size // 1024, 'KB')
def collect(a):
    P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); n = win = bad = tie = 0
    for r in (json.loads(l) for f in a.files for l in open(f)):
        k, h = r['k'], r['prog']; n += 1
        if h and not is_valid(P[k], h): bad += 1; print('INVALID', k); continue
        if h and min(r['ends']) <= len(B[k]): tie += 1
        if h and len(h) < len(B[k]): print('** NEW BEST', k, len(B[k]), '->', len(h)); win += len(B[k]) - len(h); B[k] = h
    if win: write_submission('data/best.csv', P, B)
    print(n, 'runs', bad, 'invalid', tie, 'as short as the bank or shorter; saved', win, 'instructions; bank', sum(map(len, B.values())))
q = argparse.ArgumentParser(); s = q.add_subparsers(dest='cmd', required=True); b = s.add_parser('build'); b.add_argument('name'); b.add_argument('owner'); b.add_argument('--parts', type=int, default=7); b.add_argument('--secs', type=int, default=2400); b.add_argument('--seed', type=int, default=5); b.add_argument('--ids'); b.add_argument('--bounds', help='data/bounds.csv of the bounds session'); b.add_argument('--family', default='mixed'); b.add_argument('--lo', type=int, default=90); b.add_argument('--hi', type=int, default=140); b.add_argument('--limit', type=int, default=41400)
b.add_argument('--rough', type=int, default=0, help='1: the 68 puzzles of starts.csv start from their public rough program (always so until 25 Dec)'); c = s.add_parser('collect'); c.add_argument('files', nargs='+'); a = q.parse_args(); {'build': build, 'collect': collect}[a.cmd](a)
