"""Reference, not a new method: the public slow-cooling engine (bin/gcg) from a neutral base-B start."""
import json, subprocess, sys
f, seed, secs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); O = dict(x.split('=') for x in sys.argv[4:])
a, s, t = [list(map(int, l.split())) for l in open(f).read().strip().split('\n')]; L, R = a; s = s[1:]; t = [x for x in t[1:] if x not in s]
import os
fb = int(O.pop('fb', 0)); HI = [int(x) for x in O.pop('hints', '').split(',') if x]; tt = t; t = t + [x for x in HI if x not in t and x not in s]   # hints: extra values in the start program, held while hot
if HI: os.environ['HINTS'] = ' '.join(map(str, HI))
B = 32 if L > 32 * max(t) / 32 else 16; pre = json.load(open(O.pop('start'))) if 'start' in O else []; one = 47; o = pre + [['/', 0, 0, one]]; reg = {1: one}; free = list(range(len(s), 47)) + list(range(len(s))); c = free.pop(0)
for d in range(2, B + 1): reg[d] = free.pop(0); o.append(['+', reg[d - 1], one, reg[d]])
if pre:     # values the start program already makes need no chain
    q = s + [0] * (600 - len(s)); have = set()
    for op, i, j, d in pre: a, b = q[i], q[j]; q[d] = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b; have.add(q[d])
    t = [x for x in t if x not in have]
ML = {}
if max(t, default=0) >> 45:     # 15 to 18 digits: also multipliers m = a*b up to 1024 in the free registers, x = m*q + r with r < 32: about half as many values
    for m in (64, 90, 121, 154, 208, 279, 364, 465, 575, 675, 783, 899, 961): 
        a = next((a for a in range(31, 1, -1) if m % a == 0 and m // a <= 32), 0)
        if a and free: ML[m] = free.pop(0); o.append(['*', reg[a], reg[m // a], ML[m]])
    for x in t:
        h = []
        while x > 32: m = max([m for m in ML if x // m and x % m <= 32] or [B]); h.append((m, x % m)); x //= m
        y = reg[x]
        for m, d in h[::-1]:
            o.append(['*', y, ML.get(m, reg[B]), c]); y = c
            if d: o.append(['+', c, reg[d], c])
    t = []
for x in t:
    h = []
    while x: h.append(x % B); x //= B
    y = reg[h[-1]]
    if len(h) == 1: continue
    for d in h[-2::-1]:
        o.append(['*', y, reg[B], c]); y = c
        if d: o.append(['+', c, reg[d], c])
open('p.csv', 'w').write('id,starting_values,targets,value_limit,registers\nX,"%s","%s",%d,%d\n' % (json.dumps(s), json.dumps(tt), L, R)); open('best.csv', 'w').write('id,program\n')
exe = {'sp': 'bin/gcsp', 'fl': 'bin/gcfl'}.get(O.pop('exe', ''), 'bin/gcg'); S = max(float(O.pop('min', 5)), secs - float(O.pop('rest', 5))); open('jobs', 'w').write(f'J X {S} {seed} {len(o)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in o))
RP = float(O.pop('rep', max(3, S / 20))); shi = O.pop('shi', '20'); open('cfg', 'w').write(f'q deep=1 h=1 M=200 shi={shi} slo=0.08 shr=0.03 ' + ' '.join(f'{k}={v}' for k, v in O.items()) + '\n')
import os
os.environ['RAWOUT'] = 'raw'
class Z: stdout = stderr = ''
r = Z
try: r = subprocess.run([os.environ.get('GCG', os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/' + exe), '--puzzles', 'p.csv', '--best', 'best.csv', '--jobs', 'jobs', '--threads', '1', '--secs', str(S), '--cyc', str(S), '--rb', '0.5', '--repair', str(RP), '--cfg', 'cfg', '--out', 'out'], timeout=S + RP + 20, capture_output=True, text=True)
except subprocess.TimeoutExpired: print('engine stopped by the time limit', file=sys.stderr)
try:
    l = open('out').read().split('\n'); i = [k for k, x in enumerate(l) if x.startswith('R ')][-1]; n = int(l[i].split()[3]); print('P', n); print('\n'.join(l[i + 1:i + 1 + n])); print('E')
except Exception as e:
    print(repr(e), 'no program from the engine', file=sys.stderr)
    if fb: print('P', len(o)); print('\n'.join('%s %d %d %d' % tuple(x) for x in o)); print('E')     # fb=1: hand on the valid start program
if fb and os.path.exists('raw'):     # smallest value set that has no 48-register program: 'S values'
    print('S', open('raw').read())
print(r.stdout[-600:], r.stderr[-1500:], file=sys.stderr)
