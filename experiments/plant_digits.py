"""Exp M28, step 2: is the search worse on 18-digit than on 12-digit targets when a solution of known length exists?
Plants (bounds/transplant.py, taken from claude/new-methods): the bank program of a real puzzle run again from new starting values; its results at the places of the old targets are the new targets,
so a program with the anatomy and the length of a bank program exists. 2 x 2: mixed / independent, 12 / 18 digits, 4 sources each (random draw, fixed below by PICK).
Start: compact neutral start of relay-runs (slope/slope.py, compact()), nothing from a known program. Engine bin/gcpopf (tools/build_popfix.py: gcpop hangs at 300 s on sets this large), q8, shi=20, seed 128, time by CPU clock.
Second arm dp=0.3 (18 digits, 300 s): near-miss search only in 30 % of the rebuilds that qualify.
Plants stay in runs/plantd/ (derived from competition data).  usage: python3 experiments/plant_digits.py make | run | show"""
import collections, csv, json, random, re, statistics as st, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import *
W = Path('runs/plantd'); W.mkdir(parents=True, exist_ok=True); F = W / 'plants.json'; LOG = Path('data/plant_digits.jsonl'); SEED = 128
#--- compact() from claude/relay-runs:slope/slope.py, unchanged
def compact(p):
    """Neutral start that uses nothing from a known program: 43 shared values (1..20 and numbers up to about 2000, all one step from earlier ones), then every target is taken apart backwards:
    t = q * m +- r with m, r shared and m | t -+ r, m as large as possible (beam of 300 quotients), until q is shared. About 2 instructions per 9 bits; base 32 needs 2 per 5 bits."""
    s = len(p.starts); reg = {}; o = []; free = list(range(47, -1, -1)); R = {i: v for i, v in enumerate(p.starts)}; free = [i for i in free if i not in R]; reg = {v: i for i, v in R.items()}
    def add(op, a, b, v): d = free.pop(0); o.append([op, reg[a], reg[b], d]); reg[v] = d
    x = p.starts[0]; add('/', x, x, 1) if 1 not in reg else None
    for v in range(2, 21):
        if v not in reg: a = next(a for a in range(1, v) if a in reg and v - a in reg); add('+', a, v - a, v)
    v = 23
    while len(free) > 2:        # geometric ladder 23 .. 2000, odd numbers preferred
        n = len(free) - 2; goal = 23 * (2000 / 23) ** (1 - n / 24) if n < 24 else 23
        C = [(abs(c - goal) / goal + (c % 2 == 0) * .1, c, op, a, b) for a in reg for b in reg for op, c in (('+', a + b), ('*', a * b), ('-', a - b)) if c > 20 and c not in reg]
        _, c, op, a, b = min(C); add(op, a, b, c)
    acc = free[0]; S = sorted(reg)
    for t in p.targets:
        B = [(t, None)]; end = None
        if t in reg: continue
        while end is None:
            N = {}
            for q in B:
                for z in S:
                    for sg in (1, -1):
                        w = q[0] - sg * z
                        if w > 0:
                            for m in S:
                                if m > 1 and w % m == 0 and w // m not in N: N[w // m] = (w // m, q, m, z, sg)
                for m in S:
                    if m > 1 and q[0] % m == 0: N[q[0] // m] = (q[0] // m, q, m, 0, 1)
            end = next((n for n in N.values() if n[0] in reg), None); B = sorted(N.values(), key=lambda n: n[0])[:300]
        cur = reg[end[0]]; n = end
        while n[1] is not None:
            o.append(['*', cur, reg[n[2]], acc]); cur = acc
            if n[3]: o.append(['+' if n[4] > 0 else '-', acc, reg[n[3]], acc])
            n = n[1]
    replay(p, o); return o
def make():
    from bounds.transplant import make as tp
    P = load_puzzles('data/puzzles.csv'); B = read_submission('data/best.csv'); R = {r['id']: r for r in csv.DictReader(open('runs/bounds.csv'))}; C = collections.defaultdict(list); O = []
    for k in sorted(P):
        if len(P[k].targets) >= 28: C[R[k]['family'], sorted(len(str(t)) for t in P[k].targets)[-5]].append(k)
    for g in (('mixed', 12), ('independent', 12), ('mixed', 18), ('independent', 18)):
        L = C[g]; random.Random(28).shuffle(L); n = 0
        for k in L:
            x = next((y for y in (tp(k, s, 0.1, 300) for s in range(4)) if y), None)
            if not x: continue
            for arm, p, ln in (('plant', Puzzle(x['id'], tuple(x['starts']), tuple(x['targets']), x['limit'], 48), x['Lp']), ('real', P[k], len(B[k]))):
                s = compact(p); O.append(dict(id=p.id, arm=arm, src=k, fam=g[0], dig=g[1], known=ln, starts=p.starts, targets=p.targets, limit=p.limit, start=s)); print(g, arm, p.id, 'known', ln, 'start', len(s), 'values', len(set(values_of(p, s))), flush=True)
            n += 1
            if n == 4: break
    F.write_text(json.dumps(O))
lock = threading.Lock()
def one(j):
    x, secs, opt = j; p = Puzzle(x['id'], tuple(x['starts']), tuple(x['targets']), x['limit'], 48); t = W / f"{p.id}_{secs}{opt}"; g = x['start']; assert is_valid(p, g)
    with open(f'{t}.csv', 'w', newline='') as h: w = csv.writer(h); w.writerow(['id', 'starting_values', 'targets', 'value_limit', 'registers']); w.writerow([p.id, json.dumps(list(p.starts)), json.dumps(list(p.targets)), p.limit, 48])
    Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.out').unlink(missing_ok=True); Path(f'{t}.cfg').write_text('q8 deep=1 h=1 M=200 shi=20 slo=0.08 shr=0.03 plan=7 n=8 seg=24 k=2 ' + opt + '\n')
    Path(f'{t}.jobs').write_text(f'J {p.id} {secs} {SEED} {len(g)}\n' + ''.join('%s %d %d %d\n' % tuple(i) for i in g))
    r = subprocess.run(['bin/gcpopf', '--puzzles', f'{t}.csv', '--best', f'{t}.best', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', str(secs), '--cyc', str(secs), '--repair', str(max(3, secs // 20)), '--rb', '0.5', '--cpu', '1', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True, timeout=secs * 3 + 900)
    Path(f'{t}.txt').write_text(r.stdout + r.stderr); e = [[int(y.split('/')[0]) for y in l.split('len')[1].split()] for l in r.stdout.split('\n') if 'POP s' in l]; h = None
    L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []
    if L and L[0].startswith('R '): h = [[y[0], *map(int, y[1:])] for y in map(str.split, L[1:1 + int(L[0].split()[3])])]
    d = dict(id=p.id, arm=x['arm'], src=x['src'], fam=x['fam'], dig=x['dig'], known=x['known'], secs=secs, opt=opt, seed=SEED, set=min(e[-1]) if e else None, len=len(h) if h and is_valid(p, h) else None, adds=int((re.findall(r'EV add (\d+)', r.stdout) or [0])[0]))
    with lock: print(d, flush=True); LOG.open('a').write(json.dumps(d) + '\n')
def run():
    A = json.loads(F.read_text()); D = {(r['id'], r['secs'], r['opt']) for r in map(json.loads, LOG.open())} if LOG.exists() else set()
    J = [(x, s, o) for s, o in ((300, ''), (300, 'dp=0.3'), (1200, '')) for i in range(4) for x in A if (s == 300 or x['arm'] == 'plant') and (not o or x['dig'] == 18) if [y for y in A if (y['fam'], y['dig'], y['arm']) == (x['fam'], x['dig'], x['arm'])].index(x) == i]
    with ThreadPoolExecutor(4) as e: list(e.map(one, [j for j in J if (j[0]['id'], j[1], j[2]) not in D]))
def show():
    G = collections.defaultdict(list); E = {}
    for r in map(json.loads, LOG.open()):
        if r['set']: v = min(y for y in (r['set'], r['len']) if y); E[r['id'], r['secs'], r['opt']] = v; G[r['dig'], r['fam'], r['arm'], r['secs'], r['opt']].append((r['src'][-4:], r['known'], v, 100 * (v / r['known'] - 1), r['adds'] / r['secs']))
    for g, v in sorted(G.items()):
        q = [y[3] for y in v]; print(*g, '|', '  '.join(f'{a} {b}->{c}' for a, b, c, _, _ in v), f'| above known {st.mean(q):+.1f} %' + (f' (se {st.stdev(q) / len(q)**.5:.1f})' if len(q) > 1 else ''), f'| adds/s {st.mean(y[4] for y in v):.0f}')
    q = [v - E[i, t, ''] for (i, t, o), v in E.items() if o and (i, t, '') in E]
    if len(q) > 1: print(f'dp=0.3 against dp=1, 18 digits: {st.mean(q):+.2f} (se {st.stdev(q) / len(q)**.5:.2f}, {len(q)} pairs, shorter {sum(x < 0 for x in q)}, longer {sum(x > 0 for x in q)})')
globals()[sys.argv[1]]()
