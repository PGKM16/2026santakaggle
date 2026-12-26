"""How the cuts of experiments/bench_room.py were made (once, from data/best.csv of 26 Dec 02:00 UTC, 123,489). Rewrites IDX in bench_room.py and data/room_bank_cuts.jsonl; with a newer bank the structured cuts would differ, so do not rerun.
usage: PYTHONPATH=. python3 experiments/room_cuts_make.py"""
import json,re
import csv,random,collections
from santa.core import *
P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv');F={r['id']:r['family'] for r in csv.DictReader(open('runs/bounds.csv'))}
def nodes(p,g):   # value -> operand values of the first making; order of targets
    R=list(p.starts)+[None]*(p.registers-len(p.starts)); D={}; O=[]
    for op,i,j,d in g:
        v=apply_op(op,R[i],R[j])
        if v not in D and v not in p.starts: D[v]=(op,R[i],R[j]); O.append(v)
        R[d]=v
    return D,O
def closure(D,T):
    S=set(); Q=[t for t in T if t in D]
    while Q:
        v=Q.pop()
        if v in S: continue
        S.add(v); Q+=[x for x in D[v][1:] if x in D]
    return S
dig=lambda k:len(str(max(P[k].targets)))
S=[k for k in sorted(P) if F[k]=='structured' and len(P[k].targets)>=24 and 11<=dig(k)<=13]
def main(k):
    c=collections.Counter(len(str(t)) for t in P[k].targets); return c.most_common(1)[0]
M=[k for k in sorted(P) if F[k]=='mixed' and len(P[k].targets)>=24 and main(k)[0]==12]
def dce(p,g):
    R=list(p.starts)+[None]*(48-len(p.starts)); last={}; w=[None]*48; src=[]; T=set(p.targets)-set(p.starts); need=[]; val=[]
    for n,(op,i,j,d) in enumerate(g):
        v=apply_op(op,R[i],R[j]); src.append((w[i],w[j])); R[d]=v; w[d]=n; val.append(v)
        if v in T: T.discard(v); need.append(n)
    K=set()
    while need:
        n=need.pop()
        if n is None or n in K: continue
        K.add(n); need+=src[n]
    return [list(g[n]) for n in sorted(K)]
IDX={};out=[]
for k in random.Random('room-structured').sample(S,4):
    D,O=nodes(P[k],B[k]); s=sorted(P[k].targets); best=None
    for a in s:
        t=[a]
        while len(t)<10: t.append(min((x for x in s if x not in t),key=lambda x:(len(closure(D,t+[x])),x)))
        c=(len(closure(D,t)),sorted(t)); best=min(best,c) if best else c
    IDX[k]=[s.index(x) for x in best[1]]
for k in random.Random('room-mixed').sample(M,4):
    s=sorted(P[k].targets); m=main(k)[0]; sp=[t for t in s if len(str(t))!=m]; un=[t for t in s if len(str(t))==m]; n=round(10*len(sp)/len(s)); r=random.Random('room'+k)
    IDX[k]=[s.index(x) for x in sorted(r.sample(sp,n)+r.sample(un,10-n))]; print(k,'special',n)
from dataclasses import replace
with open('data/room_bank_cuts.jsonl','w') as f:
    for k,I in IDX.items():
        s=sorted(P[k].targets); p=replace(P[k],targets=tuple(s[i] for i in I)); g=dce(p,B[k]); assert is_valid(p,g); print(k,I,'bank',len(B[k]),'cut',len(g)); f.write(json.dumps(dict(k=k,len=len(g),p=g),separators=(',',':'))+'\n')
f='experiments/bench_room.py'; t=open(f).read(); t=re.sub(r'IDX = .*?   # IDX','IDX = '+repr(IDX)+'   # IDX',t); open(f,'w').write(t)
