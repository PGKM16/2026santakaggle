"""Valley change from several solutions: engine runs with a frozen set (added as extra targets) and a forbidden list (GCR_BAN of bin/gcban).
run(job): job = dict(k, tag, seed, secs, freeze=[values], ban=[values], shi, opt, prog=start program or None). Run inside a worktree that has bin/gcban and data/puzzles.csv."""
import collections, json, os, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
sys.path.insert(0, '.')
from chain2 import chain2
from santa.core import *
P = load_puzzles('data/puzzles.csv'); W = Path('runs/mv'); W.mkdir(parents=True, exist_ok=True); LOG = W / 'log.jsonl'; ENG = os.environ.get('ENG', './bin/gcstep'); lock = threading.Lock()
def values(p, g):
    reg = dict(enumerate(p.starts)); s = []; q = set(p.starts)
    for o, a, b, d in g:
        x, y = reg[a], reg[b]; reg[d] = x + y if o == '+' else x - y if o == '-' else x * y if o == '*' else x // y
        if reg[d] not in q: s.append(reg[d]); q.add(reg[d])
    return s
def dce(p, g):   # drop dead instructions with respect to the targets of p
    g = [list(x) for x in g]
    reg = dict(enumerate(p.starts)); last = dict.fromkeys(range(48), -1); src = []; val = []
    for i, (o, a, b, d) in enumerate(g):
        x, y = reg[a], reg[b]; reg[d] = x + y if o == '+' else x - y if o == '-' else x * y if o == '*' else x // y; src.append((last[a], last[b])); val.append(reg[d]); last[d] = i
    need = set(); T = set(p.targets) - set(p.starts); st = []
    for t in T: st.append(val.index(t))
    while st:
        i = st.pop()
        if i < 0 or i in need: continue
        need.add(i); st += src[i]
    out = [x for i, x in enumerate(g) if i in need]; assert is_valid(p, out); return out
def chain(p):   # neutral start: base-32 digits of every target
    s = len(p.starts); one = 47; o = [['/', 0, 0, one]]; reg = {1: one}; free = list(range(s, 47)) + list(range(s)); c = free.pop(0)
    for d in range(2, 33): reg[d] = free.pop(0); o.append(['+', reg[d - 1], one, reg[d]])
    for t in p.targets:
        h = []
        while t: h.append(t % 32); t //= 32
        x = reg[h[-1]]
        if len(h) == 1: o.append(['*', x, one, c])
        for d in h[-2::-1]:
            o.append(['*', x, reg[32], c]); x = c
            if d: o.append(['+', c, reg[d], c])
    return o
def run(j):
    p = P[j['k']]; F = [v for v in j.get('freeze', []) if v not in p.targets and v not in p.starts]; q = replace(p, id=p.id + '_mv', targets=tuple(sorted(set(p.targets) | set(F))))
    t = W / f"{p.id}_{j['tag']}_{j['seed']}"; g = j.get('prog') or (chain2(q) if j.get('short') or j.get('auto') and len(values(q, chain(q))) > 480 else chain(q)); assert is_valid(q, g), t
    import csv
    with open(f'{t}.csv', 'w', newline='') as h: w = csv.writer(h); w.writerow(['id', 'starting_values', 'targets', 'value_limit', 'registers']); w.writerow([q.id, json.dumps(list(q.starts)), json.dumps(list(q.targets)), q.limit, 48])
    Path(f'{t}.ban').write_text(' '.join(map(str, [q.id, *j.get('ban', [])])) + '\n'); Path(f'{t}.best').write_text('id,program\n'); Path(f'{t}.out').unlink(missing_ok=True)
    Path(f'{t}.cfg').write_text(f"q8 deep=1 h=1 M=200 shi={j.get('shi', 20)} slo=0.08 shr=0.03 plan=7 n=8 seg=24 k=2 fr1=1 {j.get('opt', '')}\n")
    Path(f'{t}.jobs').write_text(f"J {q.id} {j['secs']} {j['seed']} {len(g)}\n" + ''.join('%s %d %d %d\n' % tuple(x) for x in g)); s = str(j['secs'])
    try: r = subprocess.run([ENG, '--puzzles', f'{t}.csv', '--best', f'{t}.best', '--jobs', f'{t}.jobs', '--threads', '1', '--secs', s, '--cyc', s, '--repair', str(max(3, j['secs'] // 20)), '--rb', '0.5', '--cfg', f'{t}.cfg', '--out', f'{t}.out'], capture_output=True, text=True, env={**os.environ, 'GCR_BAN': f'{t}.ban'}, timeout=j['secs'] * 2 + 120)
    except subprocess.TimeoutExpired: r = subprocess.CompletedProcess([], 1, '', 'TIMEOUT')
    L = Path(f'{t}.out').read_text().split('\n') if Path(f'{t}.out').exists() else []; h = None
    if L and L[0].startswith('R '): h = [[x[0], *map(int, x[1:])] for x in map(str.split, L[1:1 + int(L[0].split()[3])])]
    e = [[int(x.split('/')[0]) for x in l.split('len')[1].split()] for l in r.stdout.split('\n') if 'POP s' in l]; ok = bool(h) and is_valid(q, h)
    c = dce(p, h) if ok else None
    d = dict(k=p.id, tag=j['tag'], seed=j['seed'], secs=j['secs'], shi=j.get('shi', 20), nf=len(F), nb=len(j.get('ban', [])), set=min(e[-1]) if e else None, len=len(h) if ok else None, cut=len(c) if ok else None, low=[min(x) for x in e], freeze=F, ban=list(j.get('ban', [])), prog=c, err=r.stderr[-200:], src=j.get('src'))
    with lock: print(p.id[-4:], j['tag'], j['seed'], 'frozen', d['nf'], 'banned', d['nb'], 'set', d['set'], 'program', d['len'], 'cut', d['cut'], d['err'], flush=True); LOG.open('a').write(json.dumps(d) + '\n')
    return d
def pool(k, files=('baseline', '2000s', 'fr1')):
    return [r['prog'] for f in files for r in map(json.loads, open(f'data/roomfull_{f}.jsonl')) if r['k'] == k and r['prog']]
def counts(p, V): return collections.Counter(v for g in V for v in set(values(p, g)) - set(p.targets))
def go(J, n=4):
    with ThreadPoolExecutor(n) as ex: return list(ex.map(run, J))
