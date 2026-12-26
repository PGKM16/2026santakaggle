"""Exp G38 (1b): racing in a normal model, so that plans are not chosen on noise. Final length ~ N(0, sd 1.58) per puzzle, correlation r_j with the length after step j (steps 10-23, values measured by race_plan.py).
cut:  m starts, the best r go on once each.  fork: the best r go on f times each with new random numbers; upper bound = all that length does not predict is chance that comes later.
h = share of the unpredicted variance that already sits in the state (forks share it): 0 = upper bound, 0.5, 1 = forks are useless.   Gain against the best of B plain runs, B = budget in runs."""
import numpy as np
R = {10: .27, 11: .32, 12: .55, 13: .60, 14: .73, 15: .81, 16: .85, 17: .87, 18: .88, 19: .90, 20: .93, 21: .95, 22: .96, 23: .97}; SD = 1.58; N = 20000; g = np.random.default_rng(1)
def sim(m, r, f, j, h):
    x = g.standard_normal((N, m)); x.sort(axis=1); x = x[:, :r]; u = (1 - R[j] ** 2) ** .5; hid = g.standard_normal((N, r, 1)) * h ** .5; new = g.standard_normal((N, r, f)) * (1 - h) ** .5
    return SD * (R[j] * x[:, :, None] + u * (hid + new)).reshape(N, -1).min(1).mean()
for B in (2, 4, 8, 16):
    p = SD * g.standard_normal((200000, B)).min(1).mean()
    for name, F, H in (("cut", [1], [0]), ("fork", [2, 3, 4, 6, 8, 12, 16], [0, .5, .8])):
        for h in H:
            o = []
            for j in R:
                for r in (1, 2, 3, 4):
                    for f in F:
                        m = int((24 * B - r * f * (24 - j)) / j)
                        if m > r or (m == r and f > 1): o.append((round(float(p - sim(m, r, f, j, h)), 2), dict(m=m, r=r, f=f, cut=j)))
            if o: print("budget %2d runs, plain best %.2f | %s h=%.1f: best %s" % (B, p, name, h, max(o, key=lambda t: t[0])))
