"""Realistic planted puzzles: rerun a real puzzle's bank program from new random starts.
The plant's targets are the values the program now produces at the instructions that made the original targets, so the
hidden solution has exactly the anatomy of our best programs. '-' with a non-positive result swaps its operands; a
non-exact division or a value outside [1, limit] rejects the draw.
make(k, seed, spread) -> Puzzle-like dict with starts, targets, limit, plant program, or None."""
import random,json,sys,csv,math
from santa.core import *
P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv')
def make(k,seed,spread=0.5,tries=2000):
    p=P[k];g=B[k];rnd=random.Random(seed)
    first={}                                     # target -> instruction index that first made it
    regs=list(p.starts)+[None]*(48-len(p.starts))
    for n,(op,i,j,d) in enumerate(g):
        v=apply_op(op,regs[i],regs[j]);regs[d]=v
        if v in p.targets and v not in first and v not in p.starts: first[v]=n
    idx=sorted(first.values())
    lo,hi=min(p.targets),max(p.targets)
    for _ in range(tries):
        st=[max(2,int(s*math.exp(rnd.uniform(-spread,spread)))) for s in p.starts]
        if len(set(st))<len(st): continue
        regs=st+[None]*(48-len(st));prog=[];ok=True;vals=[]
        for op,i,j,d in g:
            a,b=regs[i],regs[j]
            if op=='-' and a<=b: i,j,a,b=j,i,b,a
            v=apply_op(op,a,b)
            if v is None or not 1<=v<=p.limit: ok=False;break
            regs[d]=v;prog.append([op,i,j,d]);vals.append(v)
        if not ok: continue
        T=[vals[n] for n in idx]
        if len(set(T))<len(T) or any(t in st for t in T): continue
        if not lo/10<=min(T) or max(T)>p.limit: continue
        q=Puzzle(f'tp_{k[-4:]}_{seed}',tuple(st),tuple(T),p.limit,48)
        if is_valid(q,prog): return dict(id=q.id,src=k,starts=st,targets=T,limit=p.limit,plant=prog,Lp=len(prog))
    return None
def stats(T,lo=None,hi=None):
    T=sorted(T);n=len(T);lo=lo or min(T);hi=hi or max(T);D=hi-lo
    g=[b-a for a,b in zip(T,T[1:])]
    return dict(close=sum(x<D/n**2 for x in g),within_D100=sum(1 for i in range(n) for j in range(i+1,n) if T[j]-T[i]<D/100),
                exp_D100=round(n*(n-1)/2*(2/100),1),ks=round(max(abs((t-lo)/D-(i+.5)/n) for i,t in enumerate(T)),3))
if __name__=='__main__':
    for k in sys.argv[1].split(','):
        ok=0
        for s in range(int(sys.argv[2])):
            r=make(k,s)
            if r: ok+=1; print(k,s,'Lp',r['Lp'],stats(r['targets']),'| real',stats(P[k].targets))
        print(k,'made',ok)
