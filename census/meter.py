"""Meter for the large-remainder rebuild (tools/build_far.py) on REAL puzzles: valid plans per second, by kind. 4 cuts from the neutral start (shi=20, 150 s), then 4 full mixed puzzles from the
bank program of 1bcfd83 (shi=20, 300 s: melts most of it). Settings q8 as everywhere, far=4.    python3 census/meter.py run [CFG] | report"""
import re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R)); sys.path.insert(0, str(R / 'relay')); W = R / 'runs/census'; B = R / 'runs/bench'
CUT = [f'scored_{x}_10' for x in ('0281', '0318', '0481', '0765')]; MIX = ['scored_' + x for x in ('0849', '0573', '0397', '0915')]
def go(j):
    k, puz, prog, secs, far = j; t = W / f'meter_{k}_{far.replace("=", "")}'; Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.cfg').write_text(f'q8 deep=1 h=1 M=200 shi=20 slo=0.08 shr=0.03 plan=7 n=8 seg=24 k=2 rlim=-9999 {far}\n')
    Path(f'{t}.jobs').write_text(f'J {k} {secs} 227 {len(prog)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in prog))
    q = subprocess.run([str(R / 'bin/gcfar'), '--puzzles', str(puz), '--best', f'{t}.best', '--ref', '1000', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--repair', '0.1', '--cpu', '1', '--rb', '0.5', '--cfg', f'{t}.cfg'], capture_output=True, text=True)
    Path(f'{t}.log').write_text(q.stdout + q.stderr); print(k, 'start', len(prog), flush=True)
def run(far='far=4'):
    import relay as r
    A = r.bank('1bcfd83'); J = [(k, B / f'{k}.csv', [x.split() for x in open(B / f'{k}.start')], 150, far) for k in CUT] + [(k, R / 'data/puzzles.csv', A[k], 300, far) for k in MIX]
    J = [(k, p, [(o, int(a), int(b), int(d)) for o, a, b, d in g], s, f) for k, p, g, s, f in J]
    with ThreadPoolExecutor(4) as e: list(e.map(go, J))
def report():
    N = {3: 'nearest S1', 4: 'w*k near', 5: 'S1*S1 near', 7: 'divisor form', 8: 'FAR', 9: 'S1*S1 at y'}
    for t in sorted(W.glob('meter_*.log')):
        s = t.read_text(); l = next(x for x in s.split('\n') if x.startswith('  RB')); v = l.split('valid/Mcycles')[1].split(' far lookups')[0]; ex = l.split('far lookups')[1]
        hz = 2.5e3; print(t.stem, 'set', min((len(x.split()) - 2 for x in s.split('\n') if x.startswith('FSET')), default=None), '| lookups', ex.split()[0], 'solutions', ex.split()[2])
        H = {int(a): b for a, b in re.findall(r' (\d):(\S+)', ex)}
        for a, n, c in re.findall(r'(\d):(\d+)/(\d+)', v):
            if int(a) in N: print(f'    {N[int(a)]:14} valid plans {int(n):8}  Mcycles {int(c):8}  per Gcycle {1000 * int(n) / max(1, int(c)):9.1f}   hit/accepted/gain {H[int(a)]}')
if __name__ == '__main__': dict(run=run, report=report)[sys.argv[1]](*sys.argv[2:])
