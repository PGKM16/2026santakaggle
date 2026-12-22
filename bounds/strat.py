"""First moment for SPREAD-OUT targets: STRAT=1 requires one target per bin (decade split into n equal bins), so programs whose
targets cluster do not count (STRAT=2: no two targets closer than D/n^2, which holds for 37 % of uniform tuples). Compare with the plain first moment at the same length.
usage: python3 -m bounds.strat ID:L[,L..] ...   prints log2 E (plain, spread) per length"""
import sys,os,subprocess
from concurrent.futures import ThreadPoolExecutor as X
from santa.core import load_puzzles
P=load_puzzles('data/puzzles.csv')
def e(k,L,st,N=12000,seed=1):
    p=P[k];d=10**(len(str(p.targets[0]))-1)
    o=subprocess.run(['bin/firstmoment48',str(L),str(len(p.targets)),str(len(p.starts)),'48','1','1',str(N),str(seed),str(p.limit),str(d),str(min(10*d,p.limit+1)),*map(str,p.starts)],
                     capture_output=True,text=True,env={**os.environ,'OMP_NUM_THREADS':'1','STRAT':str(st)}).stdout.split()
    return float(o[0]) if o and o[0]!='-inf' else float('-inf')
if __name__=='__main__':
    J=[(a.split(':')[0],int(L),st) for a in sys.argv[1:] for L in a.split(':')[1].split(',') for st in (0,2)]
    with X(4) as ex: r=dict(zip(J,ex.map(lambda j:e(*j),J)))
    for k,L,st in J:
        if st==0: print(k,L,'plain %.1f spread %.1f'%(r[k,L,0],r[k,L,2]),flush=True)
