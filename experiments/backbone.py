# fix helpers present in >= q of the best short ends as extra targets, then many short coolings
import sys,json,collections,subprocess,tempfile,os
sys.path[:0]=['.','experiments']
from exam import puzzle,parse
from santa.core import *
from concurrent.futures import ThreadPoolExecutor
k,q,secs,n,m,exe,shi=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]),sys.argv[6],sys.argv[7]
p=puzzle(k); T=set(p.targets)|set(p.starts); R=[json.loads(l) for f in ('ends14.jsonl','ends14b.jsonl') for l in open('runs/tmp/'+f)]
r=[set(x['vals'])-T for x in R if x['k']==k and x['n']<=m]; c=collections.Counter(v for s in r for v in s); B=[v for v in c if c[v]>=q*len(r)]; T2=sorted(set(p.targets)|set(B))
def go(seed):
    with tempfile.TemporaryDirectory() as d:
        open(d+'/p','w').write(f"{p.limit} 48\n{len(p.starts)} {' '.join(map(str,p.starts))}\n{len(T2)} {' '.join(map(str,T2))}\n")
        o=parse(subprocess.run([sys.executable,os.path.abspath('methods/ref_gcg.py'),d+'/p',str(seed),str(secs+1),'rest=1','exe='+exe,'shi='+shi],cwd=d,capture_output=True,text=True).stdout)
    if not o: return 999
    n=replay(p,o[-1]); open('runs/tmp/bb_ends.jsonl','a').write(json.dumps(dict(k=k,q=q,n=n,prog=o[-1]))+'\n'); return n
with ThreadPoolExecutor(4) as ex: L=list(ex.map(go,range(1,n+1)))
print(k,'backbone',len(B),'of',len(r),'ends | q',q,'secs',secs,exe,sorted(L))
