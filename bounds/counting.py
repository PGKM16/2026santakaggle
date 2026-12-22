"""Rigorous counting (first-moment) lower bound for random targets, unlimited registers.

A non-redundant program of length L for n targets is a DAG with s start nodes, n labelled target nodes and a = L-n
unlabelled auxiliary nodes, every auxiliary used at least once, each derived node = one of c(k) results of the k other
available nodes.  c(k) = 4*C(k,2) + 2k + 1: per unordered pair a+b, |a-b|, a*b and at most one exact quotient;
per single value 2a and a*a; and the constant 1 = a/a.
Fixing the starts, a DAG evaluates to ONE n-tuple of target values.  If the targets are i.i.d. uniform on D integers,
    P(optimum <= L)  <=  sum_{L' <= L} H(n, L'-n) / ((L'-n)! * D^n)
where H counts labelled DAGs without unused auxiliaries.  No assumption on registers, values or search method.

H is computed exactly (as big integers) by inclusion-exclusion over sinks:
    G(m)   = sum_{j>=1} (-1)^(j+1) C(m,j) c(m-j+s)^j G(m-j)          labelled DAGs on m derived nodes
    H(n,a) = sum_j (-1)^j C(a,j) c(n+a-j+s)^j G(n+a-j)
"""
from __future__ import annotations
from functools import lru_cache
from math import comb, factorial, log2


def c4(k: int) -> int:
    return 4 * (k * (k - 1) // 2) + 2 * k + 1


def big_log2(x: int) -> float:
    if x <= 0:
        return float("-inf")
    b = x.bit_length()
    return log2(x >> max(0, b - 60)) + max(0, b - 60)


class Counter:
    """cfun must return an int; to use a fractional c, scale it (see scale_bits)."""
    def __init__(self, s: int, cfun=c4, scale: int = 1):
        self.s, self.c, self.scale = s, cfun, scale
        self.G = [1]

    def g(self, m: int) -> int:
        while len(self.G) <= m:
            M = len(self.G)
            tot = 0
            for j in range(1, M + 1):
                if M - j + self.s == 0:
                    continue
                t = comb(M, j) * self.c(M - j + self.s) ** j * self.G[M - j]
                tot += t if j & 1 else -t
            self.G.append(tot)
        return self.G[m]

    def log2_structures(self, n: int, a: int) -> float:
        """log2 of H(n,a)/a! : DAGs with n labelled targets and a unlabelled, all used, auxiliaries."""
        tot = 0
        for j in range(a + 1):
            t = comb(a, j) * self.c(n + a - j + self.s) ** j * self.g(n + a - j)
            tot += -t if j & 1 else t
        return big_log2(tot) - big_log2(factorial(a)) - (n + a) * log2(self.scale)


def lower_bound(n, bits_total, s, eps_bits=20.0, counter=None):
    """Smallest L with P(optimum <= L) > 2^-eps_bits possible, i.e. optimum >= L with prob >= 1 - 2^-eps_bits."""
    C = counter or Counter(s)
    acc, a = float("-inf"), 0
    while True:
        x = C.log2_structures(n, a) - bits_total
        hi, lo = max(acc, x), min(acc, x)
        acc = hi + log2(1 + 2 ** max(lo - hi, -1000)) if hi > float("-inf") else hi
        if acc > -eps_bits:
            return n + a
        a += 1


if __name__ == "__main__":
    for dec in (11, 14, 17):
        for n in (28, 30, 32):
            b = n * log2(9 * 10 ** dec)
            C = Counter(3)
            print(dec, n, "bits %.0f" % b, "LB(2^-20)", lower_bound(n, b, 3, 20, C), "threshold E=1", lower_bound(n, b, 3, 0, C))
