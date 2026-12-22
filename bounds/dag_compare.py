"""Registers and structure: near-uniform random DAGs of threshold length (no register limit) vs our best programs.
usage: python3 -m bounds.dag_compare 11|14|17   (exponent of the target decade)"""
import sys,subprocess,csv,statistics as st,os
from concurrent.futures import ProcessPoolExecutor as X
from bounds.dag_registers import minpeak,stats
from santa.core import *
os.environ['OMP_NUM_THREADS']='1'
P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv')
def real(k):
    p=P[k];rec=recipes_of(p,B[k]);ids={v:-i-1 for i,v in enumerate(p.starts)};par={};tg={}
    for t,(v,(o,a,b)) in enumerate(rec.items(),1): ids[v]=t;par[t]=(ids[a],ids[b]);tg[t]=int(v in p.targets)
    return par,len(p.starts),tg
def sample(a):
    k,L,s=a;p=P[k];d=10**(len(str(p.targets[0]))-1)
    out=subprocess.run(['bin/firstmoment_dump',str(L),str(len(p.targets)),str(len(p.starts)),'999','1','1','12000',str(s),str(p.limit),str(d),str(min(10*d,p.limit+1))]+list(map(str,p.starts)),capture_output=True,text=True).stdout.splitlines()
    D=[]
    for l in out[1:]:
        par={};tg={}
        for t,z in enumerate(l.split()[1:],1): x,y,c=map(int,z.split(',')[:3]);par[t]=(x,y);tg[t]=c
        D.append((par,len(p.starts),tg))
    return out[0] if out else 'fail',D[::14]
def mp(z): return minpeak(z[0],z[1],10,12000,0,sorted(z[0]))
if __name__=='__main__':
    dg=int(sys.argv[1])
    ks=[k for k,p in P.items() if len(p.targets)==30 and len(set(len(str(t)) for t in p.targets))==1 and len(str(p.targets[0]))==dg+1][:4]
    best=st.mean(len(B[k]) for k in ks)
    with X(4) as ex:
        for f in (0.86,1.0):
            r=list(ex.map(sample,[(k,round(len(B[k])*f),1) for k in ks])); Z=[z for _,D in r for z in D]
            if not Z: print(dg,f,'no sample');continue
            S=[stats(z[0],z[2]) for z in Z]
            print(f'10^{dg} random DAGs, L={f:.2f}*best(~{best:.0f}):',[x[0].split()[0] for x in r],'registers',sorted(ex.map(mp,Z)),{q:round(st.mean(s[q] for s in S),2) for q in S[0]},flush=True)
        Z=[real(k) for k in ks]; S=[stats(z[0],z[2]) for z in Z]
        print(f'10^{dg} best real programs: registers',sorted(ex.map(mp,Z)),{q:round(st.mean(s[q] for s in S),2) for q in S[0]},flush=True)
