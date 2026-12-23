"""Realistic test puzzles: can the engine find hidden shared structure that we know exists?
For a real independent puzzle (n targets, bank program of length L) three variants, same rough-start + engine pipeline:
  R: the real puzzle.
  P: real targets + M helpers of the bank program promoted to targets (in the target range, not within D/n^2 of any
     target or of each other). The bank program solves P at length L: the M extra targets are free.
  C: real targets + M uniform random extra targets (same spacing filter): they cost the full price.
share = (P - R) / (C - R): 0 = the engine exploits the hidden sharing fully, 1 = it is blind to it.
usage: python3 -m bounds.hidden_share SECS NPUZ M [seed]   -> runs/hidden_share.jsonl"""
import sys,json,csv,random,dataclasses
from concurrent.futures import ThreadPoolExecutor as X
from santa.core import *
def tail(p,prog,T):
    """Base-16 chains for targets T appended after prog: nothing has to stay live at the end, so registers 0..16 are free."""
    regs=list(p.starts)+[None]*(48-len(p.starts))
    for op,i,j,d in prog: regs[d]=apply_op(op,regs[i],regs[j])
    r=next(i for i,v in enumerate(regs) if v);out=[['/',r,r,0]]+[['+',k-2,0,k-1] for k in range(2,17)]
    for t in T:
        h=[int(c,16) for c in '%x'%t];cur=h[0]-1
        for x in h[1:]:
            out.append(['*',cur,15,16]);cur=16
            if x: out.append(['+',16,x-1,16])
    return prog+out
def rough(p,secs=8,chunk=4):
    """Rough start as in bounds.planted.rough, but each chunk of targets is appended after the program (bounds.planted's version overflows 48 registers at 38 targets)."""
    prog=[];T=sorted(p.targets)
    for i in range(0,len(T),chunk):
        q=dataclasses.replace(p,targets=tuple(T[:i+chunk]));prog=tail(q,prog,[t for t in T[i:i+chunk] if t not in q.starts])
        assert is_valid(q,prog)
        o=run([q],secs,(1,),shi=12,jobs=1,starts={q.id:prog})[0]
        if o['len'] and o['len']<=len(prog): prog=o['prog']
    return prog
from bounds.engine import run,naive
P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv')
R={r['id']:r for r in csv.DictReader(open('data/bounds.csv'))}
def variants(k,M,seed):
    p=P[k];rec=needed_recipes(p,recipes_of(p,B[k]));T=sorted(p.targets);lo,hi=T[0],T[-1];n=len(T);gap=(hi-lo)/n**2;rnd=random.Random(seed)
    def pick(pool):
        S=list(T);out=[]
        for v in pool:
            if all(abs(v-t)>gap for t in S): S.append(v);out.append(v)
            if len(out)==M: return out
    H=[v for v in rec if lo<=v<=hi and v not in p.targets and v not in p.starts];rnd.shuffle(H);h=pick(H)
    if not h: return None
    c=pick(rnd.randint(lo,hi) for _ in range(10**5))
    q=lambda name,ex:dataclasses.replace(p,id=f'{k}_{name}',targets=tuple(T+ex))
    v=dict(R=p,P=q('P',h),C=q('C',c));assert is_valid(v['P'],B[k]);return v
def go(a):
    k,name,p,secs,seed=a;st=rough(p)
    if st is None: return dict(k=k,arm=name,fail='rough')
    o=run([p],secs,(seed,),shi=12,jobs=1,starts={p.id:st})[0]
    return dict(k=k,arm=name,n=len(p.targets),bank=len(B[k]),rough=len(st),len=o['len'],set=o['set'],secs=secs,seed=seed)
if __name__=='__main__':
    secs,npuz,M=map(int,sys.argv[1:4]);seed=int(sys.argv[4]) if len(sys.argv)>4 else 1
    ks=sorted(k for k in P if R[k]['family']=='independent' and len(P[k].targets)>=28);random.Random(seed).shuffle(ks)
    J=[]
    for k in ks:
        v=variants(k,M,seed)
        if v: J+=[(k,a,v[a],secs,seed) for a in 'RPC']
        if len(J)>=3*npuz: break
    with X(4) as ex, open('runs/hidden_share.jsonl','a') as f:
        for r in ex.map(go,J): f.write(json.dumps(r)+'\n');f.flush();print(r,flush=True)
