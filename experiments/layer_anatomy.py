"""Exp 27a: where does sharing live, by value size? For every value in the target cones of the best programs (big
puzzles), its layer = bit length // 10 and its fan-out = number of targets whose cone contains it. Also: for each
target, the size of its private cone (values with fan-out 1) and the layers of the shared values it touches first.
usage: python3 experiments/layer_anatomy.py"""
import sys, collections
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
cnt = collections.Counter(); fan = collections.defaultdict(list); priv = []; topshared = collections.Counter(); N = 0
for k, p in P.items():
    if len(p.targets) < 28: continue
    rec = needed_recipes(p, recipes_of(p, B[k])); S = set(p.starts); T = set(p.targets); N += 1
    cones = {}
    def cone(v, memo={}):
        pass
    for t in T:
        if t in S: continue
        seen = set(); st = [t]
        while st:
            v = st.pop()
            if v in S or v in seen: continue
            seen.add(v); st += [rec[v][1], rec[v][2]]
        cones[t] = seen
    f = collections.Counter(v for c in cones.values() for v in c)
    for v, n in f.items():
        L = min(v.bit_length() // 10, 6); cnt[L] += 1; fan[L].append(n)
    for t, c in cones.items():
        pc = [v for v in c if f[v] == 1]; priv.append(len(pc))
        # largest shared value in the cone: the layer where the target meets the shared pool
        sh = [v for v in c if f[v] > 1 and v != t]
        topshared[min(max(sh).bit_length() // 10, 6) if sh else -1] += 1
print(f'{N} big puzzles')
print('layer(bits) | values/puzzle | share with fan-out 1 | mean fan-out | values with fan-out>=4')
for L in sorted(cnt):
    a = fan[L]; print(f'{L*10:>2}-{L*10+9:<3}| {cnt[L]/N:6.1f} | {sum(x==1 for x in a)/len(a):.2f} | {sum(a)/len(a):5.1f} | {sum(x>=4 for x in a)/N:.1f}')
print('private cone size per target: mean %.2f, dist %s' % (sum(priv)/len(priv), sorted(collections.Counter(priv).items())[:10]))
print('layer of the largest shared value in a target cone:', sorted(topshared.items()))
