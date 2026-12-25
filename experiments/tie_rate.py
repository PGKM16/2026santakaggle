import json,sys,re
sys.path[:0]=['.','experiments']
from pathlib import Path
from collections import defaultdict
from tie_starts import helpers,progs
import santa.core as c,csv
P=c.load_puzzles('data/puzzles.csv');B=c.read_submission('data/best.csv');H={}
F={r['id']:r['family'] for r in csv.DictReader(open('data/bounds.csv'))}
S=Path('/tmp/claude-0/s/333061156205/scratchpad/ends');A=defaultdict(lambda:[0,0,0,0]);seen=set()
for f in [x for x in S.iterdir() if x.suffix=='.jsonl']+[Path('runs/popjobs.jsonl')]:
    for l in open(f):
        x=json.loads(l);k=x.get('k') or x['id'];cf=x.get('cfg')
        if F[k] not in('mixed','structured'): continue
        shi=x.get('shi') or (cf.get('shi') if isinstance(cf,dict) else float((re.search(r'shi=([\d.]+)',str(cf)) or [0,20])[1]))
        if x.get('prog') or x.get('seed') in(178,183): continue
        kk=(k,x.get('seed'),x.get('secs'),shi)
        if kk in seen: continue
        seen.add(kk)
        qs=[x['p']] if x.get('p') else list(progs(x.get('out') or ''))
        a=A[F[k],float(shi)];a[0]+=1;b=len(B[k]);g=[]
        for q in qs:
            try:c.replay(P[k],q)
            except Exception:continue
            if len(q)<=b+1:
                H.setdefault(k,helpers(P[k],B[k]));h=helpers(P[k],q);g.append(len(h&H[k])/max(1,len(H[k])))
        if g: a[1]+=1;a[2]+=min(g)<.1;a[3]+=min(g)<.3
print('family shi runs within+1 share<10% share<30%')
for k,v in sorted(A.items()): print(*k,*v,'%.1f%%'%(100*v[2]/v[0]))
