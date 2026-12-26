"""Diagnosis only (uses the bank): rank of the bank-only helpers among all one-step values, by number of triads with K = starts + targets + backbone (blind, 18+ of 20) or with K + the whole scratch pool in 5+ of 20."""
from mv import *
B = read_submission('data/best.csv')
def degs(K, L):
    D = collections.Counter(); K = sorted(K)
    for i, a in enumerate(K):
        for b in K[:i + 1]:
            r = {a + b, a - b} | ({a * b} if b > 1 else set()) | ({a // b} if b > 1 and a % b == 0 else set())
            for w in r:
                if 1 < w <= L: D[w] += 1
    return D
for k in ('scored_0767', 'scored_0732', 'scored_0801', 'scored_0144'):
    p = P[k]; c = counts(p, pool(k)); b = set(values(p, B[k])) - set(p.targets); base = set(p.starts) | set(p.targets)
    for name, m in (('18+', 18), ('5+', 5), ('1+', 1)):
        K = base | {v for v in c if c[v] >= m}; D = degs(K, p.limit); S = sorted((x for w, x in D.items() if w not in K), reverse=True); import bisect
        neg = [-x for x in S]; print(k, 'K', name, len(K), 'one-step values', len(S), 'with 2+', sum(x > 1 for x in S), '3+', sum(x > 2 for x in S), '4+', sum(x > 3 for x in S), '5+', sum(x > 4 for x in S), '| wanted:', sorted(((D[v], v) for v in (b - K if m > 1 else b - set(c))), reverse=True)[:26])
