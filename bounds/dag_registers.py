"""Register need and structure of a value DAG (helpers for bounds/dag_compare.py).
Peak = max over steps of live values (incl. the slot being written). Local search over orders (reinsertion moves) on the peak."""
import random
def peak(order,par,ns,kids_n):
    rem=dict(kids_n); live=sum(1 for i in range(1,ns+1) if rem.get(-i,0)>0); mx=max(ns,live); tot=0
    for v in order:
        for x in set(par[v]):
            if x==0: continue
            rem[x]-=1
            if rem[x]==0: live-=1
        occ=live+1; mx=max(mx,occ); tot+=max(0,occ-20)**2
        if rem.get(v,0)>0: live+=1
    return mx,tot
def greedy(par,ns,kids,rng,noise):
    rem={x:len(k) for x,k in kids.items()}; done=set(-i for i in range(1,ns+1))|{0}; todo=set(par); order=[]
    while todo:
        best=None
        for v in todo:
            p=set(par[v])-{0}
            if all(x in done for x in p):
                d=(1 if rem.get(v,0)>0 else 0)-sum(rem[x]==1 for x in p)
                k=(d+noise*rng.random()*2, -sum(1/rem[x] for x in p),rng.random())
                if best is None or k<best[0]: best=(k,v)
        v=best[1]; todo.discard(v); done.add(v); order.append(v)
        for x in set(par[v])-{0}: rem[x]-=1
    return order
def minpeak(par,ns,tries=12,moves=1500,seed=0,base=None):
    rng=random.Random(seed); kids={}
    for v,p in par.items():
        for x in set(p)-{0}: kids.setdefault(x,set()).add(v)
    kn={x:len(k) for x,k in kids.items()}
    c=[greedy(par,ns,kids,rng,0 if t==0 else .3) for t in range(tries)]+([base] if base else [])
    o=min(c,key=lambda o:peak(o,par,ns,kn)); cur=peak(o,par,ns,kn)
    for _ in range(moves):
        i=rng.randrange(len(o)); v=o[i]; q=o[:i]+o[i+1:]; pos={x:j for j,x in enumerate(q)}
        lo=max([pos[x] for x in par[v] if x>0],default=-1)+1; hi=min([pos[x] for x in kids.get(v,())],default=len(q))
        j=rng.randint(lo,hi); q.insert(j,v); z=peak(q,par,ns,kn)
        if z<=cur: o,cur=q,z
    return cur[0]
def stats(par,tg):
    use={}
    for v,p in par.items():
        for x in set(p)-{0}: use[x]=use.get(x,0)+1
    aux=[v for v in par if not tg[v]]
    return dict(aux1=sum(use.get(v,0)==1 for v in aux)/len(aux),mean_use=sum(use.get(v,0) for v in aux)/len(aux),max_use=max(use.values()),tgt_reused=sum(use.get(v,0)>0 for v in par if tg[v])/sum(tg.values()),first_tgt=min(v for v in par if tg[v])/len(par))
