"""Does computing time pay more on long numbers? (plan in PLAN.md, "Slope")  4 puzzles with 18-digit and 4 with 15-digit targets, compact neutral start, 400 s and 1600 s, 2 seeds.
  python3 slope/slope.py starts      build and check the start programs        run / report / anatomy"""
import json, re, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'relay'))
import relay as r
from santa.core import load_puzzles, read_submission, replay, values_of
LONG = ['scored_' + x for x in '0494 0899 0476 0254'.split()]; MID = ['scored_' + x for x in '0849 0508 0397 0012'.split()]; LOG = r.R / 'slope/log.jsonl'
SEEDS = (118, 119); SECS = (400, 1600); REP = 40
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
def all_starts():
    P = load_puzzles(r.PUZ); f = r.R / 'slope/starts.json'
    if not f.exists(): f.write_text(json.dumps({k: compact(P[k]) for k in LONG + MID}))
    A = json.loads(f.read_text())
    for k in A: assert replay(P[k], A[k]) == len(A[k])
    return P, A
def starts():
    P, A = all_starts(); B = read_submission(r.R / 'data/best.csv')
    for k, g in A.items(): print(k, 'start', len(g), 'values', len(set(values_of(P[k], g))), 'digits', len(str(max(P[k].targets))), 'bank', len(B[k]))
def done(): return {x['tag']: x for x in map(json.loads, open(LOG))} if LOG.exists() else {}
def run():
    P, A = all_starts(); D = done()
    def f(x):
        s, z, k = x; tag = f'sl{s}_{z}_{k}'
        if tag in D: return
        d = r.leg(P, k, A[k], 20, z, tag, cool=s, exe=r.R / 'bin/gcstep', extra=' fr1=0', rep=REP); o = (r.TMP / f'{tag}.log').read_text()
        d.update(low=[min(int(y.split('/')[0]) for y in l.split('len')[1].split()) for l in o.split('\n') if 'POP s' in l], stat=[l for l in o.split('\n') if l.startswith(('  RB', 'CFG', '  LAST'))][:4]); d.pop('startprog'); r.save(P, d, LOG)
    J = [(s, z, k) for z in SEEDS for s in SECS for q in zip(LONG, MID) for k in q]
    with ThreadPoolExecutor(4) as e: list(e.map(f, J))
def report():
    D = done(); B = read_submission(r.R / 'data/best.csv'); m = st.mean; M = {}
    for name, ks in (('long', LONG), ('middle', MID)):
        L, G, W = [], [], []
        for k in ks:
            q = {s: [D[t]['set'] for z in SEEDS if (t := f'sl{s}_{z}_{k}') in D] for s in SECS}; pl = {s: [D[t]['proglen'] for z in SEEDS if (t := f'sl{s}_{z}_{k}') in D] for s in SECS}
            print(name, k[-4:], 'bank', len(B[k]), *(f'| {s} s sets {q[s]} programs {pl[s]}' for s in SECS))
            if all(q.values()): L.append(100 * (m(q[400]) - m(q[1600])) / 2 / m(q[400])); G.append(100 * (m(q[1600]) / len(B[k]) - 1)); W.append(m(q[400]) - m(q[1600]))
        if len(L) > 1: M[name] = m(L), st.stdev(L) / len(L)**.5; print(f'{name}: per doubling {M[name][0]:.2f} % (se {M[name][1]:.2f}) = {m(W) / 2:.1f} instructions, above the bank at 1600 s {m(G):.1f} % (se {st.stdev(G) / len(G)**.5:.1f})')
    if len(M) == 2: (a, x), (b, y) = M['long'], M['middle']; print(f'ratio {a / b:.2f}, difference {a - b:+.2f} (se {(x * x + y * y)**.5:.2f})')
if __name__ == '__main__': globals()[sys.argv[1]]()
