"""Optimum / threshold ratio at length 10-35: random instances, engine from scratch (several seeds; it matches the exact solver on tiny ones)."""
import random,math,sys,statistics as st,collections
from concurrent.futures import ThreadPoolExecutor as X
from santa.core import Puzzle; from bounds.engine import run; from bounds.calibrate_exact import inst; from bounds.thresholds import thr
cfg=((4,10**3),(6,10**3),(6,10**4),(8,10**4),(10,10**5),(8,10**6)); 
for n,D in cfg:
    rng=random.Random(n*D); ps=[]
    for i in range(4):
        s,T=inst(rng,n,D,3,100,1000); ps.append(Puzzle(f'm{n}_{len(str(D))}_{i}',tuple(s),tuple(sorted(T)),20*D,48))
    out=run(ps,20,(1,2,3))
    with X(4) as ex: th=list(ex.map(lambda p:thr(p,2.6*n,8000),ps))
    r=[]
    for p,t in zip(ps,th):
        L=sorted(o['len'] or 999 for o in out if o['id']==p.id); r.append((L[0],round(t,1),L.count(L[0])))
    print(f'n={n} D=9e{len(str(D))-1} (best of 3 seeds, MC threshold, seeds agreeing):',r,'ratio %.3f'%(sum(x[0] for x in r)/sum(x[1] for x in r)),flush=True)
