"""B6: population cooling (exp 39, bin/gcpop plan=7) against its plain baseline at equal total time, on puzzles exp 39 did not use.
Per puzzle, from the same public rough start (first program in starts.csv):
  p8 = one population cooling, n=8 seg=24 k=2, SECS*4 seconds on one core (the exp 39 setting)
  b4 = best of four independent hot coolings (bin/gcg, shi=40, exp 27e), SECS seconds each, seeds 4*seed+0..3
Puzzles: >= 28 targets, a valid rough start, bank >= 110 (exp 39's pool), minus the 12 exp 39 already used; shuffled by SHUF.
Results runs/pop_check.jsonl (finished runs skipped on restart); new bests merged into data/best.csv.
usage: python3 -m bounds.pop_check ENGINE_DIR SECS NPUZ SEED [SHUF]"""
import csv, json, random, re, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from santa.core import load_puzzles, read_submission, write_submission, is_valid

E, SECS, NPUZ, SEED = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]); SHUF = int(sys.argv[5]) if len(sys.argv) > 5 else 51
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); csv.field_size_limit(1 << 30); S = {}
for r in csv.DictReader(open(E + '/starts.csv')):
    k, g = r['id'], json.loads(r['program'])
    if k not in S and len(P[k].targets) >= 28 and is_valid(P[k], g): S[k] = g
USED = {'scored_' + x for x in '0012 0054 0076 0148 0154 0275 0294 0332 0756 0229 0174 0438'.split()}
ids = sorted(k for k in S if len(B[k]) >= 110 and k not in USED); random.Random(SHUF).shuffle(ids); ids = ids[:NPUZ]
LOG = Path('runs/pop_check.jsonl'); T = Path('runs/pop_check_tmp'); T.mkdir(parents=True, exist_ok=True); lock = threading.Lock()
D = {(r['k'], r['arm'], r['seed'], r['secs']): r for r in map(json.loads, LOG.open())} if LOG.exists() else {}
BASE = 'deep=1 h=1 M=200 shi=40 slo=0.01 shr=0.03'

def engine(exe, k, secs, seed, cfg, tag):
    t = T / tag; g = S[k]; Path(f'{t}.cfg').write_text(f'a {BASE} {cfg}\n'); Path(f'{t}.out').unlink(missing_ok=True)
    Path(f'{t}.jobs').write_text(f'J {k} {secs} {seed} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    o = subprocess.run([exe, '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(secs), '--cyc', str(secs),
                        '--repair', str(max(3, secs // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True).stdout
    Path(f'{t}.log').write_text(o); L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []; h = None
    if L and L[0].startswith('R '): h = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    if h is not None and not is_valid(P[k], h): h = None
    return o, h

def job(j):
    k, arm, sub = j; key = (k, arm, SEED, sub)
    if key in D: return
    if arm == 'p8':
        o, h = engine('bin/gcpop', k, 4 * SECS, SEED, 'plan=7 n=8 seg=24 k=2', f'{k}_p8_{SEED}')
        e = [[int(x.split('/')[0]) for x in l.split('len')[1].split()] for l in o.split('\n') if 'POP s' in l]; st = min(e[-1]) if e else None
    else:
        o, h = engine('bin/gcg', k, SECS, 4 * SEED + sub, '', f'{k}_b4_{SEED}_{sub}'); m = re.search(r'start (\d+) end (\d+) .*?ends (\d+)', o); st = int(m[3]) if m else None
    r = dict(k=k, arm=arm, seed=SEED, secs=sub, len=len(h) if h else None, set=st, bank=len(B[k]), start=len(S[k]), p=h)
    with lock:
        D[key] = r
        with LOG.open('a') as f: f.write(json.dumps(r, separators=(',', ':')) + '\n')
        print(k, arm, sub, 'len', r['len'], 'set', st, 'bank', r['bank'], flush=True)
        M = read_submission('data/best.csv')
        if h and len(h) < len(M[k]): M[k] = h; write_submission('data/best.csv', P, M); print('** NEW BEST', k, len(B[k]), '->', len(h), arm, flush=True)

print('puzzles', ids, flush=True)
J = [(k, 'p8', 0) for k in ids] + [(k, 'b4', s) for k in ids for s in range(4)]   # long runs first
with ThreadPoolExecutor(4) as ex: list(ex.map(job, J))
x = y = 0; w = [0, 0, 0]
for k in ids:
    a = D.get((k, 'p8', SEED, 0)); b = [D.get((k, 'b4', SEED, s)) for s in range(4)]
    if not a or None in b: continue
    f = lambda r: r['len'] or r['set'] + 9                      # unplaced runs: set + 9, as in exp 39
    pa, pb = f(a), min(map(f, b)); x += pa / len(B[k]) - 1; y += pb / len(B[k]) - 1; w[(pa > pb) - (pa < pb) + 1] += 1
    print(k, 'bank', len(B[k]), 'p8', pa, 'b4', pb, [f(r) for r in b])
n = sum(w); print(f'{n} puzzles: p8 {100 * x / n:.2f} %, b4 {100 * y / n:.2f} % over bank; p8 shorter/equal/longer {w[0]}/{w[1]}/{w[2]}') if n else None
