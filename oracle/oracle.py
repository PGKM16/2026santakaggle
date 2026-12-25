"""Oracle test: the helpers that the old and a known shorter program share are frozen, the part that had to change is free. Plan and reading: PLAN.md, section 'Oracle test'.
  python3 oracle/oracle.py order          order of the replacement puzzles (seed 125, before any run)
  python3 oracle/oracle.py look [ID ...]  shape of the changed part (reading only)
  python3 oracle/oracle.py pick           first 12 puzzles that share 50-95 %, writes oracle/puzzles.json
  python3 oracle/oracle.py run [N]        next N runs;  report"""
import json, os, random, re, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'indep')); import indep as I
from santa.core import apply_op
R = I.R; HOT = R / 'runs/oracle_hot'; I.BIN = R / 'bin/gcoracle'; LOG = R / 'oracle/results.jsonl'; SEED, SHI = 125, 20; PJ = R / 'oracle/puzzles.json'; FIRST = json.load(open(R / 'indep/puzzles.json'))
def order(): q = sorted(set(I.pool()) - set(FIRST)); random.Random(125).shuffle(q); return q
def recipes(p, prog):
    reg = dict(enumerate(p.starts)); d = {}
    for op, a, b, c in prog:
        x, y = reg[a], reg[b]; z = apply_op(op, x, y); d.setdefault(z, (x, y)); reg[c] = z
    return d
def pieces(d, part, via_targets=()):
    """sizes of the connected pieces of a set of helpers; via_targets: values that may link two pieces"""
    ok = set(part) | set(via_targets); par = {v: v for v in ok}
    def f(v):
        while par[v] != v: v = par[v]
        return v
    for v, xy in d.items():
        for u in xy:
            if v in ok and u in ok: par[f(v)] = f(u)
    return sorted(Counter(f(v) for v in part).values(), reverse=True)
def reached(p, d, part):
    """targets that use the part directly / anywhere below them"""
    def below(t):
        st = [t]; seen = set()
        while st:
            v = st.pop()
            if v in d and v not in seen: seen.add(v); st += d[v]
        return seen
    return sum(any(u in part for u in d.get(t, ())) for t in p.targets), sum(bool(below(t) & part) for t in p.targets)
def look(k, P, A, B):
    p = P[k]; assert I.replay(p, A[k]) > I.replay(p, B[k]); a, b = recipes(p, A[k]), recipes(p, B[k]); ha, hb = I.helpers(p, a), I.helpers(p, b); K = ha & hb; o, n = ha - hb, hb - ha; T = set(p.targets)
    return dict(k=k, old=len(A[k]), known=len(B[k]), helpers=len(ha), share=round(len(K) / len(ha), 3), replaced=len(o), new=len(n), pieces_old=pieces(a, o), pieces_new=pieces(b, n), pieces_old_via_targets=pieces(a, o, T), pieces_new_via_targets=pieces(b, n, T),
                targets=len(T), old_direct_any=reached(p, a, o), new_direct_any=reached(p, b, n)), K, o, n
def data(): return I.load_puzzles(I.PUZ), I.bank(I.OLD), I.bank(I.NEW)
def show(r): print(r['k'], f"{r['old']}->{r['known']} share {r['share']:.2f} replaced {r['replaced']} new {r['new']} | pieces old {len(r['pieces_old'])} {r['pieces_old'][:4]} new {len(r['pieces_new'])} {r['pieces_new'][:4]} | linked also through targets old {r['pieces_old_via_targets'][:3]} new {r['pieces_new_via_targets'][:3]} | targets direct/any old {r['old_direct_any']} new {r['new_direct_any']} of {r['targets']}")
def pick():
    P, A, B = data(); out = {}
    for k in list(FIRST) + order():
        if len(out) == 12: break
        if k not in P: raise SystemExit('row missing: ' + k)
        r = look(k, P, A, B)[0]; ok = .5 <= r['share'] <= .95; print('take' if ok else 'skip', end=' '); show(r)
        if ok: out[k] = r
    assert len(out) == 12; json.dump(out, open(PJ, 'w'), indent=1)
def one(k, P, A, B, seed=SEED, cool=I.COOL):
    _, K, o, n = look(k, P, A, B); HOT.mkdir(parents=True, exist_ok=True); (HOT / f'{k}.txt').write_text('\n'.join(map(str, sorted(o))) + '\n')
    f = HOT / 'old.csv'; f.exists() or f.write_text('id,program\n' + ''.join(k + ',"' + json.dumps(v).replace('"', '""') + '"\n' for k, v in A.items())); I.BESTF = f   # the engine never sees the shorter programs
    os.environ['GCR_HOT'] = str(HOT); I.TMP = R / 'runs/oracle'; r = I.leg(P, k, A[k], SHI, seed, cool); o_ = (I.TMP / f"{r['tag']}.log").read_text()
    m = re.search(r'REGION hot (\d+) frozen (\d+)', o_); assert m and int(m[1]) == len(o), (k, 'region not set', m and m[0]); lost = re.findall(r'FROZEN lost so far (\d+)', o_); assert lost and int(lost[-1]) == 0, (k, 'freeze leaked', lost)
    lens = [[int(x.split('/')[0]) for x in l.split(' len ')[1].split()] for l in re.findall(r'POP s .*', o_)]; r['best_over_time'] = [[round(cool * (i + 1) / len(lens)), min(v)] for i, v in enumerate(lens)]   # seconds, shortest pruned copy
    S = set(r['sethelpers']); r.update(frozen=int(m[2]), hot=len(o), shared_kept=round(len(S & K) / len(K), 3), old_part_back=len(S & o), known_new_found=len(S & n), known_new=len(n), trace=re.findall(r'POP s .*', o_)); return r
def done(): return {r['k']: r for r in map(json.loads, open(LOG))} if LOG.exists() else {}
def run(N=99):
    P, A, B = data(); Q = json.load(open(PJ)); ids = sorted(Q); random.Random(1).shuffle(ids)
    for k in ids: assert I.replay(P[k], A[k]) == Q[k]['old'] and I.replay(P[k], B[k]) == Q[k]['known']
    def f(k):
        try: r = one(k, P, A, B)
        except Exception as e: print('FAILED', k, repr(e)[:600], flush=True); return
        with I.lock:
            with open(LOG, 'a') as h: h.write(json.dumps(r) + '\n')
            cur = len(I.read_submission(R / 'data/best.csv')[k])
            if r['prog'] and len(r['prog']) < cur: print('NEW BEST', k, cur, '->', len(r['prog']), flush=True); I.put_best(k, r['prog'])
            print(k, 'start', r['start'], 'set', r['set'], 'prog', r['proglen'], flush=True)
            try:
                I.git('add', 'oracle', 'data/best.csv'); I.git('commit', '-m', f"Oracle test: {k} {r['start']} -> set {r['set']}, program {r['proglen']}\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01RJ5rxNf4P31z6P4Lx7jdRT")
                I.subprocess.run(['git', '-C', str(R), 'push', '-q', 'origin', I.BRANCH])
            except I.subprocess.CalledProcessError as e: print('GIT', e.stderr[-300:], flush=True)
    D = done(); 
    with ThreadPoolExecutor(4) as e: list(e.map(f, [k for k in ids if k not in D][:N]))
def report():
    Q = json.load(open(PJ)); D = done(); q = sorted(D.values(), key=lambda r: Q[r['k']]['replaced'])
    for r in q: print(r['k'], f"old {r['start']} known {Q[r['k']]['known']} set {r['set']} prog {r['proglen']} | changed part {Q[r['k']]['replaced']} | old part back {r['old_part_back']} of {r['hot']}, known new found {r['known_new_found']} of {r['known_new']}, shared kept {r['shared_kept']}")
    for r in q: print(r['k'], 'shortest copy minus old, every 1/24 of the time:', *[v - r['start'] for _, v in r['best_over_time']])
    if q: x = [r['set'] - r['start'] for r in q]; print(f"n {len(q)}, program below old {sum((r['proglen'] or 999) < r['start'] for r in q)}, set below old {sum(v < 0 for v in x)}, set-old mean {sum(x) / len(x):+.2f}, core h {sum(r['core_h'] for r in q):.1f}")
if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'order': print(*order())
    elif a[1] == 'look': P, A, B = data(); [show(look(k, P, A, B)[0]) for k in (a[2:] or [k for k in P if k in FIRST])]
    else: {'pick': pick, 'run': lambda: run(int(a[2]) if len(a) > 2 else 99), 'report': report}[a[1]]()
