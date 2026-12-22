"""Parallel tempering vs other settings on the E16 test bed: start from the OLD bank program of a puzzle where a shorter public
program is known (runs/tb/new_bank.csv), same seconds per arm, 1 thread. Never writes data/best.csv; finds go to runs/tb/found.jsonl.
usage: python3 -m bounds.pt_testbed SECS NPUZ "arm=bin:cfg;..."   e.g. "cold=gcg:shi=1;pt=gcg:plan=3 n=8 shi=4;drift=gcd:plan=5" """
import sys,json,re,subprocess,os,statistics as st
from concurrent.futures import ThreadPoolExecutor as X
from santa.core import *
P=load_puzzles('data/puzzles.csv');OLD=read_submission('runs/tb/old_bank.csv');NEW=read_submission('runs/tb/new_bank.csv')
secs=int(sys.argv[1]);ids=json.load(open('runs/tb/ids.json'))[:int(sys.argv[2])]
ARM={a.split('=',1)[0]:a.split('=',1)[1].split(':',1) for a in sys.argv[3].split(';')}
BASE='deep=1 h=1 M=200 shi=1 slo=0.01 shr=0.03'
def job(j):
    k,arm=j;b,cfg=ARM[arm];t=f'runs/tb/{k}_{arm}';g=OLD[k]
    open(t+'.cfg','w').write(f'{arm} {BASE} {cfg}\n')
    open(t+'.jobs','w').write(f'J {k} {secs} 7 {len(g)}\n'+''.join('%s %d %d %d\n'%tuple(x) for x in g))
    if os.path.exists(t+'.out'): os.remove(t+'.out')
    o=subprocess.run([f'bin/{b}','--puzzles','data/puzzles.csv','--best','data/best.csv','--jobs',t+'.jobs','--threads','1','--secs',str(secs),'--cyc',str(secs),'--repair',str(max(3,secs//20)),'--rb','0.5','--cfg',t+'.cfg','--out',t+'.out'],capture_output=True,text=True).stdout
    L=open(t+'.out').read().split('\n') if os.path.exists(t+'.out') else [];prog=None
    if L and L[0].startswith('R '): prog=[[x[0],*map(int,x[1:])] for x in map(str.split,L[1:1+int(L[0].split()[3])])]
    n=len(prog) if prog and is_valid(P[k],prog) else len(g)
    m=re.search(r'ends (\d+)',o); r=dict(k=k,arm=arm,secs=secs,old=len(g),new=len(NEW[k]),len=n,set=int(m[1]) if m else None)
    if n<len(g): open('runs/tb/found.jsonl','a').write(json.dumps({**r,'prog':prog})+'\n')
    return r
J=[(k,a) for k in ids for a in ARM]
with X(4) as ex: R=list(ex.map(job,J))
with open('runs/tb/results.jsonl','a') as f:
    for r in R: f.write(json.dumps(r)+'\n')
for a in ARM:
    z=[r for r in R if r['arm']==a]
    print(f"{a:8s} improved {sum(r['len']<r['old'] for r in z)}/{len(z)}  reached known {sum(r['len']<=r['new'] for r in z)}  saved {sum(r['old']-r['len'] for r in z)} (known {sum(r['old']-r['new'] for r in z)})  worse-than-start {sum(r['len']>r['old'] for r in z)}  mean set-old {st.mean((r['set'] or r['old'])-r['old'] for r in z):+.2f}")
