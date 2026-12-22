"""Certified (assumption-free) lower bounds by exhaustive search: python3 -m bounds.certify SECS [all]  -> runs/certified.csv
Unlimited registers, so valid for 48 as well. status: exact = optimum found, else every program of length < bound is refuted."""
import sys,subprocess,os,csv; from concurrent.futures import ThreadPoolExecutor as X
from santa.core import *; from bounds.families import classify
def one(p,secs,Lmax=400):
    n=len(set(p.targets)-set(p.starts)); a=['timeout','-s','KILL',str(secs),'bin/exactmin',str(Lmax),str(p.limit),str(len(p.starts)),*map(str,p.starts),str(len(p.targets)),*map(str,p.targets)]
    o=subprocess.run(a,capture_output=True,text=True,env={**os.environ,'PROG':'1'}).stdout.split('\n'); lb=n;ex=0
    for l in o:
        if l.startswith('refuted'): lb=int(l.split()[1])+1
        elif l.strip().isdigit(): lb=int(l);ex=1
    return lb,ex
if __name__=='__main__':
    P=load_puzzles('data/puzzles.csv');B=read_submission('data/best.csv');secs=sys.argv[1]
    ks=[k for k,p in P.items() if len(sys.argv)>2 or classify(p.starts,p.targets)[0] in('tiny','structured') or len(p.targets)<26]
    ks.sort(key=lambda k:len(P[k].targets))
    with X(int(os.environ.get('J','4'))) as ex, open('runs/certified.csv','w') as f:
        print('id,certified,exact,best',file=f)
        for k,(lb,e) in zip(ks,ex.map(lambda k:one(P[k],secs),ks)): print(k,lb,e,len(B[k]),sep=',',file=f,flush=True)
