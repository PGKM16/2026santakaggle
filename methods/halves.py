"""Mixed puzzles: targets of the family's random size (the most common top length, 12 digits) are left out first; the structured rest is solved alone (share fa of the time),
its helpers are held as required values while hot (until s = hrel) in the cooling of the whole puzzle. rnd=1: random half first instead; hold=0: control, only the start program. all=1: control, the first part is the whole puzzle. shi2 = start temperature of the second part.
argv = file, seed, seconds, k=v."""
import json, os, subprocess, sys, tempfile, time
f, seed, secs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); O = dict(x.split('=') for x in sys.argv[4:]); g = lambda k, d: float(O.get(k, d))
ROOT = '/home/user/2026santakaggle'; t0 = time.time(); budget = secs - g('rest', 5); fa = g('fa', 0.25)
L, s, t = [list(map(int, l.split())) for l in open(f).read().strip().split('\n')]; R = L[1]; L = L[0]; s = s[1:]; t = t[1:]
def vals(prog):
    q = s + [0] * (R - len(s)); o = []
    for op, i, j, d in prog: a, b = q[i], q[j]; q[d] = a + b if op == '+' else a - b if op == '-' else a * b if op == '*' else a // b; o.append(q[d])
    return o
def run(T2, sd, T, start=None, hints=(), hot='20'):
    with tempfile.TemporaryDirectory() as d:
        X = []; open(d + '/p', 'w').write(f'{L} {R}\n{len(s)} {" ".join(map(str, s))}\n{len(T2)} {" ".join(map(str, T2))}\n')
        if start: json.dump(start, open(d + '/start.json', 'w')); X = ['start=' + d + '/start.json']
        if hints: X += ['hints=' + ','.join(map(str, hints)), 'hrel=' + O.get('hrel', '1')]
        r = subprocess.run([sys.executable, ROOT + '/methods/ref_gcg.py', d + '/p', str(sd), str(T), 'rest=0', 'min=0.3', 'exe=sp', 'shi=' + hot, *X], cwd=d, capture_output=True, text=True); o = r.stdout.split('\n')
    if not o[0].startswith('P'): print(r.stderr[-300:], file=sys.stderr); return None, ''
    return [[x.split()[0], *map(int, x.split()[1:])] for x in o[1:1 + int(o[0].split()[1])]], r.stdout
rand = [x for x in t if len(str(x)) == 12]; stru = [x for x in t if len(str(x)) != 12]; A = t if g('all', 0) else rand if g('rnd', 0) else stru
p, _ = run(A, seed * 10 + 1, budget * fa); H = sorted(set(vals(p)) - set(t) - set(s) - {0, 1}) if p else []
q, out = run(t, seed * 10 + 2, budget - (time.time() - t0), p, H if g('hold', 1) else (), O.get('shi2', '20')); print(out, end='')
Z = set(vals(q)) if q else set(); print('first part', len(A), 'targets in', p and len(p), 'helpers', len(H), 'kept', len(set(H) & Z), 'end', q and len(q), file=sys.stderr)
