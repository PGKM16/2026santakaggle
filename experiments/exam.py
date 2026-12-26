"""Automatic examiner for new search methods (docs/NEW_METHODS.md).
A method is methods/<file>.cpp (or .py): argv = puzzle file, seed, seconds, key=value options. It prints programs ("P n", n lines "op i j d", "E");
the last complete one that replay accepts counts. It sees only the puzzle row. One thread per job, killed at the limit + 1 s.
  python3 experiments/exam.py run NAME --src methods/x.cpp --idea "..." --parent OLD --opt "a=1" --puzzles 0732,0767 --seeds 1-2 --secs 60
  python3 experiments/exam.py show"""
import argparse, collections, hashlib, json, os, resource, statistics as st, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from santa.core import load_puzzles, replay
LOG = ROOT / 'experiments/exam_log.jsonl'; BIN = ROOT / 'bin'; lock = threading.Lock()
BANK = {'0732': 106, '0767': 99, '0801': 90, '0144': 103, '0281c': 63, '0318c': 63, '0481c': 64, '0765c': 67}   # c = cut to 10 targets
P = load_puzzles(ROOT / 'data/puzzles.csv')
def puzzle(k):
    if k[-1] != 'c': return P['scored_' + k]
    import random
    p = P['scored_' + k[:-1]]; T = list(p.targets); random.Random(p.id).shuffle(T); return replace(p, id=p.id + '_10', targets=tuple(sorted(T[:10])))
def build(src):
    src = Path(src)
    if src.suffix == '.py': return [sys.executable, '-I', str(src.resolve())]
    h = hashlib.md5(src.read_bytes() + (ROOT / 'methods/common.h').read_bytes()).hexdigest()[:10]; BIN.mkdir(exist_ok=True); exe = BIN / f'{src.stem}_{h}'
    if not exe.exists(): subprocess.run(['g++', '-O3', '-march=native', '-std=c++20', '-w', '-o', str(exe), str(src)], check=True)
    return [str(exe)]
def parse(txt):
    out, cur = [], None
    for l in txt.split('\n'):
        w = l.split()
        if not w: continue
        if w[0] == 'P': cur = []
        elif w[0] == 'E' and len(w) == 1:
            if cur is not None: out.append(cur)
            cur = None
        elif cur is not None and len(w) == 4: cur.append([w[0], int(w[1]), int(w[2]), int(w[3])])
    return out
def job(cmd, a, k, seed):
    p = puzzle(k)
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / 'p.txt'; f.write_text(f'{p.limit} {p.registers}\n{len(p.starts)} {" ".join(map(str, p.starts))}\n{len(p.targets)} {" ".join(map(str, p.targets))}\n')
        t = time.time()
        with open(Path(d) / 'o', 'w+') as o, open(Path(d) / 'e', 'w+') as e:
            q = subprocess.Popen(cmd + [str(f), str(seed), str(a.secs)] + a.opt.split(), stdout=o, stderr=e, cwd=d, env={'PATH': os.environ['PATH'], 'OMP_NUM_THREADS': '1'})
            try: q.wait(a.secs + 1)
            except subprocess.TimeoutExpired: q.kill(); q.wait()
            used = time.time() - t; o.seek(0); e.seek(0); progs = parse(o.read()); err = e.read()
    best = None
    for x in progs:
        try: n = replay(p, x)
        except ValueError as z: err += f'\nINVALID {z}'; continue
        if best is None or n < len(best): best = x
    r = dict(method=a.name, idea=a.idea, parent=a.parent, src=str(a.src), opt=a.opt, puzzle=k, seed=seed, limit=a.secs, secs=round(used, 1), len=len(best) if best else None, over=len(best) - BANK[k] if best else None)
    if best and len(best) <= BANK[k]: r['prog'] = best
    with lock:
        LOG.open('a').write(json.dumps(r) + '\n'); print(k, seed, r['len'], 'bank', BANK[k], '| ' + ' / '.join(err.strip().split('\n')[-a.tail:]), flush=True)
def span(s): return [int(y) for x in s.split(',') for y in (range(int(x.split('-')[0]), int(x.split('-')[1]) + 1) if '-' in x else [x])]
def show(filt=None):
    G = collections.OrderedDict()
    for r in map(json.loads, LOG.open()): G.setdefault((r['method'], r['opt'], r['limit']), collections.defaultdict(list))[r['puzzle']].append(r['over'])
    for k, v in G.items():
        if filt and filt not in k[0]: continue
        print(f'{k[0]:14s} {k[2]:5.0f}s {k[1]:30s}', '  '.join(f'{p}: ' + (f'{st.mean([x for x in o if x is not None]):+.1f} [{" ".join("-" if x is None else f"{x:+d}" for x in o)}]' if any(x is not None for x in o) else 'none') for p, o in v.items()))
if __name__ == '__main__':
    q = argparse.ArgumentParser(); q.add_argument('cmd', choices=['run', 'show']); q.add_argument('name', nargs='?'); q.add_argument('--src'); q.add_argument('--idea', default=''); q.add_argument('--parent', default=''); q.add_argument('--opt', default='')
    q.add_argument('--puzzles', default='0732,0767'); q.add_argument('--seeds', default='1-2'); q.add_argument('--secs', type=float, default=60); q.add_argument('--jobs', type=int, default=4); q.add_argument('--tail', type=int, default=1); q.add_argument('--quiet', action='store_true'); a = q.parse_args()
    if a.cmd == 'show': show(a.name); sys.exit()
    cmd = build(a.src)
    with ThreadPoolExecutor(min(4, a.jobs)) as ex: list(ex.map(lambda j: job(cmd, a, *j), [(k, s) for s in span(a.seeds) for k in a.puzzles.split(',')]))
    if not a.quiet: show(a.name)
