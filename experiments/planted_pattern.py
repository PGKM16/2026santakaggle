"""Planted test for the 5-helper pattern X = (y + o) - a with o > X (y, a = two-step values that end in a product; with a sum at the end another pattern finds it), missing in cone4 and conefast until 23 Dec (E29, O8).
usage: python experiments/planted_pattern.py BINARY [ARGS...]   e.g.  bin/conefast 1.0 1 0 1   or   bin/cone6 1 0"""
import random, subprocess, sys, tempfile, os
rng = random.Random(4); L = 10**15; J = []; n = 12
for t in range(n):
    V = {rng.randrange(2, 10**rng.randint(2, 14)) for _ in range(60)}; W = sorted(V)
    while True:
        o = max(W); two = lambda: (rng.choice(W) + rng.choice(W)) * rng.choice(W[:20]); y, a = two(), two(); X = y + o - a
        if 0 < X < o and X not in V and y < L and a < L and y + o <= L and a != y: break
    J.append(f"J t{t} {X} 6 {L} {len(V)} 0\n{' '.join(map(str, W))}\n\n")
d = tempfile.mkdtemp(); f, g = d + '/j', d + '/o'; open(f, 'w').write(''.join(J)); subprocess.run([sys.argv[1], f, g, *sys.argv[2:]], stderr=subprocess.DEVNULL)
r = {l.split()[1] for l in open(g) if l.startswith('H')}; print(sys.argv[1], 'planted', n, 'found', len(r))
