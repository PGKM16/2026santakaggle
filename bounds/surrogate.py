"""Closed-form surrogate of the Monte Carlo threshold: counting.Counter with an effective number of results per pair.
thr(n, bits, s): length where the expected number of programs reaches 1. C_EFF is fitted to runs/thresholds_*.csv."""
import csv,math
from functools import lru_cache
from bounds.counting import Counter
C_EFF=1.4
@lru_cache(None)
def _cnt(s,c100): return Counter(s,lambda k:c100*(k*(k-1)//2)+100*k,100)
def thr(n,bits,s,c=C_EFF):
    C=_cnt(s,round(100*c)); lo=n; prev=None
    a=0
    while True:
        y=C.log2_structures(n,a)-bits
        if y>0: return n+a if prev is None else n+a-1+(0-prev)/(y-prev)
        prev=y; a+=1
if __name__=='__main__':
    R=[r for m in ('small','big') for r in csv.DictReader(open(f'runs/thresholds_{m}.csv'))]
    for c in (.8,1.0,1.2,1.4,1.6,1.8):
        e=[(thr(int(r['n']),int(r['n'])*math.log2(9*10**(int(r['digits'])-1)),int(r['s']),c)-float(r['threshold']),int(r['digits']),int(r['n'])) for r in R]
        import statistics as st
        print(c,'mean err %.2f sd %.2f'%(st.mean(x[0] for x in e),st.pstdev(x[0] for x in e)),{(d,b):round(st.mean(x[0] for x in e if x[1]==d and (x[2]>20)==b),1) for d in (6,9,12,15,18) for b in (False,True) if any(x[1]==d and (x[2]>20)==b for x in e)})
