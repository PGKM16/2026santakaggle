# log of the rebuild kinds per temperature step (bin/gcstat): run | show
import sys,re,json;sys.path.insert(0,'moves')
import bench as B
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
J=[('stat','0281',''),('stat','0318',''),('stat','0765',''),('statt3','0281','t3=2')]
if sys.argv[1]=='run':
    P=B.load_puzzles('runs/moves/cuts.csv')
    with ThreadPoolExecutor(4) as e: print([(j,r['set']) for j,r in zip(J,e.map(lambda j:B.one(P[f'scored_{j[1]}_10'],100,150,'bin/gcstat',j[2],j[0]),J))])
for arm in ('stat','statt3'):
    fs=[f'runs/moves/{a}_scored_{k}_10_150_100.log' for a,k,_ in J if a==arm]; A=defaultdict(lambda:[0]*5);RK=defaultdict(lambda:[0]*3);CUT=defaultdict(lambda:[0]*3)
    bands=[(5,99,'20-5'),(1.0,5,'5-1'),(0,1.0,'1-0.08')]
    for f in fs:
        for l in open(f):
            x=l.split()
            if l.startswith('KIND'):
                s=float(x[2]);b=next(n for lo,hi,n in bands if lo*0.999<=s<hi)
                for i in range(5):A[b,int(x[3])][i]+=float(x[4+i])
            if l.startswith('RANK'):
                for i in range(3):RK[int(x[1]),int(x[2])][i]+=int(x[3+i])
            if l.startswith('CUT'):
                for i in range(3):CUT[int(x[1])][i]+=int(x[2+i])
    print(arm,len(fs),'runs; per run: calls(k) best(k) accepted(k) gain  Gcycles  share of band time | accepted per Gcycle')
    for _,_,b in bands:
        T=sum(v[4] for (q,_),v in A.items() if q==b)
        for k in (1,3,4,5,7,6,0):
            v=A.get((b,k))
            if v: n=len(fs);print(f'  s {b:7} kind {k}: {v[0]/n/1e3:8.1f} {v[1]/n/1e3:7.2f} {v[2]/n/1e3:7.2f} {v[3]/n:8.0f} {v[4]/n/1e3:7.1f} {100*v[4]/T:5.1f}% | {v[2]/max(1e-9,v[4]/1e3):7.0f}')
    for k in (3,4,5): print('  kind',k,'lists cut to M: %.0f%%, mean found %.0f'%(100*CUT[k][1]/max(1,CUT[k][0]),CUT[k][2]/max(1,CUT[k][0])),'| became best plan, by tenth (nearest first), share %:',[round(100*RK[k,d][2]/max(1,sum(RK[k,e][2] for e in range(10)))) for d in range(10)],'completed %:',[round(100*RK[k,d][1]/max(1,sum(RK[k,e][1] for e in range(10)))) for d in range(10)])
