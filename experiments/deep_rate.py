"""Hit rate of depth-6 endings: random targets of the size of the real ones over the values of a finished program without the private helpers of one of its random targets. argv BANKCSV threads n seed puzzles..."""
import random, sys; sys.path[:0] = ['.', 'experiments']
from deep_test import *
B = read_submission(sys.argv[1]); T, N, r = int(sys.argv[2]), int(sys.argv[3]), random.Random(int(sys.argv[4])); K = sys.argv[5:]
for i in range(N):
    k = K[i % len(K)]; p = puzzle(k); C = cones(p, B['scored_' + k]); x = r.choice([t for t in C if len(str(t)) == len(str(max(p.targets))) and len(C[t][0]) >= 4]); t = r.randrange(10 ** (len(str(x)) - 1), p.limit); V = C[x][1]
    H, d, e = search(p, V, t, 6, T); S = {frozenset(h) for h in H}; print(k, len(str(t)), 'digits random target', t, 'values', len(V), '| hits', len(H), 'distinct', len(S), 'new values', sorted(len(s) for s in S), '|', d, flush=True)
