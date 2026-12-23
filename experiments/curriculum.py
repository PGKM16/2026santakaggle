"""Exp 27: curriculum annealing (homotopy over the target set).
Instead of annealing with all targets from a rough start, anneal with a growing random subset of the targets:
stage 1 with ~30 % of them, then add more, warm-starting each stage from the previous result plus the rough start's
cones of the new targets. Same total time and seeds as the baseline (all targets from the rough start).
Question: does growing the program around a few targets first find a more shareable scaffold?
Needs bin/gcg (see experiments/waypoints.py).
usage: python experiments/curriculum.py ENGINE_DIR id,id,... [SECS=60] [SEEDS=3]"""
import sys, csv, json, random, subprocess, statistics as st
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import load_puzzles, read_submission, recipes_of, needed_recipes, is_valid, Puzzle
from santa.schedule import schedule
csv.field_size_limit(1 << 30)

E, ids = sys.argv[1], sys.argv[2].split(',')
SECS, SEEDS = (list(map(int, sys.argv[3:])) + [60, 3][len(sys.argv) - 3:])
FR, TF = [0.3, 0.55, 0.8, 1.0], [0.15, 0.2, 0.25, 0.4]          # target fraction and time fraction per stage
P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv')
R0 = {}
for r in csv.DictReader(open(E + '/starts.csv')):
    g = json.loads(r['program'])
    if r['id'] in ids and is_valid(P[r['id']], g): R0.setdefault(r['id'], g)


def sub(p, T): return Puzzle(p.id, p.starts, tuple(sorted(T)), p.limit, p.registers)


def anneal(jobs, tag):                     # name -> (puzzle, targets, seed, program, secs)
    with open(f'runs/{tag}.puz', 'w') as f, open(f'runs/{tag}.jobs', 'w') as h:
        f.write('id,starting_values,targets,value_limit,registers\n')
        for n, (p, T, s, g, sec) in jobs.items():
            f.write(f'{n},"{json.dumps(list(p.starts))}","{json.dumps(sorted(T))}",{p.limit},48\n')
            h.write(f'J {n} {sec} {s} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    out = Path(f'runs/{tag}.out'); out.unlink(missing_ok=True)
    mx = max(j[4] for j in jobs.values())
    subprocess.run(['bin/gcg', '--puzzles', f'runs/{tag}.puz', '--best', 'data/best.csv', '--jobs', f'runs/{tag}.jobs', '--threads', '4',
                    '--secs', str(mx), '--cyc', str(mx), '--repair', '2', '--rb', '0.5', '--cfg', E + '/engine/anneal.cfg', '--out', str(out)],
                   capture_output=True, text=True)
    L = out.read_text().split('\n'); res = {}
    for i, l in enumerate(L):
        if l.startswith('R '):
            _, n, _, m = l.split(); g = [[a, int(b), int(c), int(d)] for a, b, c, d in map(str.split, L[i + 1:i + 1 + int(m)])]
            p, T = jobs[n][0], jobs[n][1]
            if is_valid(sub(p, T), g): res[n] = g
    return res


def extend(p, T_old, g_old, T_new, g0):
    """program for T_new: recipes of g_old (wins on conflicts) + cones of the new targets in the rough start g0."""
    rec = dict(needed_recipes(sub(p, T_new - T_old), recipes_of(p, g0)))
    rec.update(needed_recipes(sub(p, T_old), recipes_of(p, g_old)))
    rec = needed_recipes(sub(p, T_new), rec)
    return schedule(sub(p, T_new), rec, tries=64)


if __name__ == '__main__':
    ids = [k for k in ids if k in R0]
    order = {}; cur = {}
    for k in ids:
        p = P[k]; tg = [t for t in p.targets if t not in p.starts]
        for s in range(1, SEEDS + 1):
            o = tg[:]; random.Random(s * 1000 + hash(k) % 1000).shuffle(o); order[(k, s)] = o
    base = anneal({f'{k}_b{s}': (P[k], set(P[k].targets), s, R0[k], SECS) for k in ids for s in range(1, SEEDS + 1)}, 'cur_base')
    for si, (fr, tf) in enumerate(zip(FR, TF)):
        jobs = {}
        for (k, s), o in order.items():
            p = P[k]; T = set(o[:max(1, round(fr * len(o)))]) | (set(p.targets) if fr == 1.0 else set())
            if si == 0: g = schedule(sub(p, T), needed_recipes(sub(p, T), recipes_of(p, R0[k])), tries=64)
            else:
                if (k, s) not in cur: continue
                g = extend(p, cur[(k, s)][0], cur[(k, s)][1], T, R0[k])
            if g is None: print('schedule failed', k, s, si); continue
            jobs[f'{k}_c{s}'] = (p, T, s, g, max(2, round(tf * SECS)))
        res = anneal(jobs, f'cur_{si}')
        cur = {(n.rsplit('_c', 1)[0], int(n.rsplit('_c', 1)[1])): (jobs[n][1], g) for n, g in res.items()}
        print(f'stage {si + 1}: {len(res)}/{len(jobs)} ok', flush=True)
    D = []
    print('puzzle | bank | start | baseline (all targets) | curriculum')
    for k in ids:
        b = [len(base[f'{k}_b{s}']) for s in range(1, SEEDS + 1) if f'{k}_b{s}' in base]
        c = [len(cur[(k, s)][1]) for s in range(1, SEEDS + 1) if (k, s) in cur and is_valid(P[k], cur[(k, s)][1])]
        print(f'{k} | {len(B[k])} | {len(R0[k])} | {sorted(b)} | {sorted(c)}')
        if b and c: D.append(100 * (st.mean(c) - st.mean(b)) / len(B[k]))
    if len(D) > 1: print(f'curriculum - baseline: {st.mean(D):+.2f} % of length (se {st.stdev(D) / len(D) ** .5:.2f}, n {len(D)})')
