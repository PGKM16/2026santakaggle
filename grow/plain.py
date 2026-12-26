"""Controls for the growth method: single coolings through the same grow/ref_gcg.py (plan in PLAN.md).  P1 = one of 1600 s, P2 = the better of two of 800 s; compact start of slope/, shi 20.   python3 grow/plain.py run [SEED=118] | report"""
import json, os, re, statistics as st, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
import run as g
from slope import all_starts
R, LOG = g.R, g.R / 'grow/plain.jsonl'; Z = 118
def cool(p, start, seed, secs):
    with tempfile.TemporaryDirectory() as d:
        json.dump(start, open(d + '/start.json', 'w')); open(d + '/p', 'w').write(f'{p.limit} {p.registers}\n{len(p.starts)} {" ".join(map(str, p.starts))}\n{len(p.targets)} {" ".join(map(str, p.targets))}\n')
        q = subprocess.run([sys.executable, str(R / 'grow/ref_gcg.py'), d + '/p', str(seed), str(secs), 'rest=0', 'min=0.3', 'shi=20', 'start=' + d + '/start.json'], cwd=d, capture_output=True, text=True, env={**os.environ, 'GLOG': d + '/log'})
        L = q.stdout.split('\n'); b = [[a.split()[0], *map(int, a.split()[1:])] for a in L[1:1 + int(L[0].split()[1])]] if L[0].startswith('P ') else None; x = json.loads(open(d + '/log').read()); c = x['cfg']
    if b: g.replay(p, b)
    return dict(start=int(re.search(r'start (\d+)', c)[1]), set=min([*map(int, re.search(r'ends ([\d ]+)', c)[1].split())] + ([len(b)] if b else [])), prog=b, add=int(re.search(r'add (\d+)', c)[1]))
def done(): return {x['tag']: x for x in map(json.loads, open(LOG))} if LOG.exists() else {}
def run(secs=1600):
    global Z; Z = int(sys.argv[2]) if len(sys.argv) > 2 else Z; P, A = all_starts(); D = done()
    def f(j):
        k, a = j; t = time.time()
        try:
            X = [cool(P[k], A[k], Z * 1000 + i, secs // a) for i in range(a)]; b = min((x['prog'] for x in X if x['prog']), key=len, default=None)
            g.r.save(P, dict(k=k, tag=f'P{a}_{Z}_{k}', seed=Z, start=X[0]['start'], set=min(x['set'] for x in X), prog=b, proglen=len(b) if b else None, kept_set=0, wall=round(time.time() - t), sets=[x['set'] for x in X], adds=[x['add'] for x in X]), LOG)
        except Exception as e: print('FAILED', j, repr(e)[-600:], flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(f, [(k, a) for q in zip(g.LONG, g.MID) for a in (1, 2) for k in q if f'P{a}_{Z}_{k}' not in D]))
def report():
    D = done(); G = g.done(); C = {x['k']: x['set'] for x in map(json.loads, open(R / 'slope/log.jsonl')) if x['cpu'] == 1600 and x['seed'] == Z}; T = {}
    for n, ks in (('18 digits', g.LONG), ('15 digits', g.MID)):
        for k in ks:
            v = dict(grow=G[f'grow_{Z}_{k}']['set'], q8=C[k], **{f'P{a}': D[f'P{a}_{Z}_{k}']['set'] for a in (1, 2) if f'P{a}_{Z}_{k}' in D}); print(n, k[-4:], v, 'P2 runs', D.get(f'P2_{Z}_{k}', {}).get('sets')); T[n, k] = v
    for n in ('18 digits', '15 digits', ''):
        for a, b in (('grow', 'P1'), ('grow', 'P2'), ('P1', 'q8'), ('P2', 'q8'), ('grow', 'q8')):
            d = [v[a] - v[b] for (m, _), v in T.items() if n in m and a in v and b in v]
            if len(d) > 1: print(n or 'all', f'{a} - {b}: {st.mean(d):+.2f} (se {st.stdev(d) / len(d)**.5:.2f}, n {len(d)})')
if __name__ == '__main__': dict(run=run, report=report)[sys.argv[1]]()
