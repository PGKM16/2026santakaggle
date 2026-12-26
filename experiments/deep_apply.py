"""Exact shorter endings (depth M-1) for targets with M private instructions of a finished program, with the finished 48-register program.
argv: BANKCSV OUTDIR THREADS puzzle M [target|all] [plant=1]     needs data/puzzles.csv rows, bin/deep6, bin/gcraw (tools/build_sp.py) for the register schedule
plant=1: depth M instead (finds the existing ending again, tests the whole chain). Prints one RESULT line per target; every hit is written to OUTDIR/hits.jsonl, programs that replay to OUTDIR/<puzzle>_<length>_deep.txt"""
import json, os, subprocess, sys, tempfile, time; sys.path[:0] = ['.', 'experiments']
from deep_test import *; from exam import parse
ROOT = os.getcwd()
def order(p, S):     # value set -> instructions, one register per value (None if not derivable)
    reg = {}
    for i, x in enumerate(p.starts): reg.setdefault(x, i)
    want = {x for x in S if x not in reg}; o = []; n = 48; L = p.limit; new = True
    while want and new:
        new = {}
        for w in sorted(want):
            for a in reg:
                r = ('+', a, w - a) if w - a in reg else ('-', w + a, a) if w + a in reg else ('*', a, w // a) if w % a == 0 and w // a in reg else ('/', w * a, a) if w * a in reg else None
                if r: new[w] = r; break
        for w, (op, a, b) in new.items(): o.append([op, reg[a], reg[b], n]); reg[w] = n; n += 1; want.discard(w)
    return None if want else o
def schedule(p, o, length, tries=4):     # 48 registers: cold engine run from the value set; result checked by the referee
    best = None
    for s in range(tries):
        with tempfile.TemporaryDirectory() as d:
            open(d + '/p', 'w').write(f'{p.limit} {p.registers}\n{len(p.starts)} {" ".join(map(str, p.starts))}\n{len(p.targets)} {" ".join(map(str, p.targets))}\n'); json.dump(o, open(d + '/s', 'w'))
            r = subprocess.run([sys.executable, ROOT + '/methods/ref_gcg.py', d + '/p', str(s + 1), str(4 + 6 * s), 'rest=0', 'min=1', 'rep=15', 'shi=0.12', 'start=' + d + '/s'], cwd=d, env={**os.environ, 'GCG': ROOT + '/bin/gcraw'}, capture_output=True, text=True)
        for q in parse(r.stdout):
            try: n = replay(p, q)
            except Exception: continue
            if best is None or n < best[0]: best = n, q
        if best and best[0] <= length: break
    return best
if __name__ == '__main__':
    b, out, T, k, M = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]); which = sys.argv[6] if len(sys.argv) > 6 else 'all'; plant = 'plant=1' in sys.argv; os.makedirs(out, exist_ok=True)
    p = puzzle(k); prog = read_submission(b)['scored_' + k]; C = cones(p, prog); D = M if plant else M - 1; assert D in (5, 6), 'depth 5 or 6 only'
    X = [t for t in C if len(C[t][0]) == M and (which == 'all' or t == int(which))]
    for i, t in enumerate(X):
        t0 = time.time(); H, d, e = search(p, C[t][1], t, D, T); res = None; sets = {frozenset(h) for h in H}; ok = d.startswith('DONE')
        for h in H: open(out + '/hits.jsonl', 'a').write(json.dumps(dict(puzzle=k, target_index=p.targets.index(t), private=M, depth=D, length=len(prog), new_values=h)) + '\n')
        for S in sorted(sets, key=len)[:6]:
            o = order(p, set(C[t][1]) | S | {t}); r = o and schedule(p, o, len(o))
            if r and (res is None or r[0] < res[0]): res = r
            if res and res[0] <= len(prog) - M + D: break
        if res: open(f'{out}/{k}_{res[0]}_deep.txt', 'w').write('\n'.join(' '.join(map(str, x)) for x in res[1]) + '\n')
        print('RESULT', k, 'target', p.targets.index(t), 'digits', len(str(t)), 'private', M, 'depth', D, 'search', 'ok' if ok else 'FAILED ' + e[-200:], '| hits', len(H), 'distinct', len(sets), '| bank', len(prog), 'program', res and res[0], '| %.0f s |' % (time.time() - t0), d, flush=True)
    if not X: print('RESULT', k, 'no target with', M, 'private instructions')
