"""First-moment threshold (unlimited registers, re-association classes) for independent puzzles -> runs/thresholds.csv
usage: python3 -m bounds.thresholds small|big NPARTICLES [ids per cell]"""
import os,sys,csv,math,time
os.environ['OMP_NUM_THREADS']='1'
from concurrent.futures import ThreadPoolExecutor as X
from santa.core import *
from bounds.fm import log2E
from bounds.families import classify
from bounds.counting import lower_bound,Counter
def decade(p):
    d=10**(len(str(p.targets[0]))-1); return d,min(10*d,p.limit+1)
def is_ind(p): return len({len(str(t)) for t in p.targets})==1 and len(p.targets)>=5 and min(p.starts)>0
def thr(p,L0,N):
    n=len([t for t in p.targets if t not in p.starts]);lo,hi=decade(p);pts=[]
    L=max(n,round(L0)); seen={}
    for it in range(9):
        r=[log2E(L,n,p.starts,p.limit,lo,hi,R=999,N=N,seed=s)[0] for s in (1,2)]
        r=[x for x in r if x>-1e9]
        if not r: L+=max(2,L//25); continue
        m=max(r); seen[L]=m+math.log2(sum(2**(x-m) for x in r)/len(r)); y=seen[L]
        s=sorted(seen.items(),key=lambda z:abs(z[1]))
        if abs(s[0][1])<12 and L>60: return s[0][0]-s[0][1]/10.3
        up=[z for z in seen if seen[z]>0];dn=[z for z in seen if seen[z]<=0]
        if up and dn and min(up)-max(dn)==1: a,b=max(dn),min(up);return a+(0-seen[a])/(seen[b]-seen[a])
        st=max(1,int(abs(y)/(10.5 if L>60 else 8))); L=L-st if y>0 else L+st
        if L<n: return float(n)
        if L in seen: L=(L+1) if seen[L]<=0 else L-1
    s=sorted(seen.items(),key=lambda z:abs(z[1])); return s[0][0]-s[0][1]/10.3 if s else float('nan')
if __name__=='__main__':
    P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv'); mode=sys.argv[1];N=int(sys.argv[2])
    fam={k:classify(p.starts,p.targets)[0] for k,p in P.items()}
    ks=[k for k in P if fam[k]=='independent' and (len(P[k].targets)<26)==(mode=='small')]
    if mode=='big':
        c={}
        for k in ks: c.setdefault((len(P[k].targets),len(str(P[k].targets[0]))),[]).append(k)
        ks=[k for (n,d),v in c.items() if n in (28,30,32) for k in v[:int(sys.argv[3])]]
    ex=X(4); t0=time.time(); f=open(f'runs/thresholds_{mode}.csv','w'); print('id,n,s,digits,best,proven,threshold',file=f)
    def go(k):
        p=P[k];n=len(set(p.targets)-set(p.starts));lo,hi=decade(p);b=n*math.log2(9*lo)
        lb=lower_bound(n,b,len(set(p.starts)),20); return k,n,len(p.starts),len(str(p.targets[0])),len(B[k]),lb,thr(p,len(B[k])*(.86 if mode=='big' else .9),N)
    for r in ex.map(go,ks): print(','.join(map(str,r)),file=f,flush=True)
    print('%.0fs'%(time.time()-t0))
