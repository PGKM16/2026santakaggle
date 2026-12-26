"""Exact smallest derivable subset of all solutions so far (scratch pool + runs/mv/log.jsonl), registers ignored. usage: grow.py PUZZLE SECS [MAXLEN over the best, default 2] [WORKERS]"""
from mv import *
from union import solve
def allp(k, extra=2):
    p = P[k]; V = pool(k) + [r['prog'] for r in map(json.loads, LOG.open()) if r['k'] == k and r['prog'] and not r['tag'].startswith('or')]; V = [values(p, g) for g in V]; b = min(map(len, V)); return [v for v in V if len(v) <= b + extra]
if __name__ == '__main__':
    k = 'scored_' + sys.argv[1]; V = allp(k, int(sys.argv[3]) if len(sys.argv) > 3 else 2); V.sort(key=len); b = len(V[0]); U = list(dict.fromkeys(v for s in V for v in s))
    print(k, 'solutions', len(V), 'distinct', len({frozenset(s) for s in V}), 'best', b, collections.Counter(map(len, V)), 'pool', len(U), flush=True)
    z = solve(P[k], U, set(V[0]), float(sys.argv[2]), workers=int(sys.argv[4]) if len(sys.argv) > 4 else 4); print('  recipes', z[4], z[0], z[1], 'bound', z[2], f'{z[5]:.0f}s')
