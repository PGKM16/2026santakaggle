"""Polishing the grown ends of grow/score.py (plan in PLAN.md, "Growth for the score"): q8 from the last program, shi=5, 2,000 s, seed 251, every grown end at most 6 above the bank, nearest first.
  python3 grow/polish.py run | report | ends      ends = all grown and polished programs to grow/ends_242_251.csv"""
import csv, json, sys
from concurrent.futures import ThreadPoolExecutor
import run as g, score as s
Z = 251; LOG = g.R / 'grow/polish.jsonl'; EXE = g.R / 'bin/gcstep'; ENDS = g.R / 'grow/ends_242_251.csv'
def done(): return {x['k']: x for x in map(json.loads, open(LOG))} if LOG.exists() else {}
def plan():
    D = s.done(); B = json.loads(s.BANK.read_text()); q = [(D[t]['proglen'] - B[k], k) for k in s.IDS if (t := f'score_{s.Z}_{k}') in D and D[t]['prog']]
    return [(d, k) for d, k in sorted(q) if d <= 6]
def leg(P, k, prog, cool=2000, rep=100, tag=None):
    n = g.replay(P[k], prog); x = g.r.leg(P, k, prog, 5, Z, tag or f'polish_{Z}_{k}', cool=cool, exe=EXE, rep=rep); assert x['start'] == n == len(prog); return x   # leg() checks the start length in the engine's output
def run():
    P = g.load_puzzles(g.r.PUZ); D = s.done(); E = done(); assert all(f'score_{s.Z}_{k}' in D for k in s.IDS), 'growth not complete'
    def f(k):
        try: g.r.save(P, leg(P, k, D[f'score_{s.Z}_{k}']['prog']), LOG)
        except Exception as e: print('FAILED', k, repr(e)[-600:], flush=True)
    J = [k for d, k in plan() if k not in E]; print('to polish', plan(), flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(f, J))
def report():
    D, E, B = s.done(), done(), json.loads(s.BANK.read_text()); w = h = 0
    for k in s.IDS:
        if not (x := D.get(f'score_{s.Z}_{k}')): continue
        y = E.get(k); b = B[k]; L = [z['proglen'] for z in (x, y) if z and z['proglen']]; h += (x['wall'] + (y['wall'] if y else 0)) / 3600; w += max(0, b - min(L, default=b))
        print(k[-4:], 'bank', b, '| grown', x['proglen'], f"{x['proglen'] - b:+d}" if x['proglen'] else '-', '| polished', f"set {y['set']} program {y['proglen']} {(y['proglen'] or 999) - b:+d}" if y else '-', '<-- shorter' if L and min(L) < b else '')
    print(f'{w} instructions below the bank, {h:.1f} core h', f'= {h / w:.1f} per instruction' if w else '')
def ends():
    with open(ENDS, 'w', newline='') as f:
        o = csv.writer(f); o.writerow(['id', 'stage', 'seed', 'length', 'program'])
        for n, L in (('grown', s.LOG), ('polished', LOG)):
            for x in map(json.loads, open(L)) if L.exists() else ():
                if x['prog']: o.writerow([x['k'], n, x['seed'], x['proglen'], json.dumps(x['prog'], separators=(',', ':'))])
if __name__ == '__main__': dict(run=run, report=report, ends=ends)[sys.argv[1]]()
