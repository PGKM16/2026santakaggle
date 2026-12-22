"""Python driver for bin/firstmoment: log2 expected number of programs, and the length where it crosses a level."""
import subprocess
def log2E(L,n,starts,limit,lo,hi,R=48,real=1,assoc=1,N=20000,seed=1):
    r=subprocess.run(['bin/firstmoment',str(L),str(n),str(len(starts)),str(R),str(real),str(assoc),str(N),str(seed),str(limit),str(lo),str(hi)]+[str(x) for x in starts],capture_output=True,text=True)
    t=r.stdout.split(); return (float(t[0]) if t and t[0]!='-inf' else float('-inf')), r.stdout.strip()
def threshold(n,starts,limit,lo,hi,L0,level=0.0,**k):
    """Interpolated L with log2 E = level (secant search)."""
    pts={}
    def f(L):
        if L not in pts: pts[L]=log2E(L,n,starts,limit,lo,hi,**k)[0]
        return pts[L]
    L=int(L0)
    for _ in range(8):
        y=f(L)-level
        if y==float('-inf'): L+=10; continue
        step=max(1,int(abs(y)/11)) if abs(y)>11 else 1
        L2=L-step if y>0 else L+step
        if L2 in pts and (pts[L2]-level)*y<=0:
            a,b=min(L,L2),max(L,L2)
            if pts[b]>pts[a]: return a+(level-pts[a])*(b-a)/(pts[b]-pts[a]),pts
        L=L2
    ks=sorted(pts,key=lambda z:abs(pts[z]-level)); a=ks[0]; return a-(pts[a]-level)/10.0,pts
