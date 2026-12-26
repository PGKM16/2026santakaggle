"""Seed 233: can the growth method (claude/relay-runs grow/) make good different starts? Run from a worktree of claude/relay-runs with bin/gcstep, data/puzzles.csv, runs/; env GCG = that engine, BANK = bank csv.
phase 1: grow.py, 1,600 s, one thread, seed 233, stock settings.  phase 2: q8 at shi=5, 2,000 s, seed 233, from each end at most 6 above the bank (engine gets an empty bank file).
The bank decides only 'at most 6 above' and is used in the report.   usage: grow_far.py 1 | 2 | show"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path[:0] = [os.getcwd(), 'grow', 'slope', 'relay']
import run as g
from santa.core import load_puzzles, read_submission, replay
IDS = ['scored_' + x for x in '0843 0158 0140 0415 0860 0194 0530 0407 0353 0861 0038 0587'.split()]; Z = 233
P = load_puzzles('data/puzzles.csv'); B = read_submission(os.environ['BANK']); L1, L2 = Path('runs/far1.jsonl'), Path('runs/far2.jsonl'); T = Path('runs/far'); T.mkdir(exist_ok=True)
def rd(f): return {r['k']: r for r in map(json.loads, open(f))} if f.exists() else {}
def add(f, r): open(f, 'a').write(json.dumps(r) + '\n')
def vals(k, prog):
    p = P[k]; R = dict(enumerate(p.starts)); o = set()
    for op, a, b, d in prog: x, y = R[a], R[b]; R[d] = x + y if op == '+' else x - y if op == '-' else x * y if op == '*' else x // y; o.add(R[d])
    return o - set(p.starts) - set(p.targets) - {0, 1}
def progs(out):
    cur = None
    for l in out.split('\n') + ['.']:
        x = l.split()
        if x and x[0] in '+-*/' and cur is not None: cur.append([x[0], *map(int, x[1:])])
        else:
            if cur: yield cur
            cur = [] if x and x[0] == 'R' else None
def ph1(k):
    try: r = g.one(P, k, Z); add(L1, r); print(k, 'grown set', r['set'], 'program', r['proglen'], 'bank', len(B[k]), 'wall', r['wall'], flush=True)
    except Exception as e: print('FAILED', k, repr(e)[-500:], flush=True)
def ph2(k):
    s = rd(L1)[k]['prog']; t = T / k; Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.out').unlink(missing_ok=True)
    Path(f'{t}.cfg').write_text('a deep=1 h=1 M=200 shr=0.03 shi=5 slo=0.08 plan=7 seg=24 n=8 k=2\n'); Path(f'{t}.jobs').write_text(f'J {k} 2000 {Z} {len(s)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in s))
    o = subprocess.run([os.environ['GCG'], '--puzzles', 'data/puzzles.csv', '--best', f'{t}.best', '--ref', '1000', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', '2000', '--cyc', '2000', '--repair', '100', '--cpu', '1', '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True).stdout
    v = [int(x) for p in (r'ends (\d+)', r'shrink (\d+)', r'REP unfit [1-9]\d* min (\d+)') for x in re.findall(p, o)]; V = []
    for p in progs(Path(f'{t}.out').read_text() if Path(f'{t}.out').exists() else ''):
        try: replay(P[k], p); V.append(p)
        except (ValueError, TypeError): pass
    b = min(V, key=len, default=None); add(L2, dict(k=k, start=len(s), set=min([x for x in v if x > 0], default=0), prog=b, proglen=len(b) if b else None, log=o[-4000:])); print(k, 'phase 2 start', len(s), 'program', len(b) if b else None, 'bank', len(B[k]), flush=True)
if sys.argv[1] in '12':
    D = rd(L1); todo = [k for k in IDS if k not in D] if sys.argv[1] == '1' else [k for k in IDS if k in D and k not in rd(L2) and D[k]['prog'] and D[k]['proglen'] <= len(B[k]) + 6]
    with ThreadPoolExecutor(4) as ex: list(ex.map(ph1 if sys.argv[1] == '1' else ph2, todo))
else:
    D, E = rd(L1), rd(L2); w = 0; sh = lambda k, q: f'{100 * len(vals(k, q) & vals(k, B[k])) / len(vals(k, B[k])):.0f}%'
    for k in IDS:
        if k not in D: continue
        r, e = D[k], E.get(k); b = len(B[k]); q = r['prog']; best = min([x for x in (r['proglen'], e and e['proglen']) if x], default=999); w += max(0, b - best)
        print(k[-4:], 'bank', b, '| growth set', r['set'], 'program', r['proglen'], f"{r['proglen'] - b:+d} shared {sh(k, q)}" if q else '-', '| phase 2', f"set {e['set']} program {e['proglen']} {e['proglen'] - b:+d} shared {sh(k, e['prog'])}" if e and e['prog'] else ('no program' if e else 'not run'), 'BELOW THE BANK' if best < b else '')
    print('instructions below the bank', w)
