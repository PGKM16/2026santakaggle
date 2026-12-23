"""Exp 27c: are the lower layers optimal given the top? Keep every cone value >= 2^THETA of a best program with its
recipe; the interface I = values < 2^THETA that the kept recipes read, plus targets < 2^THETA. Rebuild I from the starts
alone with the exp 16 machinery (enum + CP-SAT minimum union), round by round so later values can use earlier ones.
Compared: reference values < 2^THETA vs rebuilt. usage: python3 experiments/layer_bottom.py ID[,ID..] [THETA=30] [K=5] [CAP=300] [ROUNDS=10]"""
import sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from layer_cut import P, B, enum, select
from santa.core import recipes_of, needed_recipes, replay
from santa.schedule import schedule

def run(k, TH, K, cap, rounds):
    p = P[k]; L = len(B[k]); t0 = time.time(); S = set(p.starts); th = 1 << TH
    full = needed_recipes(p, recipes_of(p, B[k])); top = {v: r for v, r in full.items() if v >= th}
    I = {a for (op, a, b) in top.values() for a in (a, b)} | {t for t in p.targets}
    I = sorted(v for v in I if v < th and v not in S); low_ref = len(full) - len(top)
    rec = dict(top); pool = list(dict.fromkeys(p.starts)); open_t = list(I)
    print(f"{k}: L={L} top {len(top)} lower {low_ref}, interface {len(I)}", flush=True)
    for rd in range(rounds):
        if not open_t: break
        opts = enum(pool, p.limit, open_t, K, cap); chosen, indep, nT = select(opts)
        if not chosen: print(f"  round {rd}: nothing reachable"); break
        new = {v: r for v, r in chosen.items() if v not in rec and v not in pool}; rec.update(new)
        open_t = [t for t in open_t if t not in rec]; pool = list(dict.fromkeys(pool + list(new)))
        print(f"  round {rd}: {nT} reachable, independent {indep} -> joint {len(new)} new; open {len(open_t)}  {time.time()-t0:.0f}s", flush=True)
    fb = 0
    for t in open_t:
        st = [t]
        while st:
            v = st.pop()
            if v in rec or v in S: continue
            rec[v] = full[v]; fb += 1; st += [full[v][1], full[v][2]]
    dag = {}
    def emit(v):
        if v in S or v in dag: return
        op, a, b = rec[v]; emit(a); emit(b); dag[v] = rec[v]
    for t in p.targets: emit(t)
    lo2 = sum(v < th for v in dag)
    res = f"  fallback {fb}; rebuilt {len(dag)} vs best {L} ({len(dag)-L:+d}): lower {lo2} (was {low_ref})  {time.time()-t0:.0f}s"
    if len(dag) <= L:
        prg = schedule(p, dag, tries=64); res += f"; scheduled {replay(p, prg) if prg else 'FAILED'}"
    print(res, flush=True)

if __name__ == '__main__':
    a = sys.argv[1:] + [None] * 5; TH = int(a[1] or 30); K = int(a[2] or 5); cap = int(a[3] or 300); R = int(a[4] or 10)
    for k in a[0].split(','): run(k, TH, K, cap, R)
