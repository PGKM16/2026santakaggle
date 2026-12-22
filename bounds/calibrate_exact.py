"""Tiny random instances solved exactly (bin/exactmin) vs the first-moment threshold (closed form c=4 bound and Monte Carlo)."""
import os,sys,random,subprocess,math,collections
from concurrent.futures import ThreadPoolExecutor as X
os.environ['OMP_NUM_THREADS']='1'
from bounds.fm import log2E
from bounds.counting import lower_bound,Counter
def inst(rng,n,D0,s,lo,hi):
    st=rng.sample(range(lo,hi),s); return st,rng.sample(range(D0,10*D0),n)
def solve(st,T,lim,Lmax,to):
    try: return int(subprocess.run(['bin/exactmin',str(Lmax),str(lim),str(len(st))]+list(map(str,st))+[str(len(T))]+list(map(str,T)),capture_output=True,text=True,timeout=to).stdout)
    except subprocess.TimeoutExpired: return None
if __name__=='__main__':
    reps=int(sys.argv[1]) if len(sys.argv)>1 else 8
    with X(4) as ex:
        CFG=((1,10**3,2,8),(1,10**5,3,8),(2,10**2,3,8),(2,10**3,3,8),(3,10**2,3,9),(3,10**3,3,9),(4,10**2,3,9),(5,10**2,3,10),(6,10**2,3,10),(8,10,3,11),(12,10,3,15))
        for n,D0,s,Lmax in [CFG[int(i)] for i in sys.argv[2].split(',')]:
            rng=random.Random(n*D0+s); I=[inst(rng,n,D0,s,5,60) for _ in range(reps)]; lim=20*D0
            opt=list(ex.map(lambda z:solve(*z,lim,Lmax,30),I))
            # average (over starts) first moment
            def thr(z):
                pr=None
                for L in range(n,Lmax+4):
                    e=log2E(L,n,z[0],lim,D0,10*D0,R=999,N=20000)[0]
                    if e>0: return L-1+(0-pr)/(e-pr) if pr is not None and pr>-1e9 else L
                    pr=e
            th=[x for x in ex.map(thr,I[:6]) if x]
            b=n*math.log2(9*D0); ok=[o for o in opt if o and o>0]
            print(f'n={n} D=9e{int(math.log10(D0))} s={s} proven LB(1%) {lower_bound(n,b,s,6.6)}  MC threshold {sum(th)/len(th):.2f}  exact optima {sorted(ok)} mean {sum(ok)/max(1,len(ok)):.2f} unsolved {len(opt)-len(ok)}',flush=True)
