"""Second growth seed (1269, polishing 1270) on independent puzzles with a high bank / random_thr; runs beside the last runs of grow/indep.py: a job starts only when fewer than 4 runs are going. Polishing first; no growth start after the given time.
  python3 grow/indep2.py run | report"""
import json, subprocess, sys, threading, time
import run as g, score as s, polish as q
IDS = ['scored_' + x for x in '0977 0724 0520 0850 0585'.split()]; ZG, ZP = 1269, 1270; LAST = 1798343400   # 27 Dec 03:50 UTC
BANK = dict(zip(IDS, (152, 151, 160, 163, 166)))
def going(): return sum(int(subprocess.run(['pgrep', '-fc', p], capture_output=True, text=True).stdout) for p in ('^[^ ]*python3 [^ ]*grow/grow.py', '^[^ ]*bin/gcstep .*--secs 2000'))
def free(): return going() < 4 and (time.sleep(6), going() < 4)[1]
def run():
    D, E = s.done(), q.done(); near = lambda x: x['prog'] and x['proglen'] <= BANK[x['k']] + 1; T, pol = [], []; gr = [k for k in IDS if f'score_{ZG}_{k}' not in D]
    pol += [(k, x['prog']) for k in IDS if (x := D.get(f'score_{ZG}_{k}')) and near(x) and f'polish_{ZP}_{k}' not in E]
    def job(P, k, prog=None):
        try:
            if prog: g.r.save(P, q.leg(P, k, prog, ZP), q.LOG)
            else:
                x = g.one(P, k, ZG, name='score'); g.r.save(P, x, s.LOG)
                if near(x): pol.append((k, x['prog']))
        except Exception as e: print('FAILED', k, repr(e)[-600:], flush=True)
    while True:
        P = g.load_puzzles(g.r.PUZ); late = time.time() > LAST; nxt = next((k for k in gr if k in P), None) if not late else None
        if (pol or nxt) and free():
            if pol: a = pol.pop(0)
            else: a = (nxt,); gr.remove(nxt); assert all(len(str(x)) == 12 for x in P[nxt].targets)
            print(time.strftime('%H:%M'), 'start', a[0], 'polish' if len(a) > 1 else 'growth', flush=True); T.append(threading.Thread(target=job, args=(P, *a))); T[-1].start()
        elif not pol and not any(t.is_alive() for t in T) and (not gr or late): break
        time.sleep(4)
    if gr: print('not run', gr)
def report():
    D, E = s.done(), q.done(); w = h = 0
    for k in IDS:
        x, y = D.get(f'score_{ZG}_{k}'), E.get(f'polish_{ZP}_{k}'); b = BANK[k]
        if not x: continue
        best = min(z['proglen'] or 999 for z in (x, y) if z); w += max(0, b - best); h += (x['wall'] + (y['wall'] if y else 0)) / 3600
        print(k[-4:], 'bank', b, '| grown', x['proglen'], f"{(x['proglen'] or x['set']) - b:+d}", f"| polished {y['proglen']} set {y['set']}" if y else '', f'<-- {best}' if best < b else '')
    print(f'{w} instructions below the bank, {h:.1f} core h')
if __name__ == '__main__': dict(run=run, report=report)[sys.argv[1]]()
