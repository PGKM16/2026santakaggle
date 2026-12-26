"""Side-by-side test: fair.py OUT SECONDS "seeds" "puzzles" name:script:opt,opt ... ; PAR (4) runs at a time, %k in an option = puzzle; the same call again goes on after a restart, one thread each, every program replayed by the referee and kept in runs/progs/."""
import os, subprocess, sys, tempfile, time; sys.path[:0] = ['.', 'experiments']
from concurrent.futures import ThreadPoolExecutor
from exam import puzzle, parse; from santa.core import replay
ROOT = os.getcwd(); out, secs, seeds, ks, *ms = sys.argv[1:]; os.makedirs('runs/progs', exist_ok=True); os.makedirs('runs/work', exist_ok=True)
def go(j):
    s, k, m = j; n, f, *o = m.split(':')
    if os.path.exists(out) and any(l.split()[:3] == [n, k, s] for l in open(out)): return     # done before a restart
    o = o[0].replace('%k', k).split(',') if o and o[0] else []; d = tempfile.mkdtemp(dir=ROOT + '/runs/work'); t0 = time.time(); err = open(d + '/err', 'w'); of = open(d + '/o', 'w')
    try: subprocess.run([sys.executable, f'{ROOT}/methods/{f}.py', f'{ROOT}/runs/tmp/{k}.txt', s, secs, *o], cwd=d, stdout=of, stderr=err, timeout=float(secs) * 1.2, env={**os.environ, 'GCG': os.environ.get('GCG', ROOT + '/bin/gcraw')})
    except subprocess.TimeoutExpired: pass
    best = None
    for p in parse(open(d + '/o').read()):
        try: q = replay(puzzle(k), p)
        except Exception: continue
        if q and (best is None or q < best[0]): best = q, p
    if best: open(f'runs/progs/{k}_{best[0]}_{n}_{s}_{secs}.txt', 'w').write('\n'.join(' '.join(map(str, x)) for x in best[1]) + '\n')
    e = [x for x in open(d + '/err').read().split('\n') if x.strip()]; open(out, 'a').write(f'{n} {k} {s} P {best and best[0]} | {time.time() - t0:.0f}s {e[-1][:400] if e else ""}\n')
if __name__ == '__main__':
    with ThreadPoolExecutor(int(os.environ.get('PAR', 4))) as ex: list(ex.map(go, [(s, k, m) for s in seeds.split() for k in ks.split() for m in ms]))
