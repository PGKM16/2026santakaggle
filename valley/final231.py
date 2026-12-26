"""Seed 231: backbone plus random hints, one fixed recipe, 45 core minutes per structured puzzle, one core each. FIXED BEFORE THE FIRST RUN, no tuning per puzzle:
phase 1: 20 plain runs of 40 s from a neutral start (about 800 s). Backbone = helpers in 18+ of 20. Candidates = values in 3+ triads with starts + targets + helpers in 5+ of 20 that are not among those.
phase 2: until 2,700 s are over: backbone + 10 random candidates held, 16 s from a neutral start; then 6 s at shi=4 from the result with nothing held. No run result feeds back.
The bank is read only by 'show'. usage: final231.py run PUZZLE..   |   show PUZZLE.."""
import random, time
from keys_blind import degs
from mv import *
def one(x):
    k = 'scored_' + x; p = P[k]; t0 = time.time(); V = []
    for z in range(1, 21):
        r = run(dict(k=k, tag='s231', seed=231000 + z, secs=40)); r['prog'] and V.append(r['prog'])
    t1 = time.time() - t0; c = counts(p, V); F = [v for v in c if c[v] >= 18]; K = set(p.starts) | set(p.targets) | {v for v in c if c[v] >= 5}; D = degs(K, p.limit); C = sorted(w for w, n in D.items() if w not in K and n >= 3)
    print('INFO', x, 'phase 1', f'{t1:.0f}s', len(V), 'runs, lengths', sorted(map(len, V)), 'backbone', len(F), 'candidates', len(C), flush=True); i = 0
    while time.time() - t0 < 2700 - 22:
        i += 1; H = random.Random(231000 + i).sample(C, min(10, len(C))); r = run(dict(k=k, tag='h231', seed=231000 + i, secs=16, freeze=F + H, src=H, auto=1))
        if r['prog']: run(dict(k=k, tag='h231b', seed=231000 + i, secs=6, shi=4, prog=r['prog'], src=H))
    print('INFO', x, 'phase 2', i, 'runs', f'total {time.time() - t0:.0f}s', flush=True)
if sys.argv[1] == 'run':
    with ThreadPoolExecutor(4) as ex: list(ex.map(one, sys.argv[2:]))
B = read_submission(os.environ['BANK']); D = collections.defaultdict(lambda: collections.defaultdict(dict))
for r in map(json.loads, LOG.open()):
    if r['tag'] in ('s231', 'h231', 'h231b') and r['prog']: assert is_valid(P[r['k']], r['prog']); d = D[r['k'][-4:]][r['tag'][:4]]; d[r['seed']] = min(d.get(r['seed'], 999), len(r['prog']))
w = 0
for x in sys.argv[2:]:
    b = len(B['scored_' + x]); s, h = list(D[x]['s231'].values()), list(D[x]['h231'].values()); m = min(s + h, default=999); w += max(0, b - m)
    print('RES', x, 'bank', b, 'plain best', min(s, default=None), f'at bank {sum(v <= b for v in s)}/{len(s)}', '| hints best', min(h, default=None), f'at bank {sum(v <= b for v in h)}/{len(h)}', 'BELOW THE BANK' if m < b else '')
print('RES instructions below the bank', w)
