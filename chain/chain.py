"""Seed 127: shi=5, 2000 s from end programs of seed 126 that are as long as the bank but share few helpers with it. Plan and reading: PLAN.md, section 'Chain'.
  python3 chain/chain.py pick | check | run | report"""
import json, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'indep')); import indep as I
R = I.R; LOG = R / 'chain/results.jsonl'; I.TMP = R / 'runs/chain'; REV = '0e4c0da'; SEED, SHI, SECS = 127, 5, 2000; ST = R / 'chain/starts.json'
IDS = ['scored_' + x for x in '0752 0652 0761 0039 0199 0131 0467 0723'.split()]
def share(p, a, b): x, y = (I.helpers(p, I.values_of(p, q)) for q in (a, b)); return len(x & y) / len(x)   # share of a's helpers also in b
def pick():
    P = I.load_puzzles(I.PUZ); A = I.bank(REV); out = {}
    for k in IDS:
        c = []
        for l in (R / f'runs/structured/{k}_20_126.log').read_text().splitlines():
            if l.startswith('FPROG'):
                x = l.split()[2:]; q = [[x[i], *map(int, x[i + 1:i + 4])] for i in range(0, len(x), 4)]
                if len(q) == len(A[k]): I.replay(P[k], q); c.append((share(P[k], A[k], q), q))
        c.sort(key=lambda t: t[0]); print(k, 'bank', len(A[k]), 'copies at bank length', len(c), 'shares', [round(s, 3) for s, _ in c]); out[k] = dict(share=round(c[0][0], 4), prog=c[0][1])
    json.dump(out, open(ST, 'w'))
def check():
    P = I.load_puzzles(I.PUZ); A = I.bank(REV); S = json.load(open(ST)); assert list(S) == IDS
    for k in IDS:
        n = I.replay(P[k], S[k]['prog']); assert n == len(S[k]['prog']) == I.replay(P[k], A[k]) and S[k]['prog'] != A[k], k; print(k, 'start', n, 'equals bank length, shares', S[k]['share'], 'ok')
    f = I.TMP / 'bank.csv'; I.TMP.mkdir(parents=True, exist_ok=True); f.write_text(I.git('show', f'{REV}:data/best.csv')); I.BESTF = f; return P, A, S
def done(): return {r['k']: r for r in map(json.loads, open(LOG))} if LOG.exists() else {}
def run():
    P, A, S = check(); D = done()
    def f(k):
        try: r = I.leg(P, k, S[k]['prog'], SHI, SEED, SECS)
        except Exception as e: print('FAILED', k, repr(e)[:600], flush=True); return
        r['share_start_bank'] = S[k]['share']; r['share_end_bank'] = round(share(P[k], A[k], r['prog']), 4) if r['prog'] else None
        with I.lock:
            with open(LOG, 'a') as h: h.write(json.dumps(r) + '\n')
            b = len(I.read_submission(R / 'data/best.csv')[k])
            if r['prog'] and len(r['prog']) < b: print('NEW BEST', k, b, '->', len(r['prog']), flush=True); I.put_best(k, r['prog'])
            print(k, 'start', r['start'], 'set', r['set'], 'prog', r['proglen'], 'core h', r['core_h'], flush=True)
            try:
                I.git('add', 'chain', 'data/best.csv'); I.git('commit', '-m', f"Chain, seed {SEED}: {k} {r['start']} -> set {r['set']}, program {r['proglen']}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01RJ5rxNf4P31z6P4Lx7jdRT")
                I.subprocess.run(['git', '-C', str(R), 'push', '-q', 'origin', I.BRANCH])
            except I.subprocess.CalledProcessError as e: print('GIT', e.stderr[-300:], flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(f, [k for k in IDS if k not in D]))
def report():
    for r in done().values(): print(r['k'], 'start', r['start'], 'sets', r['ends'], 'shortest', r['set'], 'program', r['proglen'], 'kept of start', r['kept_set'], 'share with bank: start', r['share_start_bank'], 'end', r['share_end_bank'], 'core h', r['core_h'])
if __name__ == '__main__': {'pick': pick, 'check': check, 'run': run, 'report': report}[sys.argv[1]]()
