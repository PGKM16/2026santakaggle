"""Production sweep: hot slow cooling (bin/gcg) started from the bank's own program. Merges every referee-valid shorter
program into data/best.csv. Puzzles in random order, so the yield of a partial sweep is an unbiased estimate.
usage: python -m tools.sweep SECS N [--max R] [--min R] [--shi 40] [--seed 1] [--jobs 4]   (R = instructions per target)
Finished (id, secs, shi, seed) runs are kept in runs/sweep.jsonl and skipped on restart."""
import argparse, json, random, re, subprocess, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from santa.core import load_puzzles, read_submission, write_submission, is_valid, recipes_of, needed_recipes
q = argparse.ArgumentParser(); q.add_argument('secs', type=int); q.add_argument('n', type=int); q.add_argument('--max', type=float, default=3.9)
q.add_argument('--min', type=float, default=0); q.add_argument('--shi', type=float, default=40); q.add_argument('--seed', type=int, default=1)
q.add_argument('--jobs', type=int, default=4); q.add_argument('--exe', default='bin/gcg'); q.add_argument('--extra', default='', help='more cfg options, e.g. "plan=5 rhs=0.2 bt=0.05" for bin/gcd'); q.add_argument('--skip', default=''); q.add_argument('--ids', default='', help='file with comma-separated ids, instead of the class filter'); q.add_argument('--start', default='', help='start from this bank instead of data/best.csv (test bed with known shorter programs)'); a = q.parse_args()
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); G0 = read_submission(a.start) if a.start else B; LOG = Path('runs/sweep.jsonl' if not a.start else 'runs/sweep_testbed.jsonl'); T = Path('runs/sweep_tmp'); T.mkdir(parents=True, exist_ok=True)
done = {(r['k'], r['secs'], r['shi'], r['seed'], r.get('arm', '')) for r in map(json.loads, LOG.open())} if LOG.exists() else set()
skip = set(a.skip.split(',')); r = lambda k: len(B[k]) / len(P[k].targets)
ids = sorted(k for k in P if len(P[k].targets) >= 28 and a.min <= r(k) < a.max and k not in skip); random.Random(7).shuffle(ids)
if a.ids: ids = Path(a.ids).read_text().strip().split(',')
ids = [k for k in ids if (k, a.secs, a.shi, a.seed, a.extra) not in done][:a.n]; lock = threading.Lock(); res = []
V = lambda k, g: set(needed_recipes(P[k], recipes_of(P[k], g))) - set(P[k].targets)
def job(k):
    g = G0[k]; t = T / f'{k}_{a.seed}_{abs(hash(a.extra)) % 10**6}'
    Path(f'{t}.cfg').write_text(f'c deep=1 h=1 M=200 shi={a.shi} slo=0.01 shr=0.03 {a.extra}\n')
    Path(f'{t}.jobs').write_text(f'J {k} {a.secs} {a.seed} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g)); Path(f'{t}.out').unlink(missing_ok=True)
    o = subprocess.run([a.exe, '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(a.secs), '--cyc', str(a.secs),
                        '--repair', str(max(3, a.secs // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True).stdout
    m = re.search(r'start (\d+) end (\d+) .*?ends (\d+)', o); u = re.search(r'REP unfit (\d+) min (\d+) tried (\d+) -> (\d+)', o)   # value sets without a 48-register program, their smallest size, repairs tried, repaired length
    s = re.search(r'SHR n \d+ end (\d+) shrink (\d+)', o); prog = None
    L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []
    if L and L[0].startswith('R '): prog = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    if prog is not None and not is_valid(P[k], prog): prog = None
    kept = round(len(V(k, prog) & V(k, g)) / max(1, len(V(k, prog))), 3) if prog else None   # share of the end state's helpers that were in the bank program
    n = len(prog) if prog else len(g); sh = int(s[2]) if s else None; fresh = min(x for x in (int(m[3]) if m else 9999, sh or 9999))
    with lock:
        w = n < len(B[k]); res.append((len(g), min(n, len(g)), fresh))
        with LOG.open('a') as f: f.write(json.dumps(dict(k=k, secs=a.secs, shi=a.shi, seed=a.seed, old=len(g), new=n, fresh=fresh, ok=m is not None, kept=kept, unfit=[int(x) for x in u.groups()] if u else None, ends=int(m[3]) if m else None, shr=sh, arm=a.extra, drift=(re.search(r'DRIFT (.*)', o) or [None, None])[1], p=prog if n < len(g) else None), separators=(',', ':')) + '\n')
        if w:   # re-read: other scripts may have merged meanwhile
            M = read_submission('data/best.csv')
            if len(prog) < len(M[k]): M[k] = prog; write_submission('data/best.csv', P, M)
            B[k] = prog
        print(k, len(g), '->', n, 'fresh result', fresh, 'kept', kept, 'unfit/min/tried/repaired', u.groups() if u else None, '** NEW BEST' if w else 'shorter than start' if n < len(g) else '', '' if m else 'NO OUTPUT', flush=True)
    for x in ('cfg', 'jobs', 'out'): Path(f'{t}.{x}').unlink(missing_ok=True)
with ThreadPoolExecutor(a.jobs) as ex: list(ex.map(job, ids))
print(f'{len(res)} puzzles, {sum(x[0] > x[1] for x in res)} improved, {sum(x[0] - x[1] for x in res)} instructions saved, bank {sum(map(len, B.values()))}')
