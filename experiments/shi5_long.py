"""Exp M30: arm C of exp M29 (shi=5 from the bank program, 1,200 s of CPU, n=8, bin/gcset) on independent puzzles with 18 digit targets that never had a run at shi=5 or below.
List of the coordination session without the 5 mixed ones and 0129 (had one), shuffled with random.Random(232). Start: runs/bank460.csv = data/best.csv of commit "0203 at 186" (123,460).
usage: python3 experiments/shi5_long.py run FROM TO [SECS [ID..]] | show       log data/shi5_long.jsonl (no values), sets and programs runs/shi5/"""
import collections, json, random, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
a = sys.argv[1:]; sys.argv = ['x', 'lib']; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import partial_restart as pr
from santa.core import *
L = '0002 0020 0031 0051 0058 0060 0067 0069 0087 0094 0107 0129 0146 0163 0165 0167 0168 0183 0218 0249 0255 0258 0269 0279 0306'.split(); random.Random(232).shuffle(L); L.remove('0129'); assert len(L) == 24
P = pr.P; SEED = 232; LOG = Path('data/shi5_long.jsonl'); W = Path('runs/shi5'); W.mkdir(exist_ok=True); lock = threading.Lock(); B = read_submission('runs/bank460.csv')
def one(j):
    x, secs = j; k = 'scored_' + x; p = P[k]; V = set(values_of(p, B[k])) - set(p.starts); b = len(B[k]); H = V - set(p.targets)
    s, g = pr.engine(p, V, f'c{SEED}_{x}_{secs}', secs, 5, 'n=8 seg=24', SEED, 60); s = sorted((pr.prune(p, y, set()) for y in s), key=len); json.dump(dict(k=k, sets=[sorted(y) for y in s], prog=g), open(W / f'{x}_{secs}.json', 'w'))
    d = dict(k=k, shi=5, secs=secs, seed=SEED, bank=b, sets=[len(y) for y in s], new=[len(y - V) for y in s], helpers=len(H), proglen=len(g) if g else None)
    with lock: print(d, flush=True); LOG.open('a').write(json.dumps(d) + '\n')
def show():
    R = [json.loads(l) for l in LOG.open()]; G = collections.Counter(); w = 0
    for r in R: x = r['sets'][0] - r['bank']; G[r['secs'], x] += 1; q = r['proglen'] or 999; w += max(0, r['bank'] - q); e = sorted(n for y, n in zip(r['sets'], r['new']) if y == r['bank']); print(r['k'][-4:], r['secs'], 'bank', r['bank'], 'best set %+d' % x, 'program', r['proglen'], 'copies', [y - r['bank'] for y in r['sets']], 'at bank length: new values', e, 'of', r['helpers'])
    for t in sorted({r['secs'] for r in R}): Q = [r for r in R if r['secs'] == t]; print(t, 's:', len(Q), 'runs, mean best set %+.2f' % (sum(r['sets'][0] - r['bank'] for r in Q) / len(Q)), 'puzzles ending at the bank with another set', sum(any(y == r['bank'] and n for y, n in zip(r['sets'], r['new'])) for r in Q), dict((x, c) for (s, x), c in sorted(G.items()) if s == t))
    print('instructions below the bank (programs)', w)
if a[0] == 'run':
    secs = int(a[3]) if len(a) > 3 else 1200; D = {(r['k'][-4:], r['secs']) for r in map(json.loads, LOG.open())} if LOG.exists() else set()
    with ThreadPoolExecutor(4) as e: list(e.map(one, [(x, secs) for x in (a[4:] or L[int(a[1]):int(a[2])]) if (x, secs) not in D]))
show()
