"""Growth method against the stored 1600 s runs of slope/ (plan in PLAN.md, "Growth method").   python3 grow/run.py run | report"""
import json, os, re, statistics as st, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / 'slope'), str(R / 'relay')]
import relay as r
from slope import LONG, MID, SEEDS
from santa.core import load_puzzles, read_submission, replay
LOG = R / 'grow/log.jsonl'; W = R / 'runs/grow'; W.mkdir(parents=True, exist_ok=True); SECS = 1605   # grow.py keeps 5 s back
ARMS = {'B': ['fin=0.05'], 'A': ['nr=1', 'n0=1'], 'C': ['sg=10']}   # parts of the method, one change each
def one(P, k, z, secs=SECS, opt=(), name='grow'):
    p = P[k]; f = W / f'{name}_{k}_{z}_{secs}'; g = Path(f'{f}.glog'); g.unlink(missing_ok=True); t = time.time()
    Path(f'{f}.txt').write_text(f'{p.limit} {p.registers}\n{len(p.starts)} {" ".join(map(str, p.starts))}\n{len(p.targets)} {" ".join(map(str, p.targets))}\n')
    q = subprocess.run([sys.executable, str(R / 'grow/grow.py'), f'{f}.txt', str(z), str(secs), *opt], capture_output=True, text=True, env={**os.environ, 'GLOG': str(g)})
    L = q.stdout.split('\n'); B = []
    for i, l in enumerate(L):
        if l.startswith('P '): x = [[a.split()[0], *map(int, a.split()[1:])] for a in L[i + 1:i + 1 + int(l.split()[1])]]; replay(p, x); B.append(x)
    G = [json.loads(l) for l in open(g)]; fin = [x for x in G if x['targets'] == len(p.targets)]
    for x in G: c = x.pop('cfg'); x['start'] = int(re.search(r'start (\d+)', c)[1]); x['set'] = min(map(int, re.search(r'ends ([\d ]+)', c)[1].split())); x['add'] = int(re.search(r'add (\d+)', c)[1])
    b = min(B, key=len) if B else None; assert fin, q.stderr[-500:]
    return dict(k=k, tag=f'{name}_{z}_{k}', seed=z, start=G[0]['start'], set=min([x['set'] for x in fin] + ([len(b)] if b else [])), prog=b, proglen=len(b) if b else None, kept_set=0, wall=round(time.time() - t), steps=G, note=q.stderr[-400:])
def done(): return {x['tag']: x for x in map(json.loads, open(LOG))} if LOG.exists() else {}
def run():
    P = load_puzzles(r.PUZ); D = done()
    def f(j):
        try: r.save(P, one(P, *j), LOG)
        except Exception as e: print('FAILED', j, repr(e)[-600:], flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(f, [(k, z) for z in SEEDS for q in zip(LONG, MID) for k in q if f'grow_{z}_{k}' not in D]))
def arms(z='118'):
    P = load_puzzles(r.PUZ); D = done(); z = int(z)
    def f(j):
        k, a = j
        try: r.save(P, one(P, k, z, SECS, ARMS[a], 'part' + a), LOG)
        except Exception as e: print('FAILED', j, repr(e)[-600:], flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(f, [(k, a) for h in (0, 2) for a in ARMS for k in (*LONG[h:h + 2], *MID[h:h + 2]) if f'part{a}_{z}_{k}' not in D]))
def parts():
    D = done(); adds = lambda x: sum(s['add'] for s in x['steps']) / 1e6
    for a in ARMS:
        d, L = {'18': [], '15': []}, []
        for t, x in D.items():
            if t.startswith('part' + a): y = D[t.replace('part' + a, 'grow')]; assert x['wall'] < 1700; d['18' if x['k'] in LONG else '15'].append(x['set'] - y['set']); L.append((x['k'][-4:], x['set'], y['set'], x['proglen'] is not None, round(adds(x) / adds(y), 2)))
        v = d['18'] + d['15']; print(a, ARMS[a], L)
        for n, q in (('all', v), *d.items()):
            if len(q) > 1: print(f'   {n}: {st.mean(q):+.2f} (se {st.stdev(q) / len(q)**.5:.2f}, {len(q)} pairs) shorter {sum(i < 0 for i in q)} longer {sum(i > 0 for i in q)}')
def report():
    D = done(); C = {(x['k'], x['seed']): x for x in map(json.loads, open(R / 'slope/log.jsonl')) if x['cpu'] == 1600}; A = []
    for n, ks in (('18 digits', LONG), ('15 digits', MID)):
        d = []
        for k in ks:
            for z in SEEDS:
                if x := D.get(f'grow_{z}_{k}'): c = C[k, z]; d.append(x['set'] - c['set']); print(n, k[-4:], z, 'grow set', x['set'], 'program', x['proglen'], '| control set', c['set'], 'program', c['proglen'], '|', d[-1], '| wall', x['wall'], 'unplaced runs', sum(s['out'] is None or s['set'] < s['out'] - 5 for s in x['steps']), 'of', len(x['steps']))
        A += d
        if len(d) > 1: print(f'{n}: {st.mean(d):+.2f} (se {st.stdev(d) / len(d)**.5:.2f}, {len(d)} pairs)')
    if len(A) > 1: print(f'all: {st.mean(A):+.2f} (se {st.stdev(A) / len(A)**.5:.2f}, {len(A)} pairs), shorter {sum(x < 0 for x in A)} equal {sum(x == 0 for x in A)}')
if __name__ == '__main__': dict(run=run, report=report, arms=arms, parts=parts)[sys.argv[1]](*sys.argv[2:])
