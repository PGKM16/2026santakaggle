"""Cooler starts on independent puzzles. Plan and pass marks: PLAN.md, section 'Independent puzzles'.
  python3 indep/indep.py pick          choose the puzzles (fixed seed), writes indep/puzzles.json
  python3 indep/indep.py check         puzzle rows, start programs and lengths; no search
  python3 indep/indep.py run SEED [N]  the next N runs (default all); finished runs are skipped
  python3 indep/indep.py report [SEED]"""
import csv, json, random, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R)); csv.field_size_limit(10**9)
from santa.core import load_puzzles, read_submission, replay, values_of
OLD, NEW = '047866e', 'b1a61f7'; COOL, REP, RPL = 2000, 75, 2   # seconds: cooling, repair of short sets that do not fit (at most), placing per copy
LOG = R / 'indep/results.jsonl'; TMP = R / 'runs/indep'; PUZ = R / 'data/puzzles.csv'; BRANCH = 'claude/independent-puzzles'; BESTF = R / 'data/best.csv'; BIN = R / 'bin/gcrelay'; lock = threading.Lock()
def git(*a): return subprocess.run(['git', '-C', str(R), *a], check=True, capture_output=True, text=True).stdout
def bank(rev):
    rd = csv.reader(git('show', f'{rev}:data/best.csv').splitlines()); next(rd); return {k: json.loads(p) for k, p in rd}
def pool():
    """independent, old program 150-220 long, a shorter PUBLIC program published since: id -> [old, best public, today]"""
    A, B = bank(OLD), bank(NEW); assert sum(map(len, A.values())) == 124127 and sum(map(len, B.values())) == 123580; pub = {}
    F = {r['id']: r['family'] for r in csv.DictReader(open(R / 'data/bounds.csv'))}
    for r in csv.DictReader(git('show', 'dbedd79:data/improvements.csv').splitlines()):
        if r['source'] == 'public': pub[r['puzzle']] = min(pub.get(r['puzzle'], 9999), int(r['after']))
    return {k: [len(A[k]), pub[k], len(B[k])] for k in sorted(A) if F[k] == 'independent' and 150 <= len(A[k]) <= 220 and pub.get(k, 9999) < len(A[k])}
def pick():
    q = pool(); ids = sorted(q); random.Random(124).shuffle(ids); json.dump({k: q[k] for k in sorted(ids[:12])}, open(R / 'indep/puzzles.json', 'w'), indent=1)
    print('pool', len(q)); [print(k, *q[k]) for k in sorted(ids[:12])]
def helpers(p, vals): return set(vals) - set(p.starts) - set(p.targets)
def leg(P, k, prog, shi, seed, cool=COOL):
    TMP.mkdir(parents=True, exist_ok=True); tag = f'{k}_{shi}_{seed}'; t = f'{TMP}/{tag}'; n = replay(P[k], prog)
    Path(t + '.cfg').write_text(f'a deep=1 h=1 M=200 shr=0.03 shi={shi} slo=0.08 plan=7 seg=24 n=8 k=2 rlim=99 rpl={RPL}\n')
    Path(t + '.jobs').write_text(f'J {k} {cool} {seed} {n}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in prog)); Path(t + '.out').unlink(missing_ok=True); t0 = time.time()
    o = subprocess.run([str(BIN), '--puzzles', str(PUZ), '--best', str(BESTF), '--ref', '1000', '--jobs', t + '.jobs', '--threads', '1', '--secs', str(cool), '--cyc', str(cool),
                        '--repair', str(REP), '--cpu', '1', '--rb', '0.5', '--cfg', t + '.cfg', '--out', t + '.out'], capture_output=True, text=True).stdout
    Path(t + '.log').write_text(o); assert re.search(rf'start {n} ', o), (tag, 'engine started from another length', o[-500:])
    sets = [list(map(int, l.split()[2:])) for l in o.splitlines() if l.startswith('FSET')]; assert sets, (tag, o[-500:]); best = min(sets, key=len); cand = []
    raw = [int(x) for x in re.findall(r'REP unfit [1-9]\d* min (\d+)', o) if int(x)]
    for l in o.splitlines():
        if l.startswith('FPROG'): x = l.split()[2:]; cand.append([[x[i], int(x[i + 1]), int(x[i + 2]), int(x[i + 3])] for i in range(0, len(x), 4)])
    cur = None
    for l in (Path(t + '.out').read_text() if Path(t + '.out').exists() else '').split('\n') + ['.']:
        x = l.split()
        if x and x[0] in ('+', '-', '*', '/') and cur is not None: cur.append([x[0], *map(int, x[1:])])
        else:
            if cur: cand.append(cur)
            cur = [] if x and x[0] == 'R' else None
    ok = []
    for c in cand:
        try: replay(P[k], c); ok.append(c)
        except (ValueError, TypeError): print('INVALID', tag, len(c), flush=True)
    ok.sort(key=len); end = ok[0] if ok else None; hs = helpers(P[k], values_of(P[k], prog)); kept = lambda S: round(len(hs & helpers(P[k], S)) / len(hs), 4)
    return dict(k=k, tag=tag, shi=shi, seed=seed, secs=cool, start=n, set=min([len(best)] + raw), sethelpers=[v for v in best if v in helpers(P[k], best)], ends=[len(s) for s in sets], proglen=len(end) if end else None, kept_set=kept(best),
                kept_prog=kept(values_of(P[k], end)) if end else None, core_h=round((time.time() - t0) / 3600, 3), prog=end, startprog=prog)
def put_best(k, prog):
    """replace one line of data/best.csv; the local puzzles.csv holds only our puzzles. prog was replayed in leg()."""
    f = R / 'data/best.csv'; L = f.read_text().splitlines(); i = [i for i, l in enumerate(L) if l.startswith(k + ',')]; assert len(i) == 1 and len(L) == 1001
    L[i[0]] = k + ',"' + json.dumps(prog, separators=(',', ':')).replace('"', '""') + '"'; g = f.with_suffix('.tmp'); g.write_text('\n'.join(L) + '\n'); assert len(read_submission(g)) == 1000; g.replace(f)
def done(): return {r['tag']: r for r in map(json.loads, open(LOG))} if LOG.exists() else {}
def save(r):
    with lock:
        with open(LOG, 'a') as f: f.write(json.dumps(r) + '\n')
        k = r['k']; b = len(read_submission(R / 'data/best.csv')[k])
        if r['prog'] and len(r['prog']) < b: print('NEW BEST', k, b, '->', len(r['prog']), flush=True); put_best(k, r['prog'])
        print(r['tag'], 'start', r['start'], 'set', r['set'], 'prog', r['proglen'], 'kept %.2f' % r['kept_set'], 'core h', r['core_h'], flush=True)
        try:   # the result is already on disk; a git problem must not stop the queue
            git('add', 'indep', 'data/best.csv')
            git('commit', '-m', f"Independent puzzles: {r['tag']} {r['start']} -> set {r['set']}, program {r['proglen']}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01RJ5rxNf4P31z6P4Lx7jdRT")
            subprocess.run(['git', '-C', str(R), 'push', '-q', 'origin', BRANCH])
        except subprocess.CalledProcessError as e: print('GIT', e.stderr[-300:], flush=True)
def check():
    P = load_puzzles(PUZ); A = bank(OLD); B = bank(NEW); Q = json.load(open(R / 'indep/puzzles.json'))
    for k in Q: assert P[k].registers == 48 and replay(P[k], A[k]) == Q[k][0] and replay(P[k], B[k]) == Q[k][2], k; print(k, 'start', Q[k][0], 'public', Q[k][1], 'today', Q[k][2], 'ok')
    return P, A, Q
def run(seed, N=99):
    P, A, Q = check(); D = done(); ids = sorted(Q); random.Random(1).shuffle(ids)
    J = [(k, s) for k in ids for s in (10, 4) if f'{k}_{s}_{seed}' not in D][:N]   # both arms of a puzzle side by side, so machine load is shared
    def f(x):
        try: save(leg(P, x[0], A[x[0]], x[1], seed))
        except Exception as e: print('FAILED', x, repr(e)[:600], flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(f, J))
def report(seed=124):
    D = done(); Q = json.load(open(R / 'indep/puzzles.json')); T = {s: [] for s in (10, 4)}; d = []; m = lambda v: sum(v) / len(v); se = lambda v: (sum((x - m(v))**2 for x in v) / (len(v) - 1) / len(v))**.5 if len(v) > 1 else 0
    for k in Q:
        r = {s: D.get(f'{k}_{s}_{seed}') for s in (10, 4)}; [T[s].append(r[s]) for s in r if r[s]]
        print(k, 'old/public/today', *Q[k], '|', ' | '.join(f"shi {s}: set {r[s]['set']} prog {r[s]['proglen']} kept {r[s]['kept_set']:.2f}" for s in r if r[s]))
        if all(r.values()): d.append(r[4]['set'] - r[10]['set'])
    for s, q in T.items():
        if q: x = [r['set'] - r['start'] for r in q]; t = [r['set'] - Q[r['k']][2] for r in q]; print(f"shi {s}: n {len(q)}, beat old {sum((r['proglen'] or 999) < r['start'] for r in q)}, reach today {sum((r['proglen'] or 999) <= Q[r['k']][2] for r in q)}, below today {sum((r['proglen'] or 999) < Q[r['k']][2] for r in q)}, set-old {m(x):+.2f} (se {se(x):.2f}), set-today {m(t):+.2f}, kept {m([r['kept_set'] for r in q]):.2f}, core h {sum(r['core_h'] for r in q):.1f}")
    if d: print(f'set shi4 - shi10: {m(d):+.2f} (se {se(d):.2f}, n {len(d)})')
if __name__ == '__main__':
    a = sys.argv; {'pick': pick, 'check': check, 'run': lambda: run(int(a[2]), int(a[3]) if len(a) > 3 else 99), 'report': lambda: report(int(a[2]) if len(a) > 2 else 124)}[a[1]]()
