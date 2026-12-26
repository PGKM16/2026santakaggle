"""Exact smallest derivable subset of the union of several solutions (CP-SAT, order variables, registers ignored)."""
import json,sys,itertools,time
sys.path.insert(0,'.')
from santa.core import *
from ortools.sat.python import cp_model
def values(p,g):
    reg=dict(enumerate(p.starts));s=[]
    for o,a,b,d in g:
        x,y=reg[a],reg[b];reg[d]=x+y if o=='+' else x-y if o=='-' else x*y if o=='*' else x//y
        if reg[d] not in s and reg[d] not in p.starts:s.append(reg[d])
    return s
def recipes(U,starts,lim):
    R={v:set() for v in U};L=sorted(set(U)|set(starts));A=set(L)
    for i,a in enumerate(L):
        for b in L[:i+1]:
            s=a+b
            if s<=lim and s in R:R[s].add((b,a,'+'))
            d=a-b
            if d>0 and d in R:R[d].add((b,a,'-'))
            m=a*b
            if m<=lim and m in R:R[m].add((b,a,'*'))
            if b>1 and a%b==0 and a//b in R:R[a//b].add((b,a,'/'))
    for v in R:R[v]={(a,b) for a,b,_ in R[v] if a!=v and b!=v}
    return R
def solve(p,U,hint=None,secs=300,ub=None,log=False,workers=4,cost=None):
    T=set(p.targets);S=set(p.starts);U=[v for v in U if v not in S];R=recipes(U,p.starts,p.limit)
    m=cp_model.CpModel();n=len(U);x={v:m.NewBoolVar('') for v in U};H=(ub or 120)+1;t={v:m.NewIntVar(1,H,'') for v in U}
    for v in U:
        if v in T:m.Add(x[v]==1)
        rs=[]
        for a,b in R[v]:
            r=m.NewBoolVar('');rs.append(r)
            for w in {a,b}-S:m.AddImplication(r,x[w]);m.Add(t[v]>=t[w]+1).OnlyEnforceIf(r)
        if rs:m.Add(sum(rs)==1).OnlyEnforceIf(x[v]);[m.AddImplication(r,x[v]) for r in rs]
        else:m.Add(x[v]==0)
    tot=sum(x.values());m.Minimize(tot if cost is None else sum(x[v] for v in U if v in cost))
    if ub:m.Add(tot<=ub)
    if hint:
        for i,v in enumerate(U):m.AddHint(x[v],v in hint)
    s=cp_model.CpSolver();s.parameters.max_time_in_seconds=secs;s.parameters.num_workers=workers;s.parameters.log_search_progress=log
    t0=time.time();st=s.Solve(m);ok=st in(cp_model.OPTIMAL,cp_model.FEASIBLE)
    return s.StatusName(st),(int(s.ObjectiveValue()) if ok else None),s.BestObjectiveBound(),[v for v in U if ok and s.Value(x[v])],sum(map(len,R.values())),time.time()-t0
if __name__=='__main__':
    P=load_puzzles('data/puzzles.csv')
    for k in sys.argv[2:]:
        k='scored_'+k;p=P[k];V=[values(p,r['prog']) for f in('baseline','2000s','fr1') for r in map(json.loads,open(f'data/roomfull_{f}.jsonl')) if r['k']==k and r['prog']]
        V.sort(key=len);U=list(dict.fromkeys(v for s in V for v in s));z=solve(p,U,set(V[0]),float(sys.argv[1]))
        print(k,'inputs',len(V),'best input',len(V[0]),'pool',len(U),'recipes',z[4],z[0],'min',z[1],'bound',z[2],f'{z[5]:.0f}s',flush=True)
