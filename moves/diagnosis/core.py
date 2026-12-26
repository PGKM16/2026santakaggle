# does the shared core of a program fix the length that can be reached? freeze values needed by >= m targets, melt the rest from shi=20
import sys,json,subprocess,os;sys.path.insert(0,'moves')
import bench as B
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
P=B.load_puzzles('runs/moves/cuts.csv');J=[]
prog={}
for f in ('old','room'):
    for l in open(f'runs/moves/{f}.jsonl'):
        r=json.loads(l);k=r['k']+('' if r['k'].endswith('_10') else '_10');prog.setdefault(k,[]).append(r)
SECS=60
for k,idx in (('scored_0281_10',(0,8,11)),('scored_0318_10',(0,9,13))):
    prog[k].sort(key=lambda r:len(set(B.values_of(P[k],r['prog']))-set(P[k].starts)) if hasattr(B,'values_of') else r['len'])
    o=subprocess.run(['bin/diag','runs/moves/cuts.csv',k,f'runs/moves/{k}.sets','anat','v'],capture_output=True,text=True).stdout
    V={}
    for l in o.splitlines():
        if l.startswith('VAL'): _,q,n,v=l.split();V.setdefault(int(q),[]).append((int(n),int(v)))
    S=[list(map(int,l.split())) for l in open(f'runs/moves/{k}.sets')]
    for q in idx:
        for m in (9,5,2):
            core={v for n,v in V[q] if n>=m}; g=next(r['prog'] for r in prog[k] if set(B.values_of(P[k],r['prog']))-set(P[k].starts)==set(S[q]))
            d=Path(f'runs/moves/hot_{k}_{q}_{m}');d.mkdir(exist_ok=True);(d/f'{k}.txt').write_text('\n'.join(str(v) for v in S[q] if v not in core))
            for s in (100,101): J.append((k,q,m,len(core),len(S[q]),g,str(B.R/d),s))
def f(j):
    k,q,m,c,n,g,d,s=j;r=B.one(P[k],s,SECS,'bin/gcrelay','',f'core{q}_{m}',prog=g,env={'GCR_HOT':d});print(k,'from',n,'(set',q,') needed by >=',m,'frozen',c,'seed',s,'ends',sorted(r['ends']),flush=True)
print(len(J))
with ThreadPoolExecutor(4) as e:list(e.map(f,J))
