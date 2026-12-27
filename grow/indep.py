"""Growth (seed 266) and polishing (seed 1266, ends within 1 of the bank) on 12 independent 12-digit puzzles; one queue on 4 cores, polishing first (plan in PLAN.md, "Growth on independent puzzles").
First job: the polishing of scored_0489 (seed 251) left over from grow/polish.py.   python3 grow/indep.py run | report | ends"""
import csv, json, sys, threading
import run as g, score as s, polish as q
IDS = ['scored_' + x for x in '0410 0986 0232 0839 0318 0977 0540 0139 0634 0724 0700 0990'.split()]; ZG, ZP = 266, 1266
BANK = {k: v for k, v in zip(IDS, (165, 158, 149, 157, 164, 152, 154, 163, 151, 151, 155, 161))}   # bank of 27 Dec 01:55 UTC, 123,392
def run():
    P = g.load_puzzles(g.r.PUZ); A = g.read_submission(g.r.R / 'data/best.csv'); D, E = s.done(), q.done(); lk = threading.Lock()
    for k in IDS: assert g.replay(P[k], A[k]) == len(A[k]) <= BANK[k] and all(len(str(x)) == 12 for x in P[k].targets), k
    pol = [('scored_0489', 251, D['score_242_scored_0489']['prog'])]; gr = [k for k in IDS if f'score_{ZG}_{k}' not in D]; busy = [0]
    near = lambda x: x['prog'] and x['proglen'] <= BANK[x['k']] + 1
    pol += [(k, ZP, x['prog']) for k in IDS if (x := D.get(f'score_{ZG}_{k}')) and near(x)]; pol = [j for j in pol if f'polish_{j[1]}_{j[0]}' not in E]
    def work():
        while True:
            with lk:
                if pol: j = pol.pop(0)
                elif gr: j = (gr.pop(0),)
                elif busy[0]: j = None
                else: return
                busy[0] += j is not None
            if j is None: threading.Event().wait(5); continue
            try:
                if len(j) == 3: g.r.save(P, q.leg(P, j[0], j[2], j[1]), q.LOG)
                else:
                    x = g.one(P, j[0], ZG, name='score'); g.r.save(P, x, s.LOG)
                    if near(x):
                        with lk: pol.append((j[0], ZP, x['prog']))
            except Exception as e: print('FAILED', j[:2], repr(e)[-600:], flush=True)
            with lk: busy[0] -= 1
    T = [threading.Thread(target=work) for _ in range(4)]; [t.start() for t in T]; [t.join() for t in T]
def report():
    D, E = s.done(), q.done(); w = h = 0; d = []
    if y := E.get('polish_251_scored_0489'): print('0489 bank 130 | polished', y['proglen'], 'set', y['set'], 'wall', y['wall'])
    for k in IDS:
        x, y = D.get(f'score_{ZG}_{k}'), E.get(f'polish_{ZP}_{k}'); b = BANK[k]
        if not x: continue
        d.append((x['proglen'] or x['set']) - b); best = min(z['proglen'] or 999 for z in (x, y) if z); w += max(0, b - best); h += (x['wall'] + (y['wall'] if y else 0)) / 3600
        print(k[-4:], 'bank', b, '| grown', x['proglen'], f'{d[-1]:+d}', '' if x['prog'] else f"no program, set {x['set']}", f"| polished {y['proglen']} set {y['set']}" if y else '', f'<-- {best}' if best < b else '')
    if d: print(f'{len(d)} grown, mean {sum(d) / len(d):+.2f}, {w} instructions below the bank, {h:.1f} core h', f'= {h / w:.1f} per instruction' if w else '')
if __name__ == '__main__': dict(run=run, report=report, ends=q.ends)[sys.argv[1]]()
