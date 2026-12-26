"""Exp R4: may the value 1 leave during the cooling (fr1=1, tools/build_ban.py of gifted-mayer, exp M25)? 12 mixed puzzles of exp M14, starts = bank of commit 1bcfd83, q8, shi=5, 2000 s, seed 226.
  python3 relay/fr1.py run        first all 12 with fr1=1, then the same 12 with fr1=0; finished runs are skipped     python3 relay/fr1.py report"""
import json, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
import relay as r
from santa.core import load_puzzles, replay, values_of
IDS = ['scored_' + x for x in '0849 0508 0764 0573 0663 0466 0397 0915 0012 0795 0030 0670'.split()]; LOG = r.R / 'relay/fr1.jsonl'
M14 = dict(zip(IDS, (175, 171, 173, 160, 165, 165, 168, 164, 159, 164, 174, 155)))   # final sets of seed 140, fr1=0, PLAN.md of gifted-mayer
def done(): return {x['tag']: x for x in map(json.loads, open(LOG))} if LOG.exists() else {}
def run():
    P = load_puzzles(r.PUZ); A = r.bank('1bcfd83'); assert sum(map(len, A.values())) == 123588
    for k in IDS: replay(P[k], A[k])
    D = done()
    def f(x):
        fr, k = x; tag = f'fr{fr}_{k}'
        if tag in D: return
        d = r.leg(P, k, A[k], 5, 226, tag, cool=2000, exe=r.R / 'bin/gcrban', extra=f' fr1={fr}', rep=100)
        fin = [l.split()[2:] for l in open(r.TMP / f'{tag}.log') if l.startswith('FSET')]
        d.update(fr1=fr, one_start=1 in values_of(P[k], A[k]), one_set=1 in d['setvals'], one_copies=sum('1' in s for s in fin), copies=len(fin)); r.save(P, d, LOG)
    with ThreadPoolExecutor(4) as e: list(e.map(f, [(fr, k) for fr in (1, 0) for k in IDS]))
def report():
    D = done(); g = lambda fr: {k: D[f'fr{fr}_{k}'] for k in IDS if f'fr{fr}_{k}' in D}; on, off = g(1), g(0)
    for k in IDS: print(k[-4:], 'M14', M14[k], *(f"| fr1={n}: start {q[k]['start']} set {q[k]['set']} prog {q[k]['proglen']} one: start {q[k]['one_start']:d} set {q[k]['one_set']:d} copies {q[k]['one_copies']}/{q[k]['copies']} kept {q[k]['kept_set']:.2f}" for n, q in ((1, on), (0, off)) if k in q))
    for n, b in (('seed 140 (M14)', M14), ('seed 226 fr1=0', {k: v['set'] for k, v in off.items()})):
        d = [on[k]['set'] - b[k] for k in IDS if k in on and k in b]
        if len(d) > 1: print(f'fr1=1 minus {n}: n {len(d)} mean {st.mean(d):+.2f} se {st.stdev(d) / len(d)**.5:.2f} shorter {sum(x < 0 for x in d)} equal {sum(x == 0 for x in d)} longer {sum(x > 0 for x in d)}')
    for n, q in ((1, on), (0, off)): print(f'fr1={n}: final sets with a 1: {sum(v["one_set"] for v in q.values())} of {len(q)}')
if __name__ == '__main__': dict(run=run, report=report)[sys.argv[1]]()
