"""Estimated true optimum per puzzle (NOT a proof) -> data/bounds.csv gets columns opt_est, headroom.
  optimum of random targets = opt(thr) = A + (1+SLOPE)*thr, fitted by bounds/offset.py where optima are (nearly) verified.
  independent: opt(thr).  structured: engine converges there -> best * (1 - eps).
  mixed: opt(thr) with the structured half charged g(bits) effective bits, g fitted on the structured puzzles."""
import csv,math,sys,collections,numpy as np
from santa.core import *; from bounds.families import classify; from bounds.surrogate import thr
SLOPE=float(sys.argv[1]) if len(sys.argv)>1 else 0.107; A0=1.57+(0.107-SLOPE)*21   # keep the fit's centre of mass (thr ~ 21)
opt=lambda t: A0+(1+SLOPE)*t
EPS=float(sys.argv[2]) if len(sys.argv)>2 else 0.015
P=load_puzzles('data/puzzles.csv');R=list(csv.DictReader(open('data/bounds.csv')))
b1=lambda t: math.log2(9*10**(len(str(t))-1))
def split(p):
    fam,d,m=classify(p.starts,p.targets);T=sorted(set(p.targets)-set(p.starts));mm=(len(T)+1)//2;I=[];S=[]
    for t in T:
        if fam=='independent' or(fam=='mixed' and len(str(t))-1==d and len(I)<mm): I.append(t)
        else: S.append(t)
    return fam,I,S
def inv(n,s,L):
    lo,hi=5*n,70*n
    for _ in range(18):
        m=(lo+hi)/2
        if opt(thr(n,m,s))<L: lo=m
        else: hi=m
    return lo/n
fit=[]
for r in R:
    if r['family']=='structured' and int(r['n'])>=26: p=P[r['id']];n=int(r['n']);fit.append((float(r['bits_per_target']),inv(n,int(r['starts']),int(r['best'])*(1-EPS))))
x,y=np.array(fit).T; A=np.c_[np.ones(len(x)),x,x*x]; g=np.linalg.lstsq(A,y,rcond=None)[0]; print('effective bits of a structured target: g(b)=%.2f%+.3f b%+.4f b^2'%tuple(g),'resid sd %.2f'%(y-A@g).std(),{b:round(float(g@[1,b,b*b]),1) for b in (20,30,40,50)})
tot=collections.defaultdict(lambda:np.zeros(4)); chk=collections.defaultdict(list)
for r in R:
    p=P[r['id']];n=int(r['n']);best=int(r['best']);fam,I,S=split(p)
    if fam=='tiny': o=best
    elif fam=='structured': o=best*(1-EPS)
    else:
        bs=0
        if S: m=sum(map(b1,S))/len(S); bs=len(S)*min(m,float(g@[1,m,m*m]))
        o=opt(thr(n,sum(map(b1,I))+bs,int(r['starts'])))
        if n<26: chk[fam].append(best/o); o=min(o,best)      # small: search has converged, never estimate above a known program
    r['opt_est']=round(o,1);r['headroom']=round(best-o,1)
    tot[fam,n>=26]+=[1,best,o,best-o]
if len(sys.argv)<2:
  with open('data/bounds.csv','w',newline='') as f: w=csv.DictWriter(f,R[0].keys());w.writeheader();w.writerows(R)
for k,v in sorted(tot.items()): print(k,np.round(v),'%.1f%%'%(100*v[3]/v[1]))
print('model check on small puzzles, best / (uncapped) estimate:',{k:(round(np.mean(v),3),round(np.std(v),3)) for k,v in chk.items()})
print('TOTAL',np.round(sum(tot.values())))
