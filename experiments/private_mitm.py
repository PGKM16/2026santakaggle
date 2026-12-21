"""Exp 1 (21 Dec): can a target's private chain be rebuilt with <=2 new values from the rest of the program?
Result on 20 big puzzles / 309 chains: never -> frontier is locally optimal per target; gains need scaffold changes.
usage: python experiments/private_mitm.py N_PUZZLES"""
import sys, collections, time, random
from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from santa.core import *
P=load_puzzles('data/puzzles.csv'); B=read_submission('data/best.csv')
def pair_results(R, lim):
    D=set(); L=sorted(R)
    for i,a in enumerate(L):
        for b in L[i:]:
            for v in (a+b, b-a, a*b):
                if 1<=v<=lim: D.add(v)
            if b%a==0: D.add(b//a)
    return D
def inv(t,x):  # w such that t = x op w or t = w op x
    out=[t-x, x-t, t+x]
    if t%x==0: out.append(t//x)
    if x%t==0: out.append(x//t)
    out.append(t*x)
    return out
ids=[k for k in sorted(P) if len(P[k].targets)>=28]
random.Random(0).shuffle(ids)
tot_gain=0; cnt=collections.Counter(); t0=time.time()
for k in ids[:int(sys.argv[1])]:
    p=P[k]; rec=needed_recipes(p,recipes_of(p,B[k])); S=set(p.starts); T=set(p.targets)-S
    cones={}
    for t in T:
        st_=[t]; seen=set()
        while st_:
            v=st_.pop()
            if v in seen or v in S: continue
            seen.add(v); _,a,b=rec[v]; st_+=[a,b]
        cones[t]=seen
    serves=collections.Counter(v for c in cones.values() for v in c)
    for t in T:
        priv={v for v in cones[t] if serves[v]==1}
        c=len(priv)
        if c<=1: continue
        R=(S|set(rec))-priv
        D1=pair_results(R,p.limit)
        if t in D1: k_=1
        elif any(w in D1 for x in R for w in inv(t,x) if 1<=w<=p.limit): k_=2
        else: k_=99
        cnt[(c,min(k_,c))]+=1
        if k_<c: tot_gain+=c-k_
print("puzzles",int(sys.argv[1]),"time %.0fs"%(time.time()-t0))
print("(private cost, rebuild cost<=2 found) :", sorted(cnt.items()))
print("naive per-target gain (ignores registers / interactions):", tot_gain)
