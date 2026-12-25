"""Leashed search on independent puzzles. Plan, settings and pass marks: PLAN.md, section 'Leash test'. The run itself follows indep/indep.py (branch claude/independent-puzzles),
so the two can be compared run by run; only the engine (bin/gcleash) and the leash options differ.
  python3 leash/leash.py try SECS SEED "OPTIONS" IDS...   runs for choosing the settings, 4 at a time, log leash/tuning.jsonl
  python3 leash/leash.py run                              the 12 runs of the test, log leash/results.jsonl; finished runs are skipped
  python3 leash/leash.py report FILE                      one line per run and the summary"""
import csv, io, json, re, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R)); csv.field_size_limit(10**9)
from santa.core import load_puzzles, read_submission, replay, values_of
OLD = '047866e'; REP, RPL = 75, 2; TMP = R / 'runs/leash'; PUZ = R / 'data/puzzles.csv'; lock = threading.Lock()
TEST = ['scored_' + x for x in '0033 0083 0098 0215 0411 0447 0576 0628 0677 0799 0837 0875'.split()]
FINAL = ('shi=10 lam=2 lb=40', 2000, 149)   # (options, seconds, first seed), fixed in PLAN.md before the test
def git(*a): return subprocess.run(['git', '-C', str(R), *a], check=True, capture_output=True, text=True).stdout
def bank(rev):
    rd = csv.reader(io.StringIO(git('show', f'{rev}:data/best.csv'))); next(rd); return {k: json.loads(p) for k, p in rd}
def leg(P, k, prog, opt, seed, cool, tag, rep=REP):
    TMP.mkdir(parents=True, exist_ok=True); t = f'{TMP}/{tag}'; n = replay(P[k], prog)
    Path(t + '.cfg').write_text(f'a deep=1 h=1 M=200 shr=0.03 slo=0.08 plan=7 seg=24 n=8 k=2 rlim=99 rpl={RPL} {opt}\n')
    Path(t + '.jobs').write_text(f'J {k} {cool} {seed} {n}\n' + ''.join('%s %d %d %d\n' % tuple(x) for x in prog)); Path(t + '.out').unlink(missing_ok=True); t0 = time.time()
    o = subprocess.run([str(R / 'bin/gcleash'), '--puzzles', str(PUZ), '--best', str(R / 'data/best.csv'), '--ref', '1000', '--jobs', t + '.jobs', '--threads', '1', '--secs', str(cool), '--cyc', str(cool),
                        '--repair', str(rep), '--cpu', '1', '--rb', '0.5', '--cfg', t + '.cfg', '--out', t + '.out'], capture_output=True, text=True).stdout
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
        try: replay(P[k], c); ok.append(c)          # checks the targets, the value limit and the 48 registers
        except (ValueError, TypeError): print('INVALID', tag, len(c), flush=True)
    ok.sort(key=len); end = ok[0] if ok else None; H = lambda v: set(v) - set(P[k].starts) - set(P[k].targets); hs = H(values_of(P[k], prog)); kept = lambda S: round(len(hs & H(S)) / len(hs), 4)
    lost = [[float(m[1]), *map(int, m[2].split())] for m in re.finditer(r'POP s ([\d.]+) .*\| LOST(.*)', o)]; pay = re.search(r'paid (\d+) refused (\d+)', o); ev = re.search(r'add (\d+) rem (\d+) .*?rb (\d+)', o)
    return dict(k=k, tag=tag, opt=opt, seed=seed, secs=cool, start=n, helpers=len(hs), set=min([len(best)] + raw), ends=[len(s) for s in sets], proglen=len(end) if end else None, kept_set=kept(best), kept_ends=[kept(s) for s in sets],
                kept_prog=kept(values_of(P[k], end)) if end else None, lost=lost, paid=[int(x) for x in pay.groups()] if pay else None, events=[int(x) for x in ev.groups()] if ev else None, core_h=round((time.time() - t0) / 3600, 3), prog=end)
def load(f): return [json.loads(l) for l in open(f)] if Path(f).exists() else []
def save(r, f, commit):
    with lock:
        with open(f, 'a') as h: h.write(json.dumps(r) + '\n')
        line(r)
        if commit:
            try: git('add', 'leash'); git('commit', '-m', f"Leash test: {r['k']} {r['start']} -> set {r['set']}, program {r['proglen']}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01RJ5rxRRLiQGBYjef4diFwL"); git('push', '-q', 'origin', 'claude/meta-analysis')
            except subprocess.CalledProcessError as e: print('GIT', e.stderr[-300:], flush=True)
def line(r): print(r['tag'], 'start', r['start'], 'set', r['set'], 'prog', r['proglen'], 'kept %.2f of %d' % (r['kept_set'], r['helpers']), 'lost while cooling', [round(sum(x[1:]) / 8) for x in r['lost'][::4]] + [round(sum(r['lost'][-1][1:]) / 8)] if r['lost'] else '-', 'core h', r['core_h'], flush=True)
def go(J, f, commit=False):
    P = load_puzzles(PUZ); A = bank(OLD); D = {r['tag'] for r in load(f)}
    def one(x):
        k, opt, seed, secs, tag = x
        if tag in D: return
        try: save(leg(P, k, A[k], opt, seed, secs, tag), f, commit)
        except Exception as e: print('FAILED', x, repr(e)[:600], flush=True)
    with ThreadPoolExecutor(4) as e: list(e.map(one, J))
def report(f):
    q = load(f); m = lambda v: sum(v) / len(v); se = lambda v: (sum((x - m(v))**2 for x in v) / (len(v) - 1) / len(v))**.5 if len(v) > 1 else 0; G = {}
    for r in q: line(r); G.setdefault((r['opt'], r['secs']), []).append(r)
    for g, v in G.items(): x = [r['set'] - r['start'] for r in v]; print(g, f"n {len(v)} beat the start {sum((r['proglen'] or 999) < r['start'] for r in v)}, set - start {m(x):+.2f} (se {se(x):.2f}), kept {m([r['kept_set'] for r in v]):.2f}, core h {sum(r['core_h'] for r in v):.2f}")
if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'try': go([(k if k.startswith('s') else 'scored_' + k, o, int(a[3]), int(a[2]), f"{k[-4:]}_{re.sub('[ =]', '', o)}_{a[2]}_{a[3]}") for k in a[5:] for o in a[4].split(';')], R / 'leash/tuning.jsonl')
    elif a[1] == 'run': go([(k, FINAL[0], FINAL[2] + i, FINAL[1], f'{k}_leash_{FINAL[2] + i}') for i, k in enumerate(TEST)], R / 'leash/results.jsonl', True)
    else: report(a[2])
