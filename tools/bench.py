"""bench.py IN SECS SEEDS cfg1 cfg2 ... : paired comparison of engine configs (common puzzles only), 4 processes"""
import sys,subprocess,re,statistics as st,os
from concurrent.futures import ThreadPoolExecutor
inp,secs,seeds=sys.argv[1],sys.argv[2],int(sys.argv[3]); cfg=sys.argv[4:]
txt=open(inp).read(); P=['P '+b for b in ('\n'+txt).split('\nP ')[1:]]; exe=os.environ.get('EXE','bin/tri')
def run(j):
    c,i,s=j; r=subprocess.run(['bash','-c','ulimit -v 1500000; exec '+exe+f' --time {secs} --seed {s} '+cfg[c]],input=P[i]+'\n',capture_output=True,text=True)
    m=re.search(r'^S (\S+) ref (\d+).* best (\d+) sched (-?\d+)',r.stderr,re.M); return j,(int(m[2]),int(m[3]),int(m[4])) if m else None
J=[(c,i,s) for s in range(1,seeds+1) for i in range(len(P)) for c in range(len(cfg))]
with ThreadPoolExecutor(4) as ex: R=dict(ex.map(run,J))
ok=[i for i in range(len(P)) if all(R[(c,i,s)] for c in range(len(cfg)) for s in range(1,seeds+1))]
if len(ok)<len(P): print('dropped (some run failed):',[P[i].split()[1] for i in range(len(P)) if i not in ok])
ex=lambda c,i:st.mean(100*(R[(c,i,s)][1]/R[(c,i,s)][0]-1) for s in range(1,seeds+1))
base=[ex(0,i) for i in ok]
for c in range(len(cfg)):
    e=[ex(c,i) for i in ok]; d=[a-b for a,b in zip(e,base)]; se=st.stdev(d)/len(d)**.5 if len(d)>1 else 0
    un=sum(R[(c,i,s)][2]<0 for i in ok for s in range(1,seeds+1)); hit=sum(min(R[(c,i,s)][1] for s in range(1,seeds+1))<=R[(c,i,1)][0] for i in ok); beat=[(P[i].split()[1],R[(c,i,s)]) for i in ok for s in range(1,seeds+1) if 0<R[(c,i,s)][2]<R[(c,i,s)][0]]
    print(f'{st.mean(e):+6.1f}%  diff {st.mean(d):+5.1f} (se {se:.1f})  best-of-seeds<=ref {hit}/{len(ok)} unsched {un}  [{cfg[c]}]',beat)
