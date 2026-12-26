"""Which kinds of steps does an engine hardly ever find? Small puzzles, each made of 4 groups of one structure type; the planted length is known.
usage: python3 experiments/plant_battery.py SECS SEEDS(1-4) EXE [EXE...]"""
import random, sys, subprocess, tempfile, os, collections
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [ROOT, ROOT + '/experiments']
from exam import parse
DEEP = os.environ.get('DEEP')   # helpers of 5 steps instead of 3
class B:
    def __init__(s, r): s.r = r; s.S = [r.randrange(11, 60) for _ in range(3)]; s.V = list(dict.fromkeys(s.S)); s.n = 0; s.T = []; s.L = 10**17
    def add(s, x):
        if x not in s.V: s.V.append(x); s.n += 1
        return x
    def deep(s, bits):      # private chain of 3 steps: about `bits` bits
        r = s.r
        while True:
            a, b, c, d = (r.choice(s.base) for _ in range(4)); x = a * b; y = x + c if r.random() < .5 else x - c; z = y * d
            e, f = r.choice(s.base), r.choice(s.base)
            if y > 1 and z.bit_length() >= bits and (z + e) * f < 1 << 27: break
        s.add(x); s.add(y); s.add(z)
        if DEEP: z = s.add(s.add(z + e) * f)
        return z
def make(kind, seed):
    r = random.Random(f'{kind}{seed}'); s = B(r); s.base = list(s.V)
    for _ in range(5): a, b = r.choice(s.base), r.choice(s.base); s.base.append(s.add(a * b if r.random() < .4 and a * b < 4000 else a + b))
    for g in range(4):
        c, k, k2, c2 = (r.choice(s.base) for _ in range(4)); u = s.deep(12)
        if kind == 'square+c': s.T.append(s.add(s.add(u * u) + c))
        elif kind == 'double': s.T.append(s.add(u + u))
        elif kind == 'product': v = s.deep(12); s.T.append(s.add(u * v))
        elif kind == 'product+c': v = s.deep(12); s.T.append(s.add(s.add(u * v) + c))
        elif kind == 'sum': v = s.deep(12); s.T.append(s.add(u + v))
        elif kind == 'hub2': s.T += [s.add(s.add(u * k) + c), s.add(s.add(u * k2) + c2)]
        elif kind == 'hub3': s.T += [s.add(s.add(u * r.choice(s.base)) + r.choice(s.base)) for _ in range(3)]
        elif kind == 'two products': v = s.deep(12); w = s.deep(12); s.T += [s.add(u * v), s.add(u * w)]
        elif kind == 'quotient': w = s.add(u * k); s.T += [s.add(w + c), s.add(s.add(u * u) - c2)]
        elif kind == 'difference of products': v = s.deep(12); a, b = u * v, u * k; s.T.append(s.add(s.add(a) - s.add(b)) if a > b else s.add(s.add(b) - s.add(a)))
    assert max(s.V) < s.L; return s
KINDS = (os.environ.get('KINDS') or 'square+c,double,product,product+c,sum,hub2,hub3,two products,quotient,difference of products').split(',')
def go(j):
    k, seed, exe, secs = j; s = make(k, seed); S = list(dict.fromkeys(s.S))
    with tempfile.TemporaryDirectory() as d:
        open(d + '/p', 'w').write(f"{s.L} 48\n{len(S)} {' '.join(map(str, S))}\n{len(s.T)} {' '.join(map(str, sorted(s.T)))}\n")
        o = parse(subprocess.run([sys.executable, ROOT + '/methods/ref_gcg.py', d + '/p', '1', str(secs + 1), 'rest=1'], cwd=d, capture_output=True, text=True, env={**os.environ, 'GCG': os.path.abspath(exe)}).stdout)
    return s.n, (len(o[-1]) if o else 999)
if __name__ == '__main__':
    secs = float(sys.argv[1]); a, b = map(int, sys.argv[2].split('-')); E = sys.argv[3:]; J = [(k, s, e, secs) for k in KINDS for s in range(a, b + 1) for e in E]
    with ThreadPoolExecutor(4) as ex: R = dict(zip(J, ex.map(go, J)))
    for k in KINDS:
        print(f'{k:24s} planted {[R[k, s, E[0], secs][0] for s in range(a, b + 1)]}', *[f'{os.path.basename(e)} {[R[k, s, e, secs][1] for s in range(a, b + 1)]}' for e in E])
