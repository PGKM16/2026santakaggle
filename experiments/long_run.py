"""One cooling of many hours per puzzle, in pieces: bin/gclong (tools/build_long.py) saves its state after every copy of every step; this script goes on from there.
  python3 experiments/long_run.py go JOBS [LIMIT=6900]   JOBS = json list of {"id","local":seconds,"seed","shi", optional "prog"}; one core per job; stops all runs after LIMIT s of wall time
  python3 experiments/long_run.py show JOBS
States: runs/long/<id>_<seed>.ck (copied to data/long/ for git, so a new container can go on). Finished runs go to runs/popjobs.jsonl, wins to data/best.csv."""
import json, os, re, shutil, subprocess, sys, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(Path(__file__).resolve().parent))
from santa.core import load_puzzles, read_submission, replay, write_submission
D, G = Path('runs/long'), Path('data/long'); D.mkdir(parents=True, exist_ok=True); G.mkdir(parents=True, exist_ok=True); lock = threading.Lock()
def progs(out):   # from experiments/popscreen.py of beautiful-tesla
    cur = None
    for l in out.split("\n") + ["."]:
        x = l.split()
        if x and x[0] in ("+", "-", "*", "/") and cur is not None: cur.append([x[0], *map(int, x[1:])])
        else:
            if cur: yield cur
            cur = [] if x and x[0] == "R" else None
def name(j): return f"{j['id']}_{j['seed']}"
def state(j):
    f = D / f'{name(j)}.ck'
    if not f.exists(): return None
    L = f.read_text().split('\n'); h = L[0].split(); return dict(sec=float(h[1]), step=int(h[2]), copy=int(h[3]), len=[int(x.split()[0]) for x in L[1:1 + int(h[4])]])
def win(P, k, p):
    with lock:
        B = read_submission('data/best.csv')
        try: replay(P[k], p)
        except (ValueError, TypeError, IndexError): return
        if len(p) < len(B[k]): print('WIN', k, len(B[k]), '->', len(p), flush=True); B[k] = p; write_submission('data/best.csv', P, B)
def run(P, j, end):
    k, t = j['id'], D / name(j); fin = Path(f'{t}.done')
    if fin.exists(): return
    if not Path(f'{t}.ck').exists() and (G / f'{name(j)}.ck').exists():
        for e in ('.ck', '.ck.prog', '.start'):
            if (G / f'{name(j)}{e}').exists(): shutil.copy(G / f'{name(j)}{e}', f'{t}{e}')
    sf = Path(f'{t}.start')   # the start program stays the same over all pieces
    if not sf.exists(): sf.write_text(json.dumps(j.get('prog') or read_submission('data/best.csv')[k]))
    g = json.loads(sf.read_text()); a = Path(f'{t}.n'); n = int(a.read_text()) if a.exists() else 0; a.write_text(str(n + 1)); S = j['local']
    Path(f'{t}.cfg').write_text(f"a deep=1 h=1 M=200 shr=0.03 shi={j.get('shi', 5)} slo=0.08 plan=7 seg=24 n=8 k=2{' fr1=1' if j.get('fr1') else ''}\n"); Path(f'{t}.out').unlink(missing_ok=True)
    Path(f'{t}.jobs').write_text(f"J {k} {S} {j['seed'] + 1000 * n} {len(g)}\n" + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    with open(f'{t}.log', 'a') as L:
        q = subprocess.Popen([os.environ.get('GCL_EXE', 'bin/gclong'), '--puzzles', 'data/puzzles.csv', '--best', 'data/best.csv', '--ref', '1000', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(S), '--cyc', str(S), '--repair', str(min(600, max(3, S // 20))),
            '--cpu', '1', '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], stdout=L, stderr=L, env=dict(os.environ, GCL_CK=str(D), GCL_TAG=str(j['seed'])))
        try: q.wait(max(1, end - time.time()))
        except subprocess.TimeoutExpired: q.kill(); q.wait()
    if q.returncode == 0 and Path(f'{t}.out').exists():
        o, out = Path(f'{t}.log').read_text(), Path(f'{t}.out').read_text(); v = [int(x) for p in (r'ends (\d+)', r'shrink (\d+)', r'REP unfit [1-9]\d* min (\d+)') for x in re.findall(p, o)]; v = [x for x in v if x > 0]
        with lock: open('runs/popjobs.jsonl', 'a').write(json.dumps(dict(k=k, secs=S, seed=j['seed'], set=min(v) if v else 0, cfg=dict(n=8, kf=.25, seg=24, shi=j.get('shi', 5), slo=.08), start=len(g), long=n + 1, out=out, log=o[-3000:])) + '\n')
        fin.write_text(str(min(v) if v else 0)); print('finished', k, 'set', min(v) if v else 0, 'start', len(g), flush=True)
        for p in progs(out): win(P, k, p)
    elif q.returncode != -9: print('ERROR', k, 'exit code', q.returncode, flush=True)
    f = Path(f'{t}.ck.prog')
    if f.exists(): win(P, k, [[x[0], *map(int, x[1:])] for x in map(str.split, f.read_text().split('\n')[1:]) if x])
    for e in ('.ck', '.ck.prog', '.start'):
        if Path(f'{t}{e}').exists(): shutil.copy(f'{t}{e}', G / f'{name(j)}{e}')
if __name__ == '__main__':
    J = json.load(open(sys.argv[2])); P = load_puzzles('data/puzzles.csv')
    if sys.argv[1] == 'go':
        end = time.time() + (float(sys.argv[3]) if len(sys.argv) > 3 else 6900); Q = list(J)
        def work():   # GCL_PAR runs at a time (default: all); a run that no longer fits goes on in the next piece
            while time.time() < end - 30:
                with lock: j = Q.pop(0) if Q else None
                if j is None: return
                run(P, j, end)
        T = [threading.Thread(target=work) for _ in range(int(os.environ.get('GCL_PAR', len(J))))]; [x.start() for x in T]; [x.join() for x in T]
    B = read_submission('data/best.csv')
    for j in J: print(j['id'], 'bank', len(B[j['id']]), 'done' if (D / f'{name(j)}.done').exists() else '', state(j))
