"""Runs bin/poolcool on all solutions so far. usage: pc.py PUZZLE M CAP SECS COOLS SEED SH SL [EXTRA=2] [only scratch=0]"""
from grow import *
def feed(k, V): p = P[k]; U = list(dict.fromkeys(v for s in V for v in s)); f = lambda x: f"{len(x)} {' '.join(map(str, x))}\n"; return f'{p.limit}\n' + f(p.starts) + f(p.targets) + f(U)
def cool(k, V, M, cap, secs, cools, seed, sh, sl):
    r = subprocess.run(['./bin/poolcool', *map(str, (M, cap, secs, cools, seed, sh, sl))], input=feed(k, V), capture_output=True, text=True); return [list(map(int, l.split()[3:])) for l in r.stdout.splitlines()], r.stderr
if __name__ == '__main__':
    a = sys.argv; k = 'scored_' + a[1]; V = [values(P[k], g) for g in pool(k)] if len(a) > 10 and a[10] == '1' else allp(k, int(a[9]) if len(a) > 9 else 2)
    R, e = cool(k, V, int(a[2]), int(a[3]), float(a[4]), int(a[5]), int(a[6]), a[7], a[8]); print(k, 'inputs', len(V)); print(e)
