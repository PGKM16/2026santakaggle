"""Per-puzzle bound table -> data/bounds.csv
proven    : lower bound. independent/mixed: counting theorem, holds with prob >= 1-2^-20 per puzzle over the (verified) uniform target law;
            structured/tiny/small: max with the assumption-free exhaustive bound (runs/certified.csv).
random_thr: first-moment threshold for RANDOM targets of the same sizes (surrogate of the Monte Carlo)."""
import csv,math,collections,os
from santa.core import *
from bounds.families import classify
from bounds.counting import lower_bound,Counter
from bounds.surrogate import thr
from functools import lru_cache
@lru_cache(None)
def cnt(s): return Counter(s)
def rows():
    P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv')
    cert={r['id']:(int(r['certified']),int(r['exact'])) for r in csv.DictReader(open('runs/certified.csv'))} if os.path.exists('runs/certified.csv') else {}
    for k,p in P.items():
        T=sorted(set(p.targets)-set(p.starts));n=len(T);s=len(set(p.starts));fam,d,m=classify(p.starts,p.targets)
        lb=n
        if fam=='independent': lb=max(lb,lower_bound(n,n*math.log2(min(10*10**d,p.limit+1)-10**d),s,20,cnt(s)))
        if fam=='mixed' and len(T)>=26:
            ni=n//2; lb=max(lb,n-ni+lower_bound(ni,ni*math.log2(min(10*10**d,p.limit+1)-10**d),s+n-ni,20,cnt(s+n-ni)))
        c,e=cert.get(k,(n,0)); lb=max(lb,c)
        # density of a random target of this size: uniform over its decade
        bits=sum(math.log2(9*10**(len(str(t))-1)) for t in T)
        yield dict(id=k,family=fam,n=n,starts=s,bits_per_target=round(bits/n,1) if n else 0,best=len(B[k]),proven=lb,exact=e,random_thr=round(max(thr(n,bits,s),n),1) if fam!='tiny' else len(B[k]))
if __name__=='__main__':
    R=list(rows())
    for r in R: r['ratio']=round(r['best']/r['random_thr'],3)
    with open('data/bounds.csv','w',newline='') as f: w=csv.DictWriter(f,R[0].keys());w.writeheader();w.writerows(R)
    a=collections.OrderedDict()
    for r in R:
        x=a.setdefault((r['family'],r['n']>=26),collections.Counter());x['N']+=1
        for q in ('best','proven','random_thr','n'): x[q]+=r[q]
    for k,x in sorted(a.items()): print(k,dict((q,round(v)) for q,v in x.items()),'proven/best %.2f best/thr %.3f'%(x['proven']/x['best'],x['best']/x['random_thr']))
    print('TOTAL',{q:round(sum(x[q] for x in a.values())) for q in ('best','proven','random_thr','n')})
