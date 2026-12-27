"""Repeated draws at s = 5 from grown ends near the bank (PLAN.md, "Repeated draws at s = 5").   BANK=<bank csv> python3 grow/draws.py run [LIMIT s=5000] | show | old
run: seeds 271, 1271, 2271, one seed over all seven puzzles, then the next; each run starts from the shortest program of that puzzle so far. No new run starts after LIMIT seconds; call again to go on.
Share kept: helpers of the start that are still in the engine's own best final set (FSET line), so it is known for runs without a shorter program too."""
import json, statistics as st, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import polish as p
LOG = p.R / 'grow/draws_log.jsonl'; ST = p.R / 'grow/draws_starts.json'; K = '0140 0194 0843 0861 0530 0353 0158'.split(); J = [(k, z) for z in (271, 1271, 2271) for k in K]
rd = lambda f: [json.loads(l) for l in open(f)] if f.exists() else []
def starts():
    if not ST.exists():
        C = {k: [] for k in K}; N = p.read_submission(p.os.environ['BANK'])
        for x in rd(p.LOG) + rd(p.R / 'grow/repolish_log.jsonl'): x['k'] in C and C[x['k']].append(x['prog'])
        ST.write_text(json.dumps({k: N['scored_0194'] if k == '0194' else min(C[k], key=len) for k in K}))
    return json.loads(ST.read_text())
def kept(k, log, start):
    F = [[int(v) for v in l.split()[2:]] for l in open(log) if l.startswith('FSET ')]; b = set(min(F, key=len)); h = p.vals(k, start); return len(b & h) / len(h)
def line(k, z, log, start, n, bank=None): F = sorted(int(l.split()[1]) for l in open(log) if l.startswith('FSET ')); return dict(k=k, seed=z, start=len(start), set=F[0], prog=n, kept=round(kept(k, log, start), 2), bank=bank)
def run(limit=5000):
    A = starts(); D = rd(LOG); cur = {k: min([A[k]] + [x['prog'] for x in D if x['k'] == k], key=len) for k in K}; p.B.update({'scored_' + k: min(p.B['scored_' + k], len(cur[k])) for k in K}); have = {(x['k'], x['seed']) for x in D}; t0 = time.time(); lock = {k: threading.Lock() for k in K}
    def f(j):
        k, z = j
        with lock[k]:      # a puzzle's seeds one after the other
            if time.time() - t0 > float(limit): return
            s = cur[k]; p.one(k, s, z, LOG); q = [x['prog'] for x in rd(LOG) if (x['k'], x['seed']) == j]
            if q and len(q[0]) < len(s): cur[k] = q[0]; p.B['scored_' + k] = min(p.B['scored_' + k], len(q[0]))
    with ThreadPoolExecutor(4) as e: list(e.map(f, [j for j in J if j not in have]))
    show()
def table(X):
    for x in X: print(x['k'], x['seed'], 'start', x['start'], 'set', x['set'], 'program', x['prog'], 'kept', f"{x['kept']:.0%}")
    for n, q in (('under 25 %', [x for x in X if x['kept'] < .25]), ('25-60 %', [x for x in X if .25 <= x['kept'] < .6]), ('60 % and more', [x for x in X if x['kept'] >= .6])):
        if q: print(f"kept {n}: {len(q)} runs, mean set minus start {st.mean(x['set'] - x['start'] for x in q):+.2f}, shorter than the start {sum(x['set'] < x['start'] for x in q)}, instructions {sum(max(0, x['start'] - x['set']) for x in q)}")
def show():
    A = starts(); cur = dict(A); X = []
    for x in rd(LOG): s = min([A[x['k']]] + [y['prog'] for y in rd(LOG) if y['k'] == x['k'] and y['seed'] < x['seed']], key=len); X.append(line(x['k'], x['seed'], p.T / f"{x['k']}_{x['seed']}.log", s, x['proglen']))
    if X: table(X)
def old():
    X = [line(k, 250, p.T / f'{k}.log', p.S[k]['prog'], x['proglen']) for k, x in p.done().items() if (p.T / f'{k}.log').exists()]; print('first polishing'); table(X); S = p.done(); Y = [line(x['k'], x['seed'], p.T / f"{x['k']}_{x['seed']}.log", S[x['k']]['prog'], x['proglen']) for x in rd(p.R / 'grow/repolish_log.jsonl')]; print('second polishing'); table(Y); print('together'); table(X + Y)
if __name__ == '__main__': dict(run=run, show=show, old=old)[sys.argv[1]](*sys.argv[2:])
