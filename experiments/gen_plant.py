"""Positive control for bin/gen: puzzles with one planted linked saving. X and Y each have private helpers; no single rebuild and no single swap is
shorter, but a NEW value w shared by both rebuilds saves one instruction. kinds (new helpers besides w for X, Y): 11, 21, 22, 01.
usage: python experiments/gen_plant.py N_PER_KIND [KINDS=01,11,21,22]   -> runs/plant/{puzzles.csv,jobs.txt}; then run bin/gen on them"""
import csv, json, random, sys
N = int(sys.argv[1]); random.seed(4); L = 10**17; rows = []; jobs = ''
def chain(v, s, k, rec):
    for _ in range(k): c = s.pop(); o = random.choice('+-*') if v < 2**40 else random.choice('+-'); v2 = v + c if o == '+' else v - c if o == '-' and v > c else v * c; rec.append(v2); v = v2
    return v
for kind in (sys.argv[2].split(',') if len(sys.argv) > 2 else ('01', '11', '21', '22')):
    for i in range(N):
        s = [random.randrange(300, 9000) for _ in range(34)]; st = list(s); pool = s[:]; random.shuffle(pool); w = pool.pop() * pool.pop(); need = []; T = []; prog_vals = []
        extra = []
        for h in map(int, kind):                       # target = w + h private helpers + final step; old route: h + 1 other helpers
            r = []; t = chain(w, pool, h + 1, r); T.append(t); a = pool.pop() * pool.pop(); route = [a]; v = a
            for _ in range(h): v += pool.pop(); route.append(v)
            e = abs(t - v); extra.append(e); prog_vals.append((route, e, t, v))
        starts = st[:34] + extra; reg = {v: q for q, v in enumerate(starts)}; prog = []; nx = len(starts); R = dict(reg)
        def emit(c):
            global nx
            for a in list(R):
                for b in list(R):
                    for o, v in (('+', a + b), ('-', a - b), ('*', a * b)):
                        if v == c: prog.append((o, R[a], R[b], nx % 48)); R[c] = nx; nx += 1; return
            raise SystemExit('no recipe')
        for route, e, t, v in prog_vals:
            for c in route + [t]: emit(c)
        k = f'plant_{kind}_{i}'; rows.append([k, json.dumps(starts), json.dumps(T), L, 48]); jobs += f'J {k} 0 1 {len(prog)}\n' + ''.join('%s %d %d %d\n' % x for x in prog)
with open('runs/plant/puzzles.csv', 'w', newline='') as f: c = csv.writer(f); c.writerow(['id', 'starting_values', 'targets', 'value_limit', 'registers']); c.writerows(rows)
open('runs/plant/jobs.txt', 'w').write(jobs)
