"""Relay runs (R1, R2): chained partial melts against independent runs. Plan, pass marks and rules: PLAN.md, section 'Relay runs'.
  python3 relay/relay.py pick            choose the puzzles (fixed seed), writes relay/puzzles.json
  python3 relay/relay.py step1 | step2 SHI_B | rep SHI_B     run (resumes: finished legs are skipped)
  python3 relay/relay.py report"""
import csv, json, random, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R)); csv.field_size_limit(10**9)
from santa.core import load_puzzles, read_submission, replay, values_of
OLD = '047866e'; SECS = 2000; COOL = 1950; REP = 25   # one run = 2000 s: 1950 s cooling, at most 25 s placing (8 x 3 s) and 25 s repair
LOG = R / 'relay/results.jsonl'; TMP = R / 'runs/relay'; lock = threading.Lock(); PUZ = R / 'data/puzzles.csv'; BIN = R / 'bin/gcrelay'
def git(*a): return subprocess.run(['git', '-C', str(R), *a], check=True, capture_output=True, text=True).stdout
def bank(rev):
    rd = csv.reader(git('show', f'{rev}:data/best.csv').splitlines()); next(rd); return {k: json.loads(p) for k, p in rd}
def pairs():
    """mixed puzzles of 150-200 instructions among the 146 pairs of E16: id -> (old, new length)"""
    A, B = bank(OLD), bank('161ce56'); assert sum(map(len, A.values())) == 124127 and sum(map(len, B.values())) == 123905
    F = {r['id']: r['family'] for r in csv.DictReader(open(R / 'data/bounds.csv'))}; C = {r['id']: r['source'] for r in csv.DictReader(open(R / 'docs/credits_22dec.csv'))}
    q = [k for k in sorted(A) if len(A[k]) > len(B[k]) and C[k] == 'takuyakataiwa22fb055']; assert len(q) == 146
    return {k: (len(A[k]), len(B[k])) for k in q if F[k] == 'mixed' and 150 <= len(A[k]) <= 200}
def pick():
    q = pairs(); ids = sorted(q); random.Random(100).shuffle(ids)
    json.dump({n: {k: q[k] for k in sorted(ids[a:a + 8])} for n, a in (('step1', 0), ('step2', 8), ('repeat', 16))}, open(R / 'relay/puzzles.json', 'w'), indent=1)
def helpers(p, vals): return set(vals) - set(p.starts) - set(p.targets)
def leg(P, k, prog, shi, seed, tag, cool=COOL, puz=PUZ, exe=BIN, extra='', rep=REP):
    TMP.mkdir(parents=True, exist_ok=True); t = f'{TMP}/{tag}'; n = replay(P[k], prog)
    Path(t + '.cfg').write_text(f'a deep=1 h=1 M=200 shr=0.03 shi={shi} slo=0.08 plan=7 seg=24 n=8 k=2 rlim=3 rpl=3{extra}\n')
    Path(t + '.jobs').write_text(f'J {k} {cool} {seed} {n}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in prog)); Path(t + '.out').unlink(missing_ok=True); t0 = time.time()
    o = subprocess.run([str(exe), '--puzzles', str(puz), '--best', str(R / 'data/best.csv'), '--ref', '1000', '--jobs', t + '.jobs', '--threads', '1', '--secs', str(cool), '--cyc', str(cool),
                        '--repair', str(rep), '--cpu', '1', '--rb', '0.5', '--cfg', t + '.cfg', '--out', t + '.out'], capture_output=True, text=True).stdout
    Path(t + '.log').write_text(o); assert re.search(rf'start {n} ', o), (tag, 'engine started from another length', o[-500:])
    sets = [list(map(int, l.split()[2:])) for l in o.splitlines() if l.startswith('FSET')]; assert sets, (tag, o[-500:])
    raw = [int(x) for x in re.findall(r'REP unfit [1-9]\d* min (\d+)', o) if int(x)]; best = min(sets, key=len); cand = []
    for l in o.splitlines():
        if l.startswith('FPROG'): x = l.split()[2:]; cand.append([[x[i], int(x[i + 1]), int(x[i + 2]), int(x[i + 3])] for i in range(0, len(x), 4)])
    cur = None
    for l in Path(t + '.out').read_text().split('\n') + ['.']:
        x = l.split()
        if x and x[0] in ('+', '-', '*', '/') and cur is not None: cur.append([x[0], *map(int, x[1:])])
        else:
            if cur: cand.append(cur)
            cur = [] if x and x[0] == 'R' else None
    ok = []
    for c in cand:
        try: replay(P[k], c); ok.append(c)
        except (ValueError, TypeError): print('INVALID', tag, len(c), flush=True)
    ok.sort(key=len); end = ok[0] if ok else None; hs = helpers(P[k], values_of(P[k], prog)); h = lambda S: len(hs & helpers(P[k], S)) / len(hs)
    return dict(k=k, tag=tag, shi=shi, seed=seed, start=n, set=min([len(best)] + raw), setvals=best, ends=[len(s) for s in sets], prog=end, proglen=len(end) if end else None,
                kept_set=h(best), kept_prog=h(values_of(P[k], end)) if end else None, cpu=cool, wall=round(time.time() - t0), startprog=prog)
def put_best(k, prog):
    """replace one line of data/best.csv; the local puzzles.csv may hold only our puzzles, so write_submission would drop all others. prog was replayed in leg()."""
    f = R / 'data/best.csv'; L = f.read_text().splitlines(); i = [i for i, l in enumerate(L) if l.startswith(k + ',')]; assert len(i) == 1 and len(L) == 1001
    L[i[0]] = k + ',"' + json.dumps(prog, separators=(',', ':')).replace('"', '""') + '"'; g = f.with_suffix('.tmp'); g.write_text('\n'.join(L) + '\n'); assert len(read_submission(g)) == 1000; g.replace(f)
def done(): return {r['tag']: r for r in map(json.loads, open(LOG))} if LOG.exists() else {}
def save(P, r, log=LOG):
    with lock:
        with open(log, 'a') as f: f.write(json.dumps(r) + '\n')
        B = read_submission(R / 'data/best.csv'); k = r['k']
        if r['prog'] and len(r['prog']) < len(B[k]): print('NEW BEST', k, len(B[k]), '->', len(r['prog']), flush=True); B[k] = r['prog']; put_best(k, r['prog'])
        print(r['tag'], 'start', r['start'], 'set', r['set'], 'prog', r['proglen'], 'kept %.2f' % r['kept_set'], flush=True)
        try:   # the result line is already on disk; a git problem must not stop the queue, the next save commits it
            git('add', 'relay', 'slope', 'grow', 'data/best.csv'); git('commit', '-m', f"Runs: {r['tag']} {r['start']} -> set {r['set']}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01RJ5rxQsdUa6bTCUC3K2k6p")
            subprocess.run(['git', '-C', str(R), 'push', '-q', 'origin', 'claude/relay-runs'])
        except subprocess.CalledProcessError as e: print('GIT', e.stderr[-300:], flush=True)
def step1():
    P = load_puzzles(PUZ); A = bank(OLD); Q = json.load(open(R / 'relay/puzzles.json'))['step1']; D = done(); J = [(k, s) for k in Q for s in (2.5, 5, 10)]; random.Random(1).shuffle(J)
    for k in Q: assert replay(P[k], A[k]) == Q[k][0], k
    def f(x): k, s = x; tag = f's1_{k}_{s}'; tag in D or save(P, leg(P, k, A[k], s, 100, tag))
    with ThreadPoolExecutor(4) as e: list(e.map(f, J))
def step2(shiB, name='step2', seeds=(101, 102, 103)):
    """A: three runs from the old program at shi=10. B: three legs; both arms use the same three seeds."""
    P = load_puzzles(PUZ); A = bank(OLD); Q = json.load(open(R / 'relay/puzzles.json'))[name]
    for k in Q: assert replay(P[k], A[k]) == Q[k][0], k
    def f(x):
        k, arm = x; D = done(); cur = A[k]; best = A[k]
        for i, s in enumerate(seeds):
            tag = f'{name}_{arm}{i + 1}_{k}'; r = D.get(tag)
            if not r: r = leg(P, k, A[k] if arm == 'A' else cur, 10 if arm == 'A' else shiB, s, tag); r['kept_old'] = kept_old(P[k], A[k], r['setvals']); save(P, r)
            if r['prog'] and len(r['prog']) <= len(best): best = r['prog']
            cur = r['prog'] if r['prog'] and len(r['prog']) <= r['start'] + 3 else best   # rule for legs that do not fit or end too long, fixed in PLAN.md
    J = [(k, a) for k in Q for a in 'AB']; random.Random(2).shuffle(J)
    with ThreadPoolExecutor(4) as e: list(e.map(f, J))
def kept_old(p, old, S): h = helpers(p, values_of(p, old)); return len(h & helpers(p, S)) / len(h)
def report():
    D = done(); m = lambda v: sum(v) / len(v)
    for s in (2.5, 5, 10):
        q = [r for r in D.values() if r['tag'].startswith('s1_') and r['shi'] == s]
        if q: print(f"shi {s}: n {len(q)} kept {m([r['kept_set'] for r in q]):.2f} (min {min(r['kept_set'] for r in q):.2f} max {max(r['kept_set'] for r in q):.2f}) set - start {m([r['set'] - r['start'] for r in q]):+.2f}")
    for name in ('step2', 'repeat'):
        d = []
        for k in json.load(open(R / 'relay/puzzles.json'))[name]:
            v = {a: [D.get(f'{name}_{a}{i}_{k}') for i in (1, 2, 3)] for a in 'AB'}
            if not all(v['A'] + v['B']): continue
            a, b = (min(r['set'] for r in v[x]) for x in 'AB'); d.append((a - b) / a); print(k, v['A'][0]['start'], *(f"{x}: " + ' '.join(f"{r['start']}->{r['set']}/{r['proglen']}({r['kept_old']:.2f})" for r in v[x]) for x in 'AB'))
        if d: sd = (sum((x - m(d))**2 for x in d) / max(1, len(d) - 1))**.5; print(name, f"B shorter by {100 * m(d):.2f} % (se {100 * sd / len(d)**.5:.2f}), shorter on {sum(x > 0 for x in d)} of {len(d)}")
if __name__ == '__main__':
    a = sys.argv
    {'pick': pick, 'step1': step1, 'report': report, 'step2': lambda: step2(float(a[2])), 'rep': lambda: step2(float(a[2]), 'repeat', (104, 105, 106))}[a[1]]()
