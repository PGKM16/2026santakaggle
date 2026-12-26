"""Census of what the engine cannot find, by planting (plan in PLAN.md, "Census").
A plant = 44 base values that are all targets themselves (each one step from earlier ones, so they are always present) + M hard targets, each built from base values by one given
structure with n private helpers. The start is the neutral base-32 chain. A hard target counts as FOUND if all its planted helpers are in the shortest final set; the excess of the set over the
planted length is reported too, so an equally short other way is visible. Every structure is compared with the controls of the same n.
  python3 census/plant.py run SHAPES SEEDS SECS [EXE] [NAME] [CFG...]      python3 census/plant.py report | save"""
import collections, json, math, random, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[1]; W = R / 'runs/census'; OLD = R / 'census/log.jsonl'; LOG = R / 'runs/census/log.jsonl'; M = 4; NB = 44; L = 10**18
class Bad(Exception): pass
def ck(v):
    if v < 2 or v > L: raise Bad
    return v
def shapes(k, r):
    """k() = a random base value, returns {name: function -> (helpers, target)}; S() = one new value from two base values"""
    def pm(a, b): return ck(a + b if r.random() < .5 or a == b else abs(a - b))
    def S():
        a, b = k(), k(); return ck(a * b) if r.random() < .6 else pm(a, b)
    def div(a, b):
        if a % b: raise Bad
        return ck(a // b)
    def big(a, b):      # b comparable with a: within a factor 8
        if not a / 8 < b < a * 8: raise Bad
    def small(a, b):    # b far smaller than a
        if b * 2**14 > a: raise Bad
    def c2sum(): a, b = S(), S(); return [a, b], pm(a, b)
    def c2prod(): a, b = S(), S(); return [a, b], ck(a * b)
    def c2chain(): a = S(); b = pm(a, k()); return [a, b], ck(b * k())
    def c2quot(): a = S(); b = pm(a, k()); return [a, b], div(b, k())
    def c2frac(): a, b = S(), S(); return [a, b], div(a, b)
    def r2self(): a = S(); b = pm(a, k()); return [a, b], ck(a * b)
    def r2sq(): a = S(); return [a, ck(a * a)], pm(a * a, k())
    def c3near(): a, b = S(), S(); p = ck(a * b); q = k(); small(p, q); return [a, b, p], pm(p, q)
    def c3horner(): a = S(); b = pm(a, k()); c = ck(b * k()); return [a, b, c], pm(c, k())
    def g3chain(): a = S(); b = ck(a * k()); c = pm(b, k()); return [a, b, c], ck(c * k())
    def g3quot(): a, b = S(), S(); p = ck(a * b); return [a, b, p], div(p, k())
    def g3quotr(): a = S(); b = ck(a * k()); c = pm(b, k()); return [a, b, c], div(c, k())
    def g3far(): a, c = S(), S(); p = ck(a * k()); big(p, c); return [a, p, c], pm(p, c)
    def c3nearadd(): a, c = S(), S(); p = ck(a * k()); small(p, c); return [a, p, c], pm(p, c)
    def r3chain(): a = S(); b = ck(a * k()); c = pm(b, k()); return [a, b, c], ck(a * c)
    def r3two(): a, b = S(), S(); c = pm(a, b); return [a, b, c], ck(a * c)
    def g3prod():
        a, b = pm(k(), k()), pm(k(), k()); p = ck(a * b); return [a, b, p], ck(p * k())
    def c4near(): a, b, c = S(), S(), S(); p = ck(a * b); small(p, c); return [a, b, p, c], pm(p, c)
    def g4far(): a, b, c = S(), S(), S(); p = ck(a * b); big(p, c); return [a, b, p, c], pm(p, c)
    def g4two(): a, b = S(), S(); p, q = ck(a * k()), ck(b * k()); big(p, q); return [a, b, p, q], pm(p, q)
    def g4quot(): a, b = S(), S(); p = ck(a * b); q = pm(p, k()); return [a, b, p, q], div(q, k())
    def g4prodr(): a, b = S(), S(); c = pm(a, k()); d = ck(c * b); return [a, b, c, d], pm(d, k())
    def c5near(): a, b, c = S(), S(), S(); p = ck(a * b); d = ck(c * k()); small(p, d); return [a, b, p, c, d], pm(p, d)
    def g5mulr(): a, b, c = S(), S(), S(); p = ck(a * b); small(p, c); y = pm(p, c); return [a, b, p, c, y], ck(y * k())
    def g4mul(): a, b = S(), S(); p = ck(a * b); y = pm(p, k()); return [a, b, p, y], ck(y * k())
    def g6two(): a, b, c, d = S(), S(), S(), S(); p, q = ck(a * b), ck(c * d); big(p, q); return [a, b, c, d, p, q], pm(p, q)
    return {f.__name__: f for f in locals().values() if callable(f) and f.__name__[:2] in ('c2', 'r2', 'c3', 'r3', 'g3', 'c4', 'g4', 'g6', 'c5', 'g5')}
BITS = {'2': (34, 44), '3': (44, 53), '4': (50, 58), '5': (50, 58), '6': (52, 59)}
def make(shape, seed):
    r = random.Random(f'{shape} {seed}'); starts = r.sample(range(3, 40), 4); B = list(starts)
    while len(B) < 4 + NB:      # base: log-uniform sizes up to 2^27, every value one step from two earlier ones
        goal = 2 ** r.uniform(3, 27); a, b = r.choice(B), r.choice(B); v = r.choice([a + b, abs(a - b), a * b, a * b])
        if v > 2 and v not in B and goal / 4 < v < goal * 4: B.append(v)
    f = shapes(lambda: r.choice(B), r)[shape]; lo, hi = BITS[shape[1]]; H, T, used = [], [], set(B)
    for _ in range(3000000):
        try: h, t = f()
        except Bad: continue
        if not 2**lo <= t < 2**hi or len({*h, t}) < len(h) + 1 or used & {*h, t}: continue
        H.append(h); T.append(t); used |= {*h, t}
        if len(T) == M: break
    else: raise Bad(f'no plant {shape} {seed}')
    return starts, B[4:], H, T
def chain(starts, targets):   # neutral start as in experiments/bench_cuts.py
    s = len(starts); one = 47; o = [['/', 0, 0, one]]; reg = {1: one}; free = list(range(s, 47)) + list(range(s)); c = free.pop(0)
    for d in range(2, 33): reg[d] = free.pop(0); o.append(['+', reg[d - 1], one, reg[d]])
    for t in targets:
        h = []
        while t: h.append(t % 32); t //= 32
        x = reg[h[-1]]
        if len(h) == 1: continue
        for d in h[-2::-1]:
            o.append(['*', x, reg[32], c]); x = c
            if d: o.append(['+', c, reg[d], c])
    return o
def one(job):
    shape, seed, secs, exe, name, cfg = job; starts, B, H, T = make(shape, seed); tg = sorted(B + T); pid = f'{shape}_{seed}'; t = W / f'{pid}_{name}'
    t.with_suffix('.csv').write_text(f'id,starting_values,targets,value_limit,registers\n{pid},"{json.dumps(starts)}","{json.dumps(tg)}",{L},48\n')
    g = chain(starts, tg); t.with_suffix('.best').write_text('id,program\n'); t.with_suffix('.cfg').write_text(f'q8 deep=1 h=1 M=200 shi=20 slo=0.08 shr=0.03 plan=7 n=8 seg=24 k=2 rlim=-9999 {cfg}\n')
    t.with_suffix('.jobs').write_text(f'J {pid} {secs} {seed} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in g))
    q = subprocess.run([exe, '--puzzles', f'{t}.csv', '--best', f'{t}.best', '--ref', '1000', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--repair', '0.1', '--cpu', '1', '--rb', '0.5', '--cfg', f'{t}.cfg'], capture_output=True, text=True, env={**__import__('os').environ, 'GC_CHECK': '1'} if 'check' in name else None)
    F = [list(map(int, l.split()[2:])) for l in q.stdout.split('\n') if l.startswith('FSET')]
    if not F: raise SystemExit(q.stdout[-500:] + q.stderr[-500:])
    miss = [l.split('miss')[1].split()[0] for l in q.stdout.split('\n') if ' miss ' in l]; V = set(min(F, key=len)); plan = NB + sum(len(h) + 1 for h in H)
    assert set(tg) <= V | set(starts), 'targets missing'
    d = dict(shape=shape, seed=seed, secs=secs, name=name, cfg=cfg, planted=plan, set=len(V - set(starts)), found=sum(set(h) <= V for h in H), of=M, miss=miss, start=len(g), rb=next((l.strip() for l in q.stdout.split('\n') if l.startswith('  RB')), None))
    with open(LOG, 'a') as f: f.write(json.dumps(d) + '\n')
    for e in ('.csv', '.best', '.cfg', '.jobs'): t.with_suffix(e).unlink()
    return d
def rows(): return [json.loads(l) for f in (OLD, LOG) if f.exists() for l in open(f)]
def save():     # move finished runs from the local running log to the committed one (only when no queue is running)
    t = LOG.read_text(); OLD.open('a').write(t); LOG.write_text(''); print(t.count('\n'), 'runs saved')
def run(names, seeds, secs, exe='bin/gcrban', name='plain', *cfg):
    W.mkdir(parents=True, exist_ok=True); lo, hi = map(int, seeds.split('-')); allS = list(shapes(None, random)); S = allS if names == 'all' else names.split(',')
    D = {(d['shape'], d['seed'], d['secs'], d['name']) for d in rows()}
    J = [(s, z, float(secs), str(R / exe), name, ' '.join(cfg)) for z in range(lo, hi + 1) for s in S if (s, z, float(secs), name) not in D]
    def safe(j):
        try: return one(j)
        except Bad as x: print(x, flush=True)
    with ThreadPoolExecutor(4) as e:
        for d in filter(None, e.map(safe, J)): print(d['shape'], d['seed'], d['name'], 'found', d['found'], 'excess', d['set'] - d['planted'], 'miss', d['miss'], flush=True)
def report():
    G = collections.defaultdict(list)
    for d in rows(): G[d['name'], d['secs'], d['shape']].append(d)
    for (n, s, k), v in sorted(G.items(), key=lambda x: (x[0][0], x[0][1], x[0][2][1], x[0][2])):
        f = [d['found'] / d['of'] for d in v]; e = [(d['set'] - d['planted']) / d['of'] for d in v]; se = lambda x: st.stdev(x) / len(x)**.5 if len(x) > 1 else 0
        print(f'{n:8} {s:4.0f}s {k:10} plants {len(v) * M:3} found {100 * st.mean(f):4.0f} % (se {100 * se(f):2.0f})  excess per target {st.mean(e):+.2f} (se {se(e):.2f})')
if __name__ == '__main__': dict(run=run, report=report, save=save)[sys.argv[1]](*sys.argv[2:])
