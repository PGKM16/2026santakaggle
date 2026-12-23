"""Planted savings: a new value w = chain of C instructions is shared by C + 1 targets, each of which then loses
one private helper. Old program: T_i = a_i op e_i with a private a_i. Meant to need a program that is C - 1 longer on the way, but it does not: w can be made from one of its
targets for one instruction, so equal-length moves reach it too (bin/gen --walk solves them as well).  usage: python experiments/star_plant.py N_PER_KIND   -> runs/star/"""
import csv, json, random, sys, os
N = int(sys.argv[1]); random.seed(9); L = 10**17; rows = []; jobs = ''; os.makedirs('runs/star', exist_ok=True)
for C in (1, 2, 3):
    for i in range(N):
        st = random.sample(range(300, 9000), 34); pool = st[:]; random.shuffle(pool); w = pool.pop() * pool.pop()
        for _ in range(C - 1): w = w * pool.pop() if w < 2**40 and random.random() < .7 else w + pool.pop()
        starts = st[:]; T = []; steps = []
        for _ in range(C + 1):
            s = pool.pop(); t = w * s if random.random() < .5 else w + s; p, q = pool.pop(), pool.pop(); a = p * q; T.append(t); e = abs(t - a); starts.append(e); steps.append(('*', p, q, a)); steps.append(('+', a, e, t) if t > a else ('-', a, e, t))
        R = {v: j for j, v in enumerate(starts)}; prog = []; nx = len(starts)
        for o, x, y, z in steps: prog.append((o, R[x], R[y], nx)); R[z] = nx; nx += 1
        k = f'star_{C}_{i}'; rows.append([k, json.dumps(starts), json.dumps(T), L, 48]); jobs += f'J {k} 0 1 {len(prog)}\n' + ''.join('%s %d %d %d\n' % x for x in prog)
with open('runs/star/puzzles.csv', 'w', newline='') as f: c = csv.writer(f); c.writerow(['id', 'starting_values', 'targets', 'value_limit', 'registers']); c.writerows(rows)
open('runs/star/jobs.txt', 'w').write(jobs)
