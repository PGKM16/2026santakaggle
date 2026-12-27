"""Polishing the grown ends of grow/score.py (plan in PLAN.md, "Growth for the score"): q8 from the grown program, shi=5, 2,000 s, seed 251, ends within 1 of the bank; then growth with seed 1242 on the puzzles within 3 (at least 8 with those at +4), and polishing (seed 1251) again.
  python3 grow/polish.py run | report | ends      ends = all grown and polished programs to grow/ends_242_251.csv"""
import csv, json, sys
from concurrent.futures import ThreadPoolExecutor
import run as g, score as s
PAIR = {242: 251, 1242: 1251}   # growth seed: polishing seed
LOG = g.R / 'grow/polish.jsonl'; EXE = g.R / 'bin/gcstep'; ENDS = g.R / 'grow/ends_242_251.csv'; NEAR, AGAIN, FILL = 1, 3, 8   # polish ends within NEAR of the bank, second growth seed for puzzles within AGAIN, filled up to FILL puzzles with those at +4 (order of s.IDS)
B = json.loads(s.BANK.read_text())
def done(): return {x['tag']: x for x in map(json.loads, open(LOG))} if LOG.exists() else {}
def leg(P, k, prog, z, cool=2000, rep=100, tag=None):
    n = g.replay(P[k], prog); x = g.r.leg(P, k, prog, 5, z, tag or f'polish_{z}_{k}', cool=cool, exe=EXE, rep=rep); assert x['start'] == n == len(prog); return x   # leg() checks the start length in the engine's output
def off(x, k): return x['proglen'] - B[k] if x and x['proglen'] else 999
def polish(P, zg):
    D, E, z = s.done(), done(), PAIR[zg]; q = sorted((off(D.get(f'score_{zg}_{k}'), k), k) for k in s.IDS); q = [x for x in q if x[0] <= NEAR]; print('to polish', zg, q, flush=True)
    def f(k):
        try: g.r.save(P, leg(P, k, D[f'score_{zg}_{k}']['prog'], z), LOG)
        except Exception as e: print('FAILED', k, repr(e)[-600:], flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(f, [k for d, k in q if f'polish_{z}_{k}' not in E]))
def run():
    P = g.load_puzzles(g.r.PUZ); D = s.done(); assert all(f'score_242_{k}' in D for k in s.IDS), 'growth not complete'
    polish(P, 242); D, E = s.done(), done()
    q = sorted((min(off(D[f'score_242_{k}'], k), off(E.get(f'polish_251_{k}'), k)), i, k) for i, k in enumerate(s.IDS)); q = [k for n, (d, i, k) in enumerate(q) if d <= AGAIN or d == 4 and n < FILL]; print('second growth seed', q, flush=True)
    s.run(1242, q); polish(P, 1242)
def report():
    D, E = s.done(), done(); w = h = 0
    for k in s.IDS:
        o, best = [], 0
        for zg, z in PAIR.items():
            x, y = D.get(f'score_{zg}_{k}'), E.get(f'polish_{z}_{k}')
            for n, r in ((f'grown {zg}', x), (f'polished {z}', y)):
                if r: h += r['wall'] / 3600; v = off(r, k); best = min(best, v); o.append(f"{n}: {r['proglen']} {v:+d}" if v < 999 else f"{n}: set {r['set']}, no program")
        w -= best; print(k[-4:], 'bank', B[k], '|', ' | '.join(o), '<-- shorter' if best < 0 else '')
    print(f'{w} instructions below the bank, {h:.1f} core h', f'= {h / w:.1f} per instruction' if w else '')
def ends():
    with open(ENDS, 'w', newline='') as f:
        o = csv.writer(f); o.writerow(['id', 'stage', 'seed', 'length', 'program'])
        for n, L in (('grown', s.LOG), ('polished', LOG)):
            for x in map(json.loads, open(L)) if L.exists() else ():
                if x['prog']: o.writerow([x['k'], n, x['seed'], x['proglen'], json.dumps(x['prog'], separators=(',', ':'))])
if __name__ == '__main__': dict(run=run, report=report, ends=ends)[sys.argv[1]]()
