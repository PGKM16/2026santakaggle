"""Exp M31c: growth with stock settings (methods/grow.py of claude/new-methods 1b123a1: q=4 nr=4 fin=0.35 a0=0.2), 1,600 s, then q8 polishing (experiments/polish_grown.py, 2,000 s, seed 1000 + SEED)
of every end at most NEAR above data/best.csv, 4 cores, polishing first. No job starts that could not end within LIMIT seconds; run again to go on.
python3 experiments/grow_queue.py M31DIR SEED LIMIT ID..   (M31DIR: copy of claude/new-methods with bin/gcraw, runs/tmp/ID.txt)"""
import json, shutil, subprocess, sys, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import *
D, seed, limit, ids = Path(sys.argv[1]), sys.argv[2], float(sys.argv[3]), sys.argv[4:]; NEAR = 1; G, P2 = 1600, 2000; t0 = time.time(); lock = threading.Lock()
B = {k: len(v) for k, v in read_submission('data/best.csv').items()}; LOG = Path('data/polish_grown.jsonl')
end = lambda x: next((int(f.name.split('_')[1]) for f in Path('runs/grown').glob(f'{x}_*_{seed}_{G}.txt')), None)
done = {(r['k'][-4:], r['seed']) for r in map(json.loads, LOG.open())}; near = lambda x: end(x) - B['scored_' + x] <= NEAR
pol = [x for x in ids if end(x) and near(x) and (x, 1000 + int(seed)) not in done]; gro = [x for x in ids if not end(x)]; far = set()
def work():
    while True:
        with lock:
            t = limit - (time.time() - t0)
            if pol and t > P2 + 60: j = 'p', pol.pop(0)
            elif gro and t > G + 60: j = 'g', gro.pop(0)
            elif t > P2 + 60 and (F := sorted((end(y) - B['scored_' + y], y) for y in ids if end(y) and not near(y) and y not in far and (y, 1000 + int(seed)) not in done)): j = 'p', F[0][1]; far.add(F[0][1])     # idle core: nearest of the farther ends
            else: return
        x = j[1]
        if j[0] == 'g':
            subprocess.run([sys.executable, 'experiments/fair.py', 'runs/m31c.txt', str(G), seed, x, 'stock:grow'], cwd=D)
            for f in (D / 'runs/progs').glob(f'{x}_*_stock_{seed}_{G}.txt'): shutil.copy(f, 'runs/grown/')
            e = end(x); print(x, 'bank', B['scored_' + x], 'grown', e, '%+d' % (e - B['scored_' + x]) if e else 'NONE', flush=True)
            if e and near(x):
                with lock: pol.append(x)
        else: subprocess.run([sys.executable, 'experiments/polish_grown.py', 'run', str(P2), str(1000 + int(seed)), x], stdout=subprocess.DEVNULL); r = [r for r in map(json.loads, LOG.open()) if r['k'][-4:] == x][-1]; print(x, 'bank', r['bank'], 'polished', r['start'], '->', r['end'], flush=True)
W = [threading.Thread(target=work) for _ in range(4)]; [w.start() for w in W]; [w.join() for w in W]; print('left: polish', pol, 'grow', gro)
