"""Seed 129: shi=2.5, 6000 s from the bank on four independent puzzles. Plan and reading: PLAN.md, section 'Cooler and longer'.
  python3 cool25/cool25.py check | run | report"""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'indep')); import indep as I
R = I.R; LOG = R / 'cool25/results.jsonl'; I.TMP = R / 'runs/cool25'; REV = '851c4ee'; SEED, SHI, SECS = 129, 2.5, 6000
Q = {'scored_0004': 199, 'scored_0952': 200, 'scored_0585': 166, 'scored_0042': 154}   # intended start lengths
def check():
    P = I.load_puzzles(I.PUZ); A = I.bank(REV); assert sum(map(len, A.values())) == 123496
    for k, n in Q.items(): assert I.replay(P[k], A[k]) == n and P[k].registers == 48, k; print(k, 'start', n, 'ok')
    f = I.TMP / 'bank.csv'; I.TMP.mkdir(parents=True, exist_ok=True); f.write_text(I.git('show', f'{REV}:data/best.csv')); I.BESTF = f; return P, A
def done(): return {r['k']: r for r in map(json.loads, open(LOG))} if LOG.exists() else {}
def run(secs=SECS):
    P, A = check(); D = done()
    def f(k):
        try: r = I.leg(P, k, A[k], SHI, SEED, secs)
        except Exception as e: print('FAILED', k, repr(e)[:600], flush=True); return
        with I.lock:
            with open(LOG, 'a') as h: h.write(json.dumps(r) + '\n')
            b = len(I.read_submission(R / 'data/best.csv')[k])
            if r['prog'] and len(r['prog']) < b: print('NEW BEST', k, b, '->', len(r['prog']), flush=True); I.put_best(k, r['prog'])
            print(k, 'start', r['start'], 'set', r['set'], 'prog', r['proglen'], 'core h', r['core_h'], flush=True)
            try:
                I.git('add', 'cool25', 'data/best.csv'); I.git('commit', '-m', f"Cooler and longer, seed {SEED}: {k} {r['start']} -> set {r['set']}, program {r['proglen']}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01RJ5rxNf4P31z6P4Lx7jdRT")
                I.subprocess.run(['git', '-C', str(R), 'push', '-q', 'origin', I.BRANCH])
            except I.subprocess.CalledProcessError as e: print('GIT', e.stderr[-300:], flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(f, [k for k in Q if k not in D]))
def report():
    for r in done().values(): print(r['k'], 'start', r['start'], 'sets', r['ends'], 'shortest', r['set'], 'program', r['proglen'], 'helpers kept', r['kept_set'], 'core h', r['core_h'])
if __name__ == '__main__': {'check': check, 'run': run, 'report': report}[sys.argv[1]]()
