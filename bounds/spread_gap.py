"""How much does the clustering of sampled programs' targets inflate the threshold? log2 E plain vs spread (STRAT=2),
log-mean over seeds, N particles; threshold = interpolated crossing of 0. -> runs/spread_gap.txt"""
import math,sys
from concurrent.futures import ThreadPoolExecutor as X
from bounds.strat import e,P
def lme(v):
    v=[x for x in v if x>-1e9]; m=max(v) if v else -1e18; return m+math.log2(sum(2**(x-m) for x in v)/len(v)) if v else float('-inf')
if __name__=='__main__':
    N=int(sys.argv[1]); cases=[('scored_0096',(135,145,155,165)),('scored_0013',(130,140,150,160)),('scored_0015',(165,175,185,195)),('scored_0067',(195,205,215,225))]
    J=[(k,L,st,N,s) for k,Ls in cases for L in Ls for st in (0,2) for s in (1,2,3)]
    with X(4) as ex: r=dict(zip(J,ex.map(lambda j:e(*j),J)))
    for k,Ls in cases:
        row={st:[lme([r[k,L,st,N,s] for s in (1,2,3)]) for L in Ls] for st in (0,2)}
        def cross(y):
            for i in range(len(Ls)-1):
                if y[i]<=0<y[i+1] and y[i]>-1e9: return Ls[i]+(0-y[i])*(Ls[i+1]-Ls[i])/(y[i+1]-y[i])
            return float('nan')
        print(k,'L',Ls,'plain',[round(x) for x in row[0]],'spread',[round(x) if x>-1e9 else None for x in row[2]],'threshold plain %.1f spread %.1f'%(cross(row[0]),cross(row[2])),flush=True)
