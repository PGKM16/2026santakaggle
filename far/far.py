"""Seed 128, step A: make far starts for independent puzzles: hot runs from the shortest stored program that shares under 10 % with the bank. Plan: PLAN.md, section 'Far starts for independent puzzles'.
  python3 far/far.py check | run | report    (chain.py with other starts; shi per puzzle in far/starts.json)"""
import json, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'indep')); import indep as I
R = I.R; LOG = R / 'far/results.jsonl'; I.TMP = R / 'runs/far'; REV = '5ef8f8c'; SEED, SECS = 128, 2000; ST = R / 'far/starts.json'
def share(p, a, b): x, y = (I.helpers(p, I.values_of(p, q)) for q in (a, b)); return len(x & y) / len(x)   # share of a's helpers also in b
def check():
    P = I.load_puzzles(I.PUZ); A = I.bank(REV); S = json.load(open(ST)); 
    for k in S:
        n = I.replay(P[k], S[k]['prog']); b = I.replay(P[k], A[k]); assert n == len(S[k]['prog']) and round(share(P[k], A[k], S[k]['prog']), 3) == round(S[k]['share'], 3) < .1 and S[k]['shi'] == (20 if n > b + 15 else 10), k; print(k, 'bank', b, 'start', n, 'shares', S[k]['share'], 'shi', S[k]['shi'], 'ok')
    f = I.TMP / 'bank.csv'; I.TMP.mkdir(parents=True, exist_ok=True); f.write_text(I.git('show', f'{REV}:data/best.csv')); I.BESTF = f; return P, A, S
def done(): return {r['k']: r for r in map(json.loads, open(LOG))} if LOG.exists() else {}
gate = I.threading.Lock()
def slot():
    """wait until fewer than 4 searches run on this machine (another call of this script may still be busy)"""
    with gate:
        while int(subprocess.run(['pgrep', '-c', 'gcrelay'], capture_output=True, text=True).stdout) >= 4: time.sleep(5)
        time.sleep(4)   # let the search start before the next one counts
def run():
    P, A, S = check(); D = {**done(), **{'scored_' + x: 0 for x in sys.argv[2:]}}   # extra arguments: puzzles to leave out, because another call runs them
    def f(k):
        slot()
        try: r = I.leg(P, k, S[k]['prog'], S[k]['shi'], SEED, SECS)
        except Exception as e: print('FAILED', k, repr(e)[:600], flush=True); return
        r['share_start_bank'] = S[k]['share']; r['share_end_bank'] = round(share(P[k], A[k], r['prog']), 4) if r['prog'] else None
        r['bank'] = len(A[k]); r['copies'] = []   # every final copy: length above the bank, share with the bank, program
        for l in (I.TMP / f"{r['tag']}.log").read_text().splitlines():
            if l.startswith('FPROG'): x = l.split()[2:]; q = [[x[i], *map(int, x[i + 1:i + 4])] for i in range(0, len(x), 4)]; I.replay(P[k], q); r['copies'].append([len(q) - len(A[k]), round(share(P[k], A[k], q), 3), q])
        with I.lock:
            with open(LOG, 'a') as h: h.write(json.dumps(r) + '\n')
            b = len(I.read_submission(R / 'data/best.csv')[k])
            if r['prog'] and len(r['prog']) < b: print('NEW BEST', k, b, '->', len(r['prog']), flush=True); I.put_best(k, r['prog'])
            print(k, 'start', r['start'], 'set', r['set'], 'prog', r['proglen'], 'core h', r['core_h'], flush=True)
            try:
                I.git('add', 'far', 'data/best.csv'); I.git('commit', '-m', f"Far starts, seed {SEED}: {k} {r['start']} -> set {r['set']}, program {r['proglen']}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01RJ5rxNf4P31z6P4Lx7jdRT")
                I.subprocess.run(['git', '-C', str(R), 'push', '-q', 'origin', I.BRANCH])
            except I.subprocess.CalledProcessError as e: print('GIT', e.stderr[-300:], flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(f, [k for k in S if k not in D]))
def report():
    for r in done().values(): print(r['k'], 'start', r['start'], 'sets', r['ends'], 'shortest', r['set'], 'program', r['proglen'], 'kept of start', r['kept_set'], 'share with bank: start', r['share_start_bank'], 'end', r['share_end_bank'], 'core h', r['core_h'], '| copies above bank / share', [c[:2] for c in r['copies']], 'USABLE' if any(c[0] <= 3 and c[1] < .1 for c in r['copies']) else 'not usable')
if __name__ == '__main__': {'check': check, 'run': run, 'report': report}[sys.argv[1]]()
