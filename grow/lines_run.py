"""Paired test of growth with one line (stock) and two lines.   python3 grow/lines_run.py speed | run [SEED=235] [SECS=1605] [ids] [arms=12] | report [SEED]"""
import json, os, re, statistics as st, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R))
from santa.core import load_puzzles, read_submission, replay
from santa.bank import save_program
LOG = R / 'grow/lines_log.jsonl'; W = R / 'runs/grow'; W.mkdir(parents=True, exist_ok=True); IDS = '0482 0173 0518 0386 0172 0998 0375 0915'.split()
write = lambda p, f: Path(f).write_text(f'{p.limit} {p.registers}\n{len(p.starts)} {" ".join(map(str, p.starts))}\n{len(p.targets)} {" ".join(map(str, p.targets))}\n')
def cfg(l): c = json.loads(l); x = c.pop('cfg'); c.update(start=int(re.search(r'start (\d+)', x)[1]), set=min(map(int, re.search(r'ends ([\d ]+)', x)[1].split())), add=int(re.search(r'add (\d+)', x)[1])); return c
def one(P, k, z, secs, lines):
    p = P['scored_' + k]; f = W / f'l{lines}_{k}_{z}_{secs}'; g = Path(f'{f}.glog'); g.unlink(missing_ok=True); t = time.time(); write(p, f'{f}.txt')
    q = subprocess.run([sys.executable, str(R / 'grow/lines.py'), f'{f}.txt', str(z), str(secs), f'lines={lines}'], capture_output=True, text=True, env={**os.environ, 'GLOG': str(g)}); Path(f'{f}.err').write_text(q.stderr); L = q.stdout.split('\n'); B = []
    for i, l in enumerate(L):
        if l.startswith('P '): x = [[a.split()[0], *map(int, a.split()[1:])] for a in L[i + 1:i + 1 + int(l.split()[1])]]; assert replay(p, x) == len(x); B.append(x)
    G = [cfg(l) for l in open(g)]; F = [x for x in G if x['targets'] == len(p.targets)]; assert F and B, q.stderr[-500:]; b = min(B, key=len)
    return dict(k=k, seed=z, lines=lines, secs=secs, set=min([x['set'] for x in F] + [len(b)]), proglen=len(b), prog=b, before=len(B[0]), wall=round(time.time() - t), stages=[json.loads(l[6:]) for l in q.stderr.split('\n') if l.startswith('STAGE ')], steps=G)
def done(): return {(x['k'], x['seed'], x['lines'], x['secs']): x for x in map(json.loads, open(LOG))} if LOG.exists() else {}
def run(z='235', secs='1605', ids='', arms='12'):
    P = load_puzzles(R / 'data/puzzles.csv'); z, secs = int(z), int(secs); D = done()
    def f(j):
        try:
            x = one(P, j[0], z, secs, j[1]); open(LOG, 'a').write(json.dumps(x) + '\n'); print(j, 'set', x['set'], 'program', x['proglen'], 'wall', x['wall'], flush=True)
            B = read_submission(R / 'data/best.csv'); n = min(len(B['scored_' + j[0]]), len(read_submission(os.environ['BANK'])['scored_' + j[0]]) if 'BANK' in os.environ else 999)
            if x['proglen'] < n: print('NEW BEST', j[0], n, '->', x['proglen'], flush=True); save_program(R / 'data/best.csv', P['scored_' + j[0]], 'scored_' + j[0], x['prog'])
        except Exception as e: print('FAILED', j, repr(e)[-600:], flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(f, [(k, l) for i, k in enumerate(ids.split() or IDS) for l in ((1, 2) if i % 4 < 2 else (2, 1)) if str(l) in arms and (k, z, l, secs) not in D]))
def report(z='235', secs='1605'):
    D = done(); z, secs = int(z), int(secs); B = read_submission(R / 'data/best.csv'); d = []; pd = []
    for k in IDS:
        a, b = D.get((k, z, 1, secs)), D.get((k, z, 2, secs))
        if not (a and b): continue
        d.append(b['set'] - a['set']); pd.append(b['proglen'] - a['proglen']); ad = [sum(s['add'] for s in x['steps']) / 1e6 for x in (a, b)]
        print(k, 'bank', len(B['scored_' + k]), '| stock set', a['set'], 'program', a['proglen'], 'before the last', a['before'], '| two lines', b['set'], b['proglen'], b['before'], '|', f'{d[-1]:+d}', '| wall', a['wall'], b['wall'], 'adds M %.0f %.0f' % tuple(ad))
        print('    share best/second, stock:    ', [s['share'] for s in a['stages']]); print('    share of the lines (own best):', [s['share'] if i == 0 else s['share_lines'] for i, s in enumerate(b['stages'])], 'kept', ''.join('y' if s['kept'] else 'n' for s in b['stages'][1:]), 'swap', ''.join('y' if s['swap'] else 'n' for s in b['stages'][1:]))
    for n, v in (('sets', d), ('programs', pd)):
        if len(v) > 1: print(f'{n}: two lines minus stock {st.mean(v):+.2f} (se {st.stdev(v) / len(v)**.5:.2f}, {len(v)} pairs), shorter {sum(x < 0 for x in v)}, equal {sum(x == 0 for x in v)}')
def speed():
    p = load_puzzles(R / 'data/puzzles.csv')['scored_0849']; A = json.load(open(R / 'slope/starts.json'))['scored_0849']; assert replay(p, A) == len(A)
    def f(i):   # the P1 cooling of relay-runs: 60 s, shi 20, compact start, seed 1
        with tempfile.TemporaryDirectory() as d:
            json.dump(A, open(d + '/start.json', 'w')); write(p, d + '/p')
            q = subprocess.run([sys.executable, str(R / 'grow/ref_gcg.py'), d + '/p', '1', '60', 'rest=0', 'min=0.3', 'shi=20', 'start=' + d + '/start.json'], cwd=d, capture_output=True, text=True, env={**os.environ, 'GLOG': d + '/log'}); return cfg(open(d + '/log').read())
    with ThreadPoolExecutor(4) as e: X = list(e.map(f, range(4)))
    for x in X: print('start', x['start'], 'set', x['set'], 'adds per s', round(x['add'] / 60))
if __name__ == '__main__': dict(run=run, report=report, speed=speed)[sys.argv[1]](*sys.argv[2:])
