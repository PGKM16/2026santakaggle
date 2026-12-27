"""Polishing of growth ends (method of phase 2 in fresh/grow_far.py of claude/dreamy-heisenberg-soyyhj): population cooling q8, shi=5, 2000 s, from the best program of each growth run at most 6 above the bank, nearest first.
  BANK=<bank csv> python3 grow/polish.py run | show     The engine gets an empty bank file; the bank decides only what is polished and what is a new best."""
import json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R))
from santa.core import load_puzzles, read_submission, replay
from santa.bank import save_program
G, Z, SECS = 243, 250, 2000; LOG = R / 'grow/polish_log.jsonl'; T = R / 'runs/polish'; T.mkdir(parents=True, exist_ok=True)
P = load_puzzles(R / 'data/puzzles.csv'); B = {k: len(p) for k, p in read_submission(os.environ['BANK']).items()}
S = {x['k']: x for x in map(json.loads, open(R / 'grow/lines_log.jsonl')) if x['seed'] == G and x['lines'] == 1}; done = lambda: {x['k']: x for x in map(json.loads, open(LOG))} if LOG.exists() else {}
gap = lambda k: S[k]['proglen'] - B['scored_' + k]; K = sorted((k for k in S if gap(k) <= 6), key=lambda k: (gap(k), k))
OTHER = {'0843': -3, '0194': -1, '0587': 0, '0407': 0, '0158': 0, '0530': 1, '0353': 2, '0861': 3, '0860': 4, '0140': 2, '0038': 3}   # seed 233 after polishing, minus the bank 123,456 (dreamy-heisenberg)
BANK0 = {'0843': 132, '0158': 136, '0140': 146, '0415': 138, '0860': 127, '0194': 140, '0530': 142, '0407': 143, '0353': 133, '0861': 141, '0038': 131, '0587': 133}
def vals(k, prog):
    r = dict(enumerate(P['scored_' + k].starts)); o = set()
    for op, a, b, d in prog: x, y = r[a], r[b]; r[d] = x + y if op == '+' else x - y if op == '-' else x * y if op == '*' else x // y; o.add(r[d])
    return o - set(P['scored_' + k].starts) - set(P['scored_' + k].targets) - {0, 1}
def progs(out):
    cur = None
    for l in out.split('\n') + ['.']:
        x = l.split()
        if x and x[0] in '+-*/' and cur is not None: cur.append([x[0], *map(int, x[1:])])
        else:
            if cur: yield cur
            cur = [] if x and x[0] == 'R' else None
def one(k, s=None, Z=Z, LOG=LOG):
    try:
        s = s or S[k]['prog']; assert replay(P['scored_' + k], s) == len(s); t = T / f'{k}_{Z}'; Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.out').unlink(missing_ok=True); t0 = time.time()
        Path(f'{t}.cfg').write_text('a deep=1 h=1 M=200 shr=0.03 shi=5 slo=0.08 plan=7 seg=24 n=8 k=2\n'); Path(f'{t}.jobs').write_text(f'J scored_{k} {SECS} {Z} {len(s)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in s))
        o = subprocess.run([str(R / 'bin/gcstep'), '--puzzles', str(R / 'data/puzzles.csv'), '--best', f'{t}.best', '--ref', '1000', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(SECS), '--cyc', str(SECS), '--repair', '100', '--cpu', '1', '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True).stdout
        assert re.search(rf'start {len(s)} ', o), 'engine started from another length'; Path(f'{t}.log').write_text(o); v = [int(x) for p in (r'ends (\d+)', r'shrink (\d+)', r'REP unfit [1-9]\d* min (\d+)') for x in re.findall(p, o)]; V = [s]
        L = [[l[i:i + 4] for i in range(0, len(l), 4)] for l in (x.split()[2:] for x in o.split('\n') if x.startswith('FPROG '))]; L = [[[a[0], *map(int, a[1:])] for a in p] for p in L]
        for p in [*progs(Path(f'{t}.out').read_text() if Path(f'{t}.out').exists() else ''), *L]:
            try: replay(P['scored_' + k], p); V.append(p)
            except (ValueError, TypeError, IndexError): pass
        b = min(V, key=len); x = dict(k=k, seed=Z, start=len(s), set=min([a for a in v if a > 0], default=0), prog=b, proglen=len(b), wall=round(time.time() - t0)); open(LOG, 'a').write(json.dumps(x) + '\n'); print(k, 'start', len(s), 'set', x['set'], 'program', len(b), 'bank', B['scored_' + k], 'wall', x['wall'], flush=True)
        if len(b) < B['scored_' + k]: print('NEW BEST', k, B['scored_' + k], '->', len(b), flush=True); save_program(R / 'data/best.csv', P['scored_' + k], 'scored_' + k, b)
    except Exception as e: print('FAILED', k, repr(e)[-500:], flush=True)
def show():
    D = done(); w = []
    for k in K:
        if k not in D: continue
        x = D[k]; a = vals(k, x['prog']); c = vals(k, S[k]['prog']); w.append((x['proglen'] - BANK0[k], OTHER.get(k))); print(k, 'bank before', BANK0[k], 'now', B['scored_' + k], '| growth', S[k]['proglen'], '| polished set', x['set'], 'program', x['proglen'], f'{w[-1][0]:+d}', '| seed 233 polished', OTHER.get(k), '| helpers kept from its own start', f'{len(a & c) / len(c):.0%}')
    q = [x for x in w if x[1] is not None]; print('pairs', len(q), 'mean', round(sum(x[0] for x in q) / len(q), 2), 'seed 233', round(sum(x[1] for x in q) / len(q), 2), '| below the bank before seed 233:', sum(max(0, -x[0]) for x in w), 'instructions; seed 233:', sum(max(0, -x[1]) for x in q))
if __name__ == '__main__':
    if sys.argv[1] == 'run':
        D = done(); print('to polish', [(k, gap(k)) for k in K if k not in D], 'left out', [(k, gap(k)) for k in S if k not in K], flush=True)
        with ThreadPoolExecutor(4) as e: list(e.map(one, [k for k in K if k not in D]))
    show()
