"""Paired comparison of slow-cooling settings (fleongg gcg.cpp -> bin/gcg). Same starts, seeds and seconds per arm.
Reports final length over best known and the share of the start's own values that survive. Every referee-valid program is
appended to runs/gc_runs.jsonl (finished runs are skipped on restart); any program shorter than data/best.csv is merged.
usage: python experiments/gc_arms.py ENGINE_DIR NAME SECS "arm=cfg;arm=cfg" [--puzzles N] [--starts N] [--seed N] [--min X] [--ids a,b]
bench (P29): --bench data/bench.csv --seeds 1,2,3 --starts 1; an arm may name its own binary: "mine=bin=path/to/engine k=v ..."
other engines (not gcg variants): "x=cmd=path/to/engine k=v ..." is called as
  path/to/engine --puzzles data/puzzles.csv --id ID --start START.json --secs S --seed N --out OUT.json [--k v ...]
START.json = start program (JSON list; the engine may ignore it), OUT.json = its best program (JSON list); 1 thread.
Set size is not known for such engines: it is recorded as the program length (only placed programs count).
example arm: hot4=shi=4   (base settings: deep=1 h=1 M=200 shi=1 slo=0.01 shr=0.03 rb=0.5)"""
import argparse, csv, json, random, re, subprocess, collections, threading, sys, statistics as st
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, write_submission, is_valid, recipes_of, needed_recipes
q = argparse.ArgumentParser(); q.add_argument('E'); q.add_argument('name'); q.add_argument('secs', type=int); q.add_argument('arms')
q.add_argument('--puzzles', type=int, default=12); q.add_argument('--starts', type=int, default=2); q.add_argument('--seed', type=int, default=1)
q.add_argument('--min', type=float, default=4.2); q.add_argument('--ids', default=''); q.add_argument('--jobs', type=int, default=4); q.add_argument('--bank', action='store_true', help='start from the bank program instead of starts.csv'); q.add_argument('--bin', default='bin/gcg')
q.add_argument('--bench', default='', help='csv with column id: fixed puzzle list'); q.add_argument('--startfile', default='', help='csv id,source,program: one fixed start per puzzle (bench)'); q.add_argument('--base', default='deep=1 h=1 M=200 shi=1 slo=0.01 shr=0.03', help='base settings (bench: shi=10 slo=0.1)'); q.add_argument('--seeds', default='', help='comma list, overrides --seed')
a = q.parse_args(); SEEDS = [int(x) for x in a.seeds.split(',')] if a.seeds else [a.seed]
if a.bench: a.ids = ','.join(r['id'] for r in csv.DictReader(open(a.bench)))
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); csv.field_size_limit(1 << 30); S = collections.defaultdict(list)
for r in csv.DictReader(open(a.E + '/starts.csv')):
    k, g = r['id'], json.loads(r['program'])
    if len(P[k].targets) >= 28 and is_valid(P[k], g): S[k].append(g)
if a.bank: S = {k: [g] * a.starts for k, g in B.items()}
if a.startfile: S = {r['id']: [json.loads(r['program'])] for r in csv.DictReader(open(a.startfile))}
ids = a.ids.split(',') if a.ids else sorted(k for k in S if len(S[k]) >= a.starts and len(B[k]) / len(P[k].targets) >= a.min)
if not a.ids: random.Random(a.seed).shuffle(ids); ids = ids[:a.puzzles]
ARM = dict(x.split('=', 1) for x in a.arms.split(';')); BASE = {k: v for k, v in (x.split('=') for x in a.base.split())}
V = lambda k, g: set(needed_recipes(P[k], recipes_of(P[k], g))) - set(P[k].targets)
LOG = Path('runs/gc_runs.jsonl'); D = {}; lock = threading.Lock(); tmp = Path('runs/gc_tmp'); tmp.mkdir(parents=True, exist_ok=True)
if LOG.exists():
    for l in LOG.open():
        r = json.loads(l)
        if r['name'] == a.name and r['secs'] == a.secs: D[r['k'], r['s'], r['seed'], r['arm']] = r
def job(j):
    k, s, arm, seed = j; key = (k, s, seed, arm)
    if key in D: return
    t = tmp / f'{a.name}_{k}_{s}_{arm}_{seed}'; g = S[k][s]; cfg = {**BASE, **dict(x.split('=', 1) for x in ARM[arm].split())}; exe = cfg.pop('bin', a.bin)
    Path(f'{t}.cfg').write_text(arm + ' ' + ' '.join(f'{x}={y}' for x, y in cfg.items()) + '\n')
    Path(f'{t}.jobs').write_text(f'J {k} {a.secs} {10 * seed + s} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g)); Path(f'{t}.out').unlink(missing_ok=True)
    if 'cmd' in cfg:
        cmd = cfg.pop('cmd'); Path(f'{t}.start.json').write_text(json.dumps(g)); Path(f'{t}.out.json').unlink(missing_ok=True)
        extra = [x for kv in cfg.items() if kv[0] not in BASE for x in ('--' + kv[0], kv[1])]
        subprocess.run([cmd, '--puzzles', 'data/puzzles.csv', '--id', k, '--start', f'{t}.start.json', '--secs', str(a.secs), '--seed', str(10 * seed + s), '--out', f'{t}.out.json', *extra], capture_output=True, text=True)
        try: prog = json.loads(Path(f'{t}.out.json').read_text())
        except Exception: prog = None
        if prog is not None and not is_valid(P[k], prog): prog = None
        n = len(prog) if prog else len(g); r = dict(name=a.name, secs=a.secs, k=k, s=s, seed=seed, arm=arm, bin=cmd, len=n, set=n, start=len(g), placed=prog is not None, adds=None, base=a.base,
                                                     kept=round(len(V(k, prog) & V(k, g)) / max(1, len(V(k, prog))), 3) if prog else None, p=prog)
        with lock:
            D[key] = r
            with LOG.open('a') as f: f.write(json.dumps(r, separators=(',', ':')) + '\n')
            if prog and n < len(B[k]): print(f'** NEW BEST {k} {len(B[k])} -> {n} [{arm}]', flush=True); B[k] = prog; write_submission('data/best.csv', P, B)
        for x in ('start.json', 'out.json'): Path(f'{t}.{x}').unlink(missing_ok=True)
        return
    o = subprocess.run([exe, '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(a.secs), '--cyc', str(a.secs), '--repair', str(max(3, a.secs // 20)),
                        '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True).stdout
    m = re.search(r'start (\d+) end (\d+) .*?ends (\d+)', o); ad = re.search(r'\| add (\d+) rem (\d+)', o); L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []
    prog = None
    if L and L[0].startswith('R '): prog = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    if prog is None or not is_valid(P[k], prog): prog = None
    n = len(prog) if prog else int(m[1]); r = dict(name=a.name, secs=a.secs, k=k, s=s, seed=seed, arm=arm, bin=exe, len=n, set=int(m[3]), start=len(g), placed=prog is not None, adds=int(ad[1]) if ad else None, base=a.base, kept=round(len(V(k, prog) & V(k, g)) / max(1, len(V(k, prog))), 3) if prog else None, p=prog)
    with lock:
        D[key] = r
        with LOG.open('a') as f: f.write(json.dumps(r, separators=(',', ':')) + '\n')
        if prog and n < len(B[k]): print(f'** NEW BEST {k} {len(B[k])} -> {n} [{arm}]', flush=True); B[k] = prog; write_submission('data/best.csv', P, B)
    for x in ('cfg', 'jobs', 'out'): Path(f'{t}.{x}').unlink(missing_ok=True)
J = [(k, s, arm, sd) for sd in SEEDS for s in range(a.starts) for k in ids for arm in ARM]
with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(job, J))
a.seed = SEEDS[0]
print(f'{a.name}: {len(ids)} puzzles x {a.starts} starts, {a.secs} s, seed {a.seed} (all seeds: experiments/bench_report.py)'); A = list(ARM)
for k in ids: print(' ', k, 'best', len(B[k]), {x: [D[k, s, a.seed, x]['len'] for s in range(a.starts)] for x in A})
for x in A:
    R = [D[k, s, a.seed, x] for k in ids for s in range(a.starts)]; O = [D[k, s, a.seed, A[0]] for k in ids for s in range(a.starts)]
    e = [100 * (r['len'] / len(B[r['k']]) - 1) for r in R]; d = [100 * (r['len'] - o['len']) / len(B[r['k']]) for r, o in zip(R, O)]; kp = [r['kept'] for r in R if r['kept'] is not None]
    print(f"{x:8s} excess {st.mean(e):+.2f} %  vs {A[0]} {st.mean(d):+.2f} pp (se {st.stdev(d) / len(d) ** .5:.2f}) better/equal/worse {sum(v < 0 for v in d)}/{sum(v == 0 for v in d)}/{sum(v > 0 for v in d)}  start values kept {st.mean(kp) if kp else 0:.0%}  final set {st.mean(100 * (r['set'] / len(B[r['k']]) - 1) for r in R):+.2f} %  no 48-reg program {sum(not r['placed'] for r in R)}")
