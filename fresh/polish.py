"""Polishing of grown ends: q8 at shi=5, 2,000 s, one thread, from every end at most MAX above the bank, nearest first. Run like grow_far.py (env GCG, BANK). Engine gets an empty bank file.
usage: polish.py run ENDS.csv SEED [MAX=6] [FIRST=12]  |  polish.py show ENDS.csv SEED    (ENDS: columns id, length, program; run again to go on with what is not done)"""
import csv, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path[:0] = [os.getcwd()]; csv.field_size_limit(10**9)
from santa.core import load_puzzles, read_submission, replay
mode, f, Z = sys.argv[1], sys.argv[2], int(sys.argv[3]); MAX = int(sys.argv[4]) if len(sys.argv) > 4 else 6; FIRST = int(sys.argv[5]) if len(sys.argv) > 5 else 12
P = load_puzzles('data/puzzles.csv'); B = read_submission(os.environ['BANK']); LOG = Path(f'runs/polish_{Z}.jsonl'); T = Path(f'runs/pol{Z}'); T.mkdir(parents=True, exist_ok=True)
S = {}
for r in csv.DictReader(open(f)):
    if r['program']: q = json.loads(r['program']); replay(P[r['id']], q); S[r['id']] = min(S.get(r['id'], q), q, key=len)
D = {r['k']: r for r in map(json.loads, open(LOG))} if LOG.exists() else {}
O = sorted(S, key=lambda k: (len(S[k]) - len(B[k]), k))
def vals(k, prog):
    R = dict(enumerate(P[k].starts)); o = set()
    for op, a, b, d in prog: x, y = R[a], R[b]; R[d] = x + y if op == '+' else x - y if op == '-' else x * y if op == '*' else x // y; o.add(R[d])
    return o - set(P[k].starts) - set(P[k].targets) - {0, 1}
def progs(out):
    cur = None
    for l in out.split('\n') + ['.']:
        x = l.split()
        if x and x[0] in '+-*/' and cur is not None: cur.append([x[0], *map(int, x[1:])])
        else:
            if cur: yield cur
            cur = [] if x and x[0] == 'R' else None
def one(k):
    s = S[k]; t = T / k; Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.out').unlink(missing_ok=True)
    Path(f'{t}.cfg').write_text('a deep=1 h=1 M=200 shr=0.03 shi=5 slo=0.08 plan=7 seg=24 n=8 k=2\n'); Path(f'{t}.jobs').write_text(f'J {k} 2000 {Z} {len(s)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in s))
    o = subprocess.run([os.environ['GCG'], '--puzzles', 'data/puzzles.csv', '--best', f'{t}.best', '--ref', '1000', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', '2000', '--cyc', '2000', '--repair', '100', '--cpu', '1', '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True).stdout
    v = [int(x) for p in (r'ends (\d+)', r'shrink (\d+)', r'REP unfit [1-9]\d* min (\d+)') for x in re.findall(p, o)]; V = []
    for p in progs(Path(f'{t}.out').read_text() if Path(f'{t}.out').exists() else ''):
        try: replay(P[k], p); V.append(p)
        except (ValueError, TypeError): pass
    b = min(V, key=len, default=None); open(LOG, 'a').write(json.dumps(dict(k=k, seed=Z, start=len(s), set=min([x for x in v if x > 0], default=0), proglen=len(b) if b else None, prog=b, log=o[-4000:])) + '\n')
    print(k, 'start', len(s), 'program', len(b) if b else None, 'bank', len(B[k]), 'BELOW THE BANK' if b and len(b) < len(B[k]) else '', flush=True)
if mode == 'run':
    with ThreadPoolExecutor(4) as ex: list(ex.map(one, [k for k in O if len(S[k]) - len(B[k]) <= MAX and k not in D][:FIRST]))
else:
    w = 0; sh = lambda k, q: f'{100 * len(vals(k, q) & vals(k, B[k])) / len(vals(k, B[k])):.0f}%'
    for k in O:
        b = len(B[k]); e = D.get(k); n = e and e['proglen']; w += max(0, b - min(len(S[k]), n or 999)); print(k[-4:], 'bank', b, 'grown', f'{len(S[k]) - b:+d}', 'shared', sh(k, S[k]), '| polished', f"{n - b:+d} shared {sh(k, e['prog'])}" if n else ('no program' if e else 'not run'), 'BELOW THE BANK' if min(len(S[k]), n or 999) < b else '')
    print('instructions below the bank', w)
