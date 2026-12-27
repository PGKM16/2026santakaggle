"""One queue for growth and polishing; each call is ONE worker (one core) that takes jobs until none is left or SECS would run out. Start four. Jobs are claimed under a lock, so workers may come and go.
Order: polishing round two (seed 257, runs/q_start.jsonl: k, prog), polishing (seed 1258) of grown ends at most 1 above the bank, growth (seed 258, 1,600 s, stock).
Run like grow_far.py (cwd = worktree of claude/relay-runs, env GCG, BANK).   usage: growq.py work SECS | show"""
import fcntl, json, os, re, subprocess, sys, time
from pathlib import Path
sys.path[:0] = [os.getcwd(), 'grow', 'slope', 'relay']
import run as g
from santa.core import load_puzzles, read_submission, replay
IDS = '0745 0832 0026 0411 0242 0754 0688 0968 0551 0317 0422 0410 0986 0232 0839 0318 0977 0540 0139 0634 0724 0700 0990'.split(); ZG, ZP, Z2 = 258, 1258, 257
FOUR = '0239 0678 0847 0010'.split(); NEED = dict(polish2=2100, polish=2100, grow=1700, growL=6500)   # seed 267: one growth of 6,400 s against four of 1,600 s; polishing seed 268
P = load_puzzles('data/puzzles.csv'); B = read_submission(os.environ['BANK']); LOG, CL, T = Path('runs/q_log.jsonl'), Path('runs/q_claims'), Path('runs/q'); T.mkdir(exist_ok=True); CL.touch()
rd = lambda f: [json.loads(l) for l in open(f)] if Path(f).exists() else []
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
def q8(k, s, seed, src=''):
    t = T / f'{k}_{seed}{src}'.replace(' ', '_'); Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.out').unlink(missing_ok=True)
    Path(f'{t}.cfg').write_text('a deep=1 h=1 M=200 shr=0.03 shi=5 slo=0.08 plan=7 seg=24 n=8 k=2\n'); Path(f'{t}.jobs').write_text(f'J {k} 2000 {seed} {len(s)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in s))
    o = subprocess.run([os.environ['GCG'], '--puzzles', 'data/puzzles.csv', '--best', f'{t}.best', '--ref', '1000', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', '2000', '--cyc', '2000', '--repair', '100', '--cpu', '1', '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True).stdout
    v = [int(x) for p in (r'ends (\d+)', r'shrink (\d+)', r'REP unfit [1-9]\d* min (\d+)') for x in re.findall(p, o)]; V = []
    for p in progs(Path(f'{t}.out').read_text() if Path(f'{t}.out').exists() else ''):
        try: replay(P[k], p); V.append(p)
        except (ValueError, TypeError): pass
    b = min(V, key=len, default=None); return dict(start=len(s), set=min([x for x in v if x > 0], default=0), prog=b, log=o[-3000:])
def jobs():
    B.update(read_submission(os.environ['BANK']))   # the bank moves during the queue
    for r in rd('runs/q_start.jsonl'): yield 'polish2', r['k'], Z2, r['prog'], ''
    for r in rd(LOG):
        if r['kind'] in ('grow', 'growL') and r['prog'] and len(r['prog']) <= len(B[r['k']]) + 1: old = r['seed'] == ZG; yield 'polish', r['k'], ZP if old else 268, r['prog'], '' if old else f" from {r['kind']} {r['seed']}"
    for x in IDS: yield 'grow', 'scored_' + x, ZG, None, ''
    for x in FOUR: yield 'growL', 'scored_' + x, 267, None, ''
    for z in (267, 1267, 2267, 3267):
        for x in FOUR: yield 'grow', 'scored_' + x, z, None, ''
def claim(left):
    with open(CL, 'r+') as f:
        fcntl.flock(f, fcntl.LOCK_EX); old = set(f.read().split('\n'))
        for j in jobs():
            n = f'{j[0]} {j[1]} {j[2]}{j[4]}'
            if NEED[j[0]] <= left and n not in old: f.write(n + '\n'); return j
def work(secs):
    t0 = time.time()
    while j := claim(secs - time.time() + t0):
        kind, k, seed, s, src = j; t = time.time()
        try: r = g.one(P, k, seed, 6405 if kind == 'growL' else 1605) if s is None else q8(k, s, seed, src)
        except Exception as e: print('FAILED', kind, k, repr(e)[-500:], flush=True); continue
        b = r['prog']; r = {**r, 'kind': kind, 'src': src, 'k': k, 'seed': seed, 'proglen': len(b) if b else None, 'wall': round(time.time() - t)}; open(LOG, 'a').write(json.dumps(r) + '\n')
        print(kind, k, 'start', r['start'] if s else '-', 'program', r['proglen'], 'bank', len(B[k]), 'BELOW THE BANK' if b and len(b) < len(B[k]) else '', flush=True)
if __name__ == '__main__':
    if sys.argv[1] == 'work': work(float(sys.argv[2]))
    else:
        w = {}
        for r in rd(LOG):
            k = r['k']; b = len(B[k]); q = r['prog']; n = r['proglen']; w[k] = max(w.get(k, 0), b - (n or b))
            print(r['kind'], k[-4:], r['seed'], 'bank', b, '' if r['kind'][:4] == 'grow' else f"start {r['start'] - b:+d}", f'program {n} {n - b:+d} shared {100 * len(vals(k, q) & vals(k, B[k])) / len(vals(k, B[k])):.0f}%' if q else 'no program', r['wall'], 's', 'BELOW THE BANK' if n and n < b else '')
        c = [l for l in CL.read_text().split('\n') if l]; print('instructions below the bank', sum(w.values()), '| done', len(rd(LOG)), 'claimed', len(c), 'growth left', len(IDS) - sum(l.startswith('grow') for l in c))
