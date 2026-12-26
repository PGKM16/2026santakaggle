import sys;sys.path.insert(0,'runs/moves')
from core2 import *
import statistics as st
J=[]
for k in ('scored_0281_10','scored_0318_10','scored_0481_10','scored_0765_10'):
    V=vals(k);S=sets(k)
    for q in (0,1,2,7,8,9,10):
        core=[v for v in S[q] if V[q].get(v,0)>=9]
        for m in ([len(core)] if q else [3,6,9,len(core)]):
            for s in (11,12): J.append((k,q,core[:m],24,s,len(S[q]),len(core)))
    J+=[(k,0,[],24,s,0,0) for s in (11,12,13,14)]
def f(j): return j,[len(e) for e in pop(*j[:5])]
G={}
with ThreadPoolExecutor(4) as e:
    for j,E in e.map(f,J): G.setdefault((j[0],j[1],len(j[2]),j[5],j[6]),[]).append(min(E))
for x,v in G.items(): print(x[0][7:11],'set',x[1],'parent',x[3],'full core',x[4],'frozen',x[2],'-> shortest per run',v,flush=True)
