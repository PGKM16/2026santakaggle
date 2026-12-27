"""Growth from nothing (grow/ of claude/relay-runs) and polishing (q8 through experiments/chain_runs.py) in one queue; polishing goes first. Goes on after a stop: finished puzzles are skipped.
  python3 experiments/grow_queue.py CHECKOUT NAME SEED IDS [NEAR=1] [IDS4=] [WAIT_PIDS]
Growth: 1605 s, seed SEED -> data/grow/grow_NAME.jsonl. Polish: shi=5, 2000 s, seed SEED + 1000, from every grown program at most NEAR above the bank of that moment (4 for IDS4) -> data/grow/polish_NAME.jsonl.
Shorter valid programs go to data/best.csv and are pushed at once. WAIT_PIDS a,b: the fourth worker starts when process a has ended, the third when b has. GROW_ORDER=size: see tools/patch_grow_size.py."""
import json, os, subprocess, sys, threading, time
from pathlib import Path
R = Path(__file__).resolve().parents[1]; os.chdir(R); C = Path(sys.argv[1]).resolve(); NAME, Z, K = sys.argv[2], int(sys.argv[3]), sys.argv[4].split(',')
NEAR = int(sys.argv[5]) if len(sys.argv) > 5 else 1; FAR = sys.argv[6].split(',') if len(sys.argv) > 6 else []; PID = [int(x) for x in sys.argv[7].split(',')] if len(sys.argv) > 7 else []
sys.path.insert(0, str(R / 'experiments')); import chain_runs as c
sys.path.insert(0, str(C / 'grow')); import run as g
P = c.P; G, F = R / f'data/grow/grow_{NAME}.jsonl', R / f'data/grow/polish_{NAME}.jsonl'; mu = threading.Condition(); busy = [0]
MSG = 'New best programs from growth, {}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01RJ5rxNwrvR9LqXcCQxuv58'
def rows(f): return [json.loads(l) for l in open(f)] if f.exists() else []
def blen(k):
    with c.lock: return len(c.read_submission('data/best.csv')[k])
def near(k, n): return n - blen(k) <= (4 if k[-4:] in FAR else NEAR)
Dg, Dp = {x['k']: x for x in rows(G)}, {x['k'] for x in rows(F)}
grow = ['scored_' + q for q in K if 'scored_' + q not in Dg]; pol = [(k, x['prog']) for k, x in Dg.items() if k not in Dp and x['prog'] and near(k, len(x['prog']))]
def push():
    with mu:
        subprocess.run(['git', 'add', '-f', 'data/best.csv', *map(str, (f for f in (G, F) if f.exists()))]); subprocess.run(['git', 'commit', '-qm', MSG.format(NAME), '--', 'data/best.csv', *map(str, (f for f in (G, F) if f.exists()))]); subprocess.run(['git', 'push', '-q', 'origin', 'claude/elegant-euler-zhbik0'])
def dogrow(k):
    x = g.one(P, k, Z, 1605); p = x['prog']; w = False
    with c.lock:
        open(G, 'a').write(json.dumps(x) + '\n'); B = c.read_submission('data/best.csv'); b = len(B[k])
        print(time.strftime('%H:%M'), 'grown', k, len(p) if p else None, 'set', x['set'], 'bank', b, flush=True)
        if p:
            c.replay(P[k], p)
            if len(p) < b: print('WIN', k, b, '->', len(p), flush=True); B[k] = p; c.write_submission('data/best.csv', P, B); w = True
    if w: push()
    if p and near(k, len(p)):
        with mu: pol.append((k, p)); mu.notify_all()
def dopol(k, p):
    b = blen(k); print(time.strftime('%H:%M'), 'polish', k, len(p), 'bank', b, flush=True); c.run((k, dict(id=k, seed=Z + 1000, secs=2000, shi=5, prog=p), str(F)))
    if blen(k) < b: push()
def worker(i):
    while 3 - i < len(PID) and Path(f'/proc/{PID[3 - i]}').exists(): time.sleep(5)
    while True:
        with mu:
            while not pol and not grow and busy[0]: mu.wait()
            if not pol and not grow: mu.notify_all(); return
            f, a = (dopol, pol.pop(0)) if pol else (dogrow, (grow.pop(0),)); busy[0] += 1
        try: f(*a)
        except Exception as e: print('FAILED', a[0], repr(e)[-500:], flush=True)
        with mu: busy[0] -= 1; mu.notify_all()
T = [threading.Thread(target=worker, args=(i,)) for i in range(4)]; [t.start() for t in T]; [t.join() for t in T]; print('ALL DONE', time.strftime('%H:%M'), flush=True)
