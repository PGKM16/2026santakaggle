"""Paired test of genetic-algorithm arms (bin/gga plan=6, src/ga_inc.h). Test bed: start = old bank (124,127) on puzzles where a shorter
program is known (present bank). --bank: start from the present bank instead. New bests are merged into data/best.csv after replay.
usage: python experiments/ga_arms.py NAME SECS "arm: cfg; arm: cfg" [--n 16] [--off 0] [--seeds 1] [--bank] [--pool] [--jobs 4]"""
import argparse, json, random, re, subprocess, sys, threading, os, statistics as st
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, write_submission, is_valid
q = argparse.ArgumentParser(); q.add_argument('name'); q.add_argument('secs', type=float); q.add_argument('arms'); q.add_argument('--n', type=int, default=16); q.add_argument('--off', type=int, default=0)
q.add_argument('--seeds', type=int, default=1); q.add_argument('--seed0', type=int, default=1); q.add_argument('--bank', action='store_true'); q.add_argument('--pool', default=''); q.add_argument('--genes', default='', help='gene file; {arm} is replaced by the arm name'); q.add_argument('--exe', default='bin/gga'); q.add_argument('--start', default='', help='csv id,values or program bank with rough starts'); q.add_argument('--jobs', type=int, default=4); q.add_argument('--ids', default=''); a = q.parse_args()
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); O = dict(B) if a.bank else read_submission('runs/bank_124127.csv')
big = sorted(k for k in P if len(P[k].targets) >= 28); ids = big if a.bank else [k for k in big if len(B[k]) < len(O[k])]
random.Random(7).shuffle(ids); ids = a.ids.split(',') if a.ids else ids[a.off:a.off + a.n]
if a.start:   # rough starts (fleongg starts.csv: id, instructions, program); lengths are compared with the bank
    import csv; csv.field_size_limit(1 << 30); O = {r['id']: json.loads(r['program']) for r in csv.DictReader(open(a.start))}; ids = a.ids.split(',') if a.ids else random.Random(7).sample(sorted(k for k in O if k in big), a.off + a.n)[a.off:]
ARM = dict((x.strip() for x in y.split(':', 1)) for y in a.arms.split(';')); T = Path('runs/ga_tmp'); T.mkdir(parents=True, exist_ok=True); lock = threading.Lock(); D = {}; REF = {k: len(B[k]) for k in P}
def job(j):
    k, s, arm = j; t = T / f'{a.name}_{k}_{s}_{arm}'; g = O[k]
    Path(f'{t}.cfg').write_text(f'{arm} plan=6 deep=1 h=1 M=200 slo=0.01 {ARM[arm]}\n'); Path(f'{t}.out').unlink(missing_ok=True)
    Path(f'{t}.jobs').write_text(f'J {k} {a.secs} {s} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    r = subprocess.run([a.exe, '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(a.secs), '--repair', str(max(1, a.secs // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'],
                       capture_output=True, text=True, env=dict(os.environ, **({'GA_GENES': a.genes.replace('{arm}', arm)} if a.genes and 'nogene' not in arm else {}), **({'GA_POOL': a.pool} if a.pool and 'nopool' not in arm else {})))
    L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else ['']; prog = None
    if L[0].startswith('R '): prog = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    if prog is None or not is_valid(P[k], prog): prog = None
    n = len(prog) if prog else len(g); m = re.search(r'GA (.*)', r.stdout)
    with lock:
        D[k, s, arm] = n; print(k, arm, len(g), '->', n if prog else 'NONE', 'known', REF[k], '|', m[1] if m else r.stdout[-300:] + r.stderr[-300:], flush=True)
        with open('runs/ga_runs.jsonl', 'a') as f: f.write(json.dumps(dict(name=a.name, secs=a.secs, k=k, seed=s, arm=arm, cfg=ARM[arm], start=len(g), known=REF[k], len=n, stat=m[1] if m else None, p=prog if n < len(g) else None), separators=(',', ':')) + '\n')
        if n < len(B[k]): B.update(read_submission('data/best.csv'))   # another job may have written in the meantime
        if n < len(B[k]): print(f'** NEW BEST {k} {len(B[k])} -> {n} [{arm}]', flush=True); B[k] = prog; write_submission('data/best.csv', P, B)
    for x in ('cfg', 'jobs', 'out'): Path(f'{t}.{x}').unlink(missing_ok=True)
S = range(a.seed0, a.seed0 + a.seeds)
with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(job, [(k, s, arm) for s in S for k in ids for arm in ARM]))
base = next(iter(ARM))
for arm in ARM:
    R = [(k, s, D[k, s, arm]) for k in ids for s in S]; d = [D[k, s, base] - n for k, s, n in R]
    print(f'{arm:12s} runs {len(R)} improved {sum(n < len(O[k]) for k, s, n in R)} saved {sum(len(O[k]) - n for k, s, n in R)} reached known {sum(n <= REF[k] for k, s, n in R)} below known {sum(n < REF[k] for k, s, n in R)} | vs {base}: {st.mean(d):+.2f} (se {st.stdev(d) / len(d) ** .5 if len(d) > 1 else 0:.2f})  [{ARM[arm]}]')
    if a.start: x = [100 * (n / REF[k] - 1) for k, s, n in R]; e = [100 * (n - D[k, s, base]) / REF[k] for k, s, n in R]; print(f'             excess over bank {st.mean(x):.2f} %, vs {base} {st.mean(e):+.2f} pp (se {st.stdev(e) / len(e) ** .5:.2f}), better/equal/worse {sum(v < 0 for v in e)}/{sum(v == 0 for v in e)}/{sum(v > 0 for v in e)}')
