"""Triad counts of one-step values (no bank)."""
import collections
def degs(K, L):
    D = collections.Counter(); K = sorted(K)
    for i, a in enumerate(K):
        for b in K[:i + 1]:
            r = {a + b, a - b} | ({a * b} if b > 1 else set()) | ({a // b} if b > 1 and a % b == 0 else set())
            for w in r:
                if 1 < w <= L: D[w] += 1
    return D
